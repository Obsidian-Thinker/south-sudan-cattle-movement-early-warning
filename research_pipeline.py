#!/usr/bin/env python3
"""Research-only ingestion, auditing, labels and temporally held-out evaluation.

Missing scores are never imputed. Restricted data stays under data/private/.
"""
import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
CONFIG_PATH = ROOT / 'config/research.json'
COMPONENTS = ['cattle_convergence', 'conflict_risk', 'resource_stress', 'access_constraints']
EVENT_FIELDS = ['event_id_cnty', 'event_date', 'event_type', 'country', 'latitude',
                'longitude', 'geo_precision', 'time_precision', 'source', 'notes', 'timestamp']
SCORES = ['resource_suitability', 'resource_stress', 'conflict_history']


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # Never forward bearer credentials to a redirected host.
        return None


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                    allow_nan=False).encode()).hexdigest()


def file_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def experiment_digest(cfg):
    # Dates differ between repeated runs of the same scientific experiment.
    return digest({k: v for k, v in cfg.items() if k not in ('analysis_date', 'export_folder')})


def utc(value):
    result = datetime.fromisoformat(str(value).replace('Z', '+00:00'))
    if result.tzinfo is None:
        result = result.replace(tzinfo=timezone.utc)
    return result.astimezone(timezone.utc)


def config():
    result = json.loads(CONFIG_PATH.read_text())
    for key in ['suitability_weights', 'stress_weights']:
        if not math.isclose(sum(result[key].values()), 1.0):
            raise ValueError(f'{key} must sum to 1')
    if result['transform'] != [result['scale_m'], 0, 0, 0, -result['scale_m'], 0]:
        raise ValueError('Only the documented origin-zero analysis grid is supported')
    return result


def write_json(path, value, private=False):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600 if private else 0o644)
    with os.fdopen(fd, 'w') as handle:
        json.dump(value, handle, indent=2, allow_nan=False)
        handle.write('\n')


def historical_priority(frame):
    c, r = frame['cattle_convergence'], frame['conflict_risk']
    critical = (c > .7) & (r > .6)
    high = ((c > .6) | (r > .7)) & ~critical
    watch = (c > .4) & (r > .4) & ~critical & ~high
    return np.select([(c == 0) & (r == 0), critical, high, watch], [0, 1, 2, 3], default=4)


def audit(path):
    frame = pd.read_csv(path).replace(-9999, np.nan)
    if frame.empty:
        raise ValueError('Dataset is empty')
    report = {'status': 'unverified_historical_artifact', 'input_sha256': file_hash(path),
              'rows': len(frame), 'missing': {k: int(v) for k, v in frame.isna().sum().items()},
              'operational_readiness': 'not_established', 'forecast_metrics': None,
              'reason': 'No score imputation. Provenance and independent future labels are required.'}
    if 'conflict_occurred' in frame:
        report['label_counts'] = {str(k): int(v) for k, v in frame.conflict_occurred.value_counts().items()}
    if {'ewi', 'conflict_occurred'} <= set(frame):
        report['missing_ewi_by_label'] = {
            str(label): {'rows': len(group), 'missing': int(group.ewi.isna().sum())}
            for label, group in frame.groupby('conflict_occurred')}
    if set(COMPONENTS + ['ewi']) <= set(frame):
        valid = frame[COMPONENTS + ['ewi']].notna().all(axis=1)
        expected = frame[COMPONENTS].mul([.35, .35, .2, .1]).sum(axis=1)
        report['complete_original_scores'] = int(valid.sum())
        report['original_formula_mismatches'] = int(
            (~np.isclose(expected[valid], frame.loc[valid, 'ewi'], atol=1e-8)).sum())
    if {'priority_class', 'cattle_convergence', 'conflict_risk'} <= set(frame):
        valid = frame[['priority_class', 'cattle_convergence', 'conflict_risk']].notna().all(axis=1)
        report['priority_rows_checked'] = int(valid.sum())
        report['priority_mismatches'] = int(
            (historical_priority(frame.loc[valid]) != frame.loc[valid, 'priority_class']).sum())
    return report


def request_json(url, token, retries=3):
    """Bounded retries; never echo headers, tokens or server response bodies."""
    for attempt in range(retries + 1):
        try:
            request = Request(url, headers={'Authorization': f'Bearer {token}', 'Accept': 'application/json'})
            with build_opener(NoRedirect()).open(request, timeout=45) as response:
                return json.load(response)
        except HTTPError as exc:
            if exc.code not in (429, 500, 502, 503, 504) or attempt == retries:
                raise ValueError(f'ACLED request failed (HTTP {exc.code}); response withheld') from None
            retry_after = exc.headers.get('Retry-After', '')
            delay = min(float(retry_after), 30) if retry_after.isdigit() else min(2 ** attempt, 8)
            time.sleep(delay)
        except (URLError, TimeoutError):
            if attempt == retries:
                raise ValueError('ACLED connection failed; check connectivity and retry') from None
            time.sleep(min(2 ** attempt, 8))
        except (json.JSONDecodeError, UnicodeDecodeError):
            raise ValueError('Invalid API JSON; no snapshot written') from None


def fetch_acled(start, end, token, fetch=request_json):
    if not token:
        raise ValueError('ACLED_ACCESS_TOKEN is absent; supply it privately through the environment')
    events, seen_pages = [], set()
    for page in range(1, 1001):
        params = {'country': 'South Sudan', 'event_date': f'{start}|{end}',
                  'event_date_where': 'BETWEEN', 'limit': 5000, 'page': page}
        payload = fetch('https://acleddata.com/api/acled/read?' + urlencode(params), token)
        if str(payload.get('status')) != '200' or not isinstance(payload.get('data'), list):
            raise ValueError('ACLED returned an unsuccessful or unrecognized response')
        batch = payload['data']
        if not batch:
            return events
        fingerprint = digest(batch)
        if fingerprint in seen_pages:
            raise ValueError('Pagination repeated a page; refusing a partial snapshot')
        seen_pages.add(fingerprint)
        events.extend(batch)
    raise ValueError('Pagination limit reached; request a smaller date range')


def normalize_events(rows, start, end):
    lower, upper = utc(start), utc(end) + timedelta(days=1)
    if lower >= upper:
        raise ValueError('Coverage end must be on or after coverage start')
    unique = {}
    for row in rows:
        required = ['event_id_cnty', 'event_date', 'event_type', 'country',
                    'latitude', 'longitude', 'geo_precision', 'time_precision']
        if any(str(row.get(k, '')).strip() in ('', 'nan', 'None') for k in required):
            raise ValueError('Event missing identity, date, country, coordinates or precision')
        event = {k: row.get(k, '') for k in EVENT_FIELDS}
        event['event_id_cnty'] = str(event['event_id_cnty'])
        if event['country'] != 'South Sudan':
            raise ValueError('Event outside configured country')
        date = utc(event['event_date'])
        if not lower <= date < upper:
            raise ValueError('Event outside declared coverage')
        event['event_date'] = date.date().isoformat()
        for name, limit in [('latitude', 90), ('longitude', 180)]:
            event[name] = float(event[name])
            if not math.isfinite(event[name]) or abs(event[name]) > limit:
                raise ValueError(f'Invalid event {name}')
        for name in ['geo_precision', 'time_precision']:
            number = float(event[name])
            if number not in (1, 2, 3):
                raise ValueError(f'Invalid {name}')
            event[name] = int(number)
        previous = unique.get(event['event_id_cnty'])
        if previous is not None and previous != event:
            raise ValueError('Conflicting duplicate event IDs; reconcile source revisions')
        unique[event['event_id_cnty']] = event
    return sorted(unique.values(), key=lambda e: (e['event_date'], e['event_id_cnty']))


def make_snapshot(rows, start, end, retrieved_at):
    if utc(retrieved_at) < utc(end) + timedelta(days=1):
        raise ValueError('Completed coverage window must precede snapshot retrieval')
    body = {'source': 'ACLED', 'country': 'South Sudan', 'coverage_start': start,
            'coverage_end': end, 'retrieved_at': utc(retrieved_at).isoformat(),
            'events': normalize_events(rows, start, end)}
    return dict(body, snapshot_id=digest(body))


def load_snapshot(path):
    body = json.loads(Path(path).read_text())
    expected = body.pop('snapshot_id')
    if digest(body) != expected or body['source'] != 'ACLED':
        raise ValueError('Event snapshot integrity/source check failed')
    normalized = make_snapshot(body['events'], body['coverage_start'], body['coverage_end'], body['retrieved_at'])
    if normalized['snapshot_id'] != expected:
        raise ValueError('Event snapshot is not normalized')
    return normalized


def grid_indices(longitude, latitude, cfg):
    from pyproj import Transformer
    transform = Transformer.from_crs('EPSG:4326', cfg['crs'], always_xy=True)
    x, y = transform.transform(longitude, latitude)
    return np.floor(np.asarray(x) / cfg['scale_m']).astype(int), np.floor(-np.asarray(y) / cfg['scale_m']).astype(int)


def normalize_grid_coordinates(features, cfg):
    """EE pixelCoordinates can export pixel-center coordinates (index + 0.5).

    Accept those only when independently consistent with exported lon/lat.
    Retain the original values so importing never silently rewrites provenance.
    """
    frame = features.copy()
    values = frame[['grid_x', 'grid_y']].to_numpy(dtype=float)
    if not np.isfinite(values).all():
        raise ValueError('Grid coordinates must be finite')
    integral = np.isclose(values % 1, 0, atol=1e-8)
    centers = np.isclose(values % 1, .5, atol=1e-8)
    if not (integral.all(axis=1) | centers.all(axis=1)).all():
        raise ValueError('Grid coordinates are neither integer indices nor consistent cell centers')
    if centers.any() and not {'longitude', 'latitude'} <= set(frame):
        raise ValueError('Cell-center grid coordinates require longitude/latitude verification')
    indices = np.floor(values).astype(int)
    if {'longitude', 'latitude'} <= set(frame):
        coords = frame[['longitude', 'latitude']].to_numpy(dtype=float)
        if not np.isfinite(coords).all() or (np.abs(coords[:, 0]) > 180).any() or (np.abs(coords[:, 1]) > 90).any():
            raise ValueError('Invalid exported geographic coordinates')
        x, y = grid_indices(coords[:, 0], coords[:, 1], cfg)
        if not np.array_equal(indices, np.column_stack((x, y))):
            raise ValueError('Grid coordinates disagree with the declared CRS and longitude/latitude')
    frame['source_grid_x'], frame['source_grid_y'] = values[:, 0], values[:, 1]
    frame['grid_x'], frame['grid_y'] = indices[:, 0], indices[:, 1]
    frame['source_grid_coordinate_format'] = np.where(centers.all(axis=1), 'pixel_center', 'integer_index')
    return frame


def verify_feature_exports(features, metadata_paths, inventory_paths, cfg):
    if not {'run_id', 'config_sha256', 'source_snapshot_ids', 'feature_cutoff'} <= set(features):
        raise ValueError('Invalid Earth Engine feature export')
    metadata = pd.concat([pd.read_csv(path) for path in metadata_paths], ignore_index=True)
    inventory = pd.concat([pd.read_csv(path) for path in inventory_paths], ignore_index=True)
    if not {'run_id', 'config_json', 'config_sha256', 'source_snapshot_ids'} <= set(metadata):
        raise ValueError('Invalid Earth Engine metadata export')
    if not {'inventory_id', 'collection', 'scene_id', 'scene_time'} <= set(inventory):
        raise ValueError('Invalid Earth Engine source inventory export')
    if metadata.run_id.duplicated().any():
        raise ValueError('Duplicate run metadata')
    if set(features.run_id) != set(metadata.run_id):
        raise ValueError('Feature runs and metadata runs do not match')
    for row in metadata.itertuples():
        run_config = json.loads(row.config_json)
        if digest(run_config) != row.config_sha256 or experiment_digest(run_config) != experiment_digest(cfg):
            raise ValueError('Export metadata configuration/hash mismatch')
        run_features = features[features.run_id == row.run_id]
        if not (run_features.config_sha256.eq(row.config_sha256).all() and
                run_features.source_snapshot_ids.eq(row.source_snapshot_ids).all() and
                run_features.feature_cutoff.eq(run_config['analysis_date']).all()):
            raise ValueError('Feature rows disagree with their run metadata')
        if row.source_snapshot_ids not in set(inventory.inventory_id):
            raise ValueError('Missing source inventory for an exported run')
    return {'metadata_sha256': [file_hash(p) for p in metadata_paths],
            'inventory_sha256': [file_hash(p) for p in inventory_paths]}


def inspect_export(features, metadata_paths, inventory_paths, cfg):
    """Summarize real observation coverage without inventing outcome labels."""
    provenance = verify_feature_exports(features, metadata_paths, inventory_paths, cfg)
    frame = normalize_grid_coordinates(features.replace(-9999, np.nan), cfg)
    required = ['grid_x', 'grid_y', 'quality_ok', 'resource_suitability', 'resource_stress']
    if set(required) - set(frame) or frame.empty:
        raise ValueError('Empty or incomplete feature export')
    if frame.duplicated(['grid_x', 'grid_y', 'feature_cutoff']).any():
        raise ValueError('Duplicate grid-period rows in export')
    if not frame.quality_ok.isin([0, 1]).all():
        raise ValueError('Invalid exported quality flags')
    report = {'status': 'unlabelled_environmental_observations', 'rows': len(frame),
              'experiment_sha256': experiment_digest(cfg), 'forecast_metrics': None,
              'quality_approved_rows': int(frame.quality_ok.sum()), 'runs': {}, **provenance}
    report['source_grid_coordinate_formats'] = {
        str(k): int(v) for k, v in frame.source_grid_coordinate_format.value_counts().items()}
    for run, group in frame.groupby('run_id'):
        complete = group[['resource_suitability', 'resource_stress']].notna().all(axis=1)
        approved = group.quality_ok.eq(1)
        fields = {}
        for name in ['resource_suitability', 'resource_stress', 'rainfall_mm', 'ndvi',
                     'ndvi_valid_fraction', 'baseline_ndvi_valid_fraction', 'rain_observation_days']:
            if name not in group:
                continue
            observed = group[name].dropna()
            if not np.isfinite(observed).all():
                raise ValueError('Nonfinite observations in export')
            fields[name] = {'observed_rows': len(observed),
                            'min': float(observed.min()) if len(observed) else None,
                            'median': float(observed.median()) if len(observed) else None,
                            'max': float(observed.max()) if len(observed) else None}
        report['runs'][str(run)] = {'rows': len(group), 'quality_approved_rows': int(approved.sum()),
                                   'complete_score_rows': int(complete.sum()),
                                   'quality_approved_but_missing_scores': int((approved & ~complete).sum()),
                                   'score_present_despite_failed_quality': int((~approved & complete).sum()),
                                   'fields': fields}
    return report


def build_dataset(features, predictor_snapshot, target_snapshot, cfg):
    """Build exact-cell future labels separately from radius-based past history.

    Only exact-date, most precise geocoded qualifying events are used. Negative
    means no qualifying recorded event, never ground-truth absence of violence.
    """
    from sklearn.neighbors import BallTree
    required = ['run_id', 'model_version', 'boundary_version', 'feature_cutoff',
                'observation_end', 'availability_status', 'source_snapshot_ids',
                'grid_x', 'grid_y', 'quality_ok', 'resource_suitability', 'resource_stress',
                'config_sha256', 'experiment_sha256']
    missing = sorted(set(required) - set(features))
    if missing:
        raise ValueError('Feature export missing columns: ' + ', '.join(missing))
    frame = normalize_grid_coordinates(features.copy().replace(-9999, np.nan), cfg)
    metadata = required[:7] + ['grid_x', 'grid_y', 'quality_ok', 'config_sha256', 'experiment_sha256']
    if frame.empty or frame[metadata].isna().any().any():
        raise ValueError('Features empty or missing metadata/grid/quality flags')
    if frame.duplicated(['grid_x', 'grid_y', 'feature_cutoff']).any():
        raise ValueError('Duplicate grid-period rows')
    if not frame.model_version.eq(cfg['model_version']).all():
        raise ValueError('Feature version differs from configured model')
    if not frame.experiment_sha256.eq(experiment_digest(cfg)).all():
        raise ValueError('Feature experiment hash differs from the configured experiment')
    if not frame.boundary_version.eq(cfg['boundary_version']).all():
        raise ValueError('Feature boundary differs from configured boundary')
    for col in ['grid_x', 'grid_y']:
        if not np.isfinite(frame[col]).all() or not (frame[col] % 1 == 0).all():
            raise ValueError('Grid indices must be finite integers')
        frame[col] = frame[col].astype(int)
    if not frame.quality_ok.isin([0, 1]).all():
        raise ValueError('quality_ok must be 0 or 1')
    if not frame.availability_status.isin(['retrospective', 'as_of_verified']).all():
        raise ValueError('Unknown availability status')
    frame['grid_id'] = frame.grid_x.astype(str) + ':' + frame.grid_y.astype(str)
    frame['spatial_block'] = (frame.grid_x // 20).astype(str) + ':' + (frame.grid_y // 20).astype(str)
    frame['target_definition'] = 'future_recorded_violence_exact_date_geo1_v1'
    frame['predictor_snapshot_id'] = predictor_snapshot['snapshot_id']
    frame['target_snapshot_id'] = target_snapshot['snapshot_id']
    frame['predictor_snapshot_observed_at'] = predictor_snapshot['retrieved_at']
    frame['target_snapshot_observed_at'] = target_snapshot['retrieved_at']
    selected, excluded = [], {}
    for snapshot in [predictor_snapshot, target_snapshot]:
        events = [e for e in snapshot['events'] if e['event_type'] in cfg['conflict_event_types']
                  and e['geo_precision'] == 1 and e['time_precision'] == 1]
        selected.append(events)
        excluded[snapshot['snapshot_id']] = len(snapshot['events']) - len(events)
    from pyproj import Transformer
    inverse = Transformer.from_crs(cfg['crs'], 'EPSG:4326', always_xy=True)
    output = []
    for cutoff_string, group in frame.groupby('feature_cutoff', sort=True):
        cutoff = utc(cutoff_string)
        target_end = cutoff + timedelta(days=cfg['target_days'])
        history_start = cutoff - timedelta(days=cfg['conflict_lookback_days'])
        if not group.observation_end.map(utc).le(cutoff).all():
            raise ValueError('Satellite observations extend beyond feature cutoff')
        for snapshot, start, end in [(predictor_snapshot, history_start, cutoff),
                                      (target_snapshot, cutoff, target_end)]:
            if utc(snapshot['coverage_start']) > start or utc(snapshot['coverage_end']) + timedelta(days=1) < end:
                raise ValueError('Snapshot does not cover the complete predictor/target window')
        past = [e for e in selected[0] if history_start <= utc(e['event_date']) < cutoff]
        future = [e for e in selected[1] if cutoff <= utc(e['event_date']) < target_end]
        group = group.copy()
        group['target_start'] = cutoff.isoformat()
        group['target_end'] = target_end.isoformat()
        group['as_of_verified'] = (group.availability_status.eq('as_of_verified') &
                                  (utc(predictor_snapshot['retrieved_at']) <= cutoff))
        targets = {}
        if future:
            gx, gy = grid_indices([e['longitude'] for e in future], [e['latitude'] for e in future], cfg)
            for x, y, event in zip(gx, gy, future):
                targets.setdefault(f'{x}:{y}', []).append(event['event_id_cnty'])
        group['target_event_ids'] = group.grid_id.map(lambda g: '|'.join(sorted(targets.get(g, []))))
        group['conflict_occurred'] = (group.target_event_ids != '').astype(int)
        centers = np.column_stack(((group.grid_x + .5) * cfg['scale_m'], -(group.grid_y + .5) * cfg['scale_m']))
        if past:
            center_lon, center_lat = inverse.transform(centers[:, 0], centers[:, 1])
            event_radians = np.radians([[e['latitude'], e['longitude']] for e in past])
            center_radians = np.radians(np.column_stack((center_lat, center_lon)))
            counts = BallTree(event_radians, metric='haversine').query_radius(
                center_radians, r=cfg['conflict_radius_m'] / 6371008.8, count_only=True)
        else:
            counts = np.zeros(len(group), dtype=int)
        group['history_event_count'] = counts
        group['conflict_history'] = counts / (1 + counts)
        output.append(group)
    return pd.concat(output, ignore_index=True), {
        'excluded_imprecise_or_other_type_events': excluded,
        'label_interpretation': 'No recorded qualifying event is not verified absence of violence',
        'history_distance': '50 km great-circle radius from grid-cell centers; not routing distance'}


def evaluate(frame, test_start, test_end, allow_retrospective=False, blocks=None):
    """Tune thresholds only on earlier periods; evaluate a later untouched holdout."""
    from sklearn.metrics import average_precision_score, confusion_matrix, roc_auc_score, roc_curve
    required = SCORES + ['conflict_occurred', 'feature_cutoff', 'observation_end', 'target_start',
                         'target_end', 'target_event_ids', 'quality_ok', 'as_of_verified', 'spatial_block',
                         'grid_id', 'run_id', 'model_version', 'boundary_version', 'source_snapshot_ids',
                         'predictor_snapshot_id', 'target_snapshot_id', 'predictor_snapshot_observed_at',
                         'target_snapshot_observed_at', 'target_definition', 'experiment_sha256']
    if set(required) - set(frame):
        raise ValueError('Dataset lacks research provenance schema; use build first')
    frame = frame.copy()
    if frame.empty or frame.duplicated(['grid_id', 'feature_cutoff']).any():
        raise ValueError('Dataset empty or contains duplicate grid-period rows')
    if not frame.conflict_occurred.isin([0, 1]).all() or not frame.quality_ok.isin([0, 1]).all():
        raise ValueError('Invalid labels or quality flags')
    nonempty_ids = frame.target_event_ids.fillna('').ne('')
    if not nonempty_ids.eq(frame.conflict_occurred.eq(1)).all():
        raise ValueError('Labels disagree with recorded target event IDs')
    metadata = ['grid_id', 'run_id', 'source_snapshot_ids', 'predictor_snapshot_id', 'target_snapshot_id']
    if frame[metadata].isna().any().any() or frame[metadata].eq('').any().any():
        raise ValueError('Missing provenance identifiers')
    for key in ['model_version', 'boundary_version', 'target_definition', 'experiment_sha256']:
        if frame[key].isna().any() or frame[key].nunique() != 1:
            raise ValueError(f'Mixed or missing {key}; evaluate one experiment')
    for key in ['feature_cutoff', 'observation_end', 'target_start', 'target_end',
                'predictor_snapshot_observed_at', 'target_snapshot_observed_at']:
        frame[key] = pd.to_datetime(frame[key], utc=True, errors='raise')
    if not ((frame.observation_end <= frame.feature_cutoff) &
            (frame.feature_cutoff == frame.target_start) & (frame.target_start < frame.target_end) &
            (frame.target_snapshot_observed_at >= frame.target_end)).all():
        raise ValueError('Invalid feature/target timing; possible future leakage')
    verified = frame.as_of_verified.astype(str).str.lower().eq('true')
    verified &= frame.predictor_snapshot_observed_at.le(frame.feature_cutoff)
    if not allow_retrospective and not verified.all():
        raise ValueError('As-of availability unverified; --allow-retrospective labels the analysis as retrospective')
    start, end = pd.Timestamp(utc(test_start)), pd.Timestamp(utc(test_end))
    if start >= end:
        raise ValueError('Test end must follow test start')
    tuning = frame[frame.target_end <= start].copy()
    testing = frame[(frame.target_start >= start) & (frame.target_end <= end)].copy()
    if blocks:
        tuning = tuning[~tuning.spatial_block.isin(blocks)]
        testing = testing[testing.spatial_block.isin(blocks)]
    def ids(part):
        return {e for value in part.target_event_ids.fillna('') for e in str(value).split('|') if e}
    if ids(tuning) & ids(testing):
        raise ValueError('Target event appears in both tuning and test sets')
    report = {'status': 'retrospective_research_only' if allow_retrospective else 'held_out_research_only',
              'operational_readiness': 'not_established', 'test_start': start.isoformat(),
              'test_end': end.isoformat(), 'spatial_holdout_blocks': blocks or [],
              'rows_total': len(frame), 'rows_tuning': len(tuning), 'rows_test': len(testing),
              'rows_purged_or_outside_split': len(frame) - len(tuning) - len(testing), 'scores': {}}
    for part in [tuning, testing]:
        valid = part.quality_ok.eq(1) & part[SCORES].notna().all(axis=1)
        valid &= np.isfinite(part[SCORES]).all(axis=1)
        valid &= part[SCORES].ge(0).all(axis=1) & part[SCORES].le(1).all(axis=1)
        part.drop(index=part.index[~valid], inplace=True)
    report['rows_tuning_complete'], report['rows_test_complete'] = len(tuning), len(testing)
    if tuning.conflict_occurred.nunique() != 2 or testing.conflict_occurred.nunique() != 2:
        raise ValueError('Both tuning and test sets need complete examples of both outcomes; no metrics produced')
    report['test_recorded_event_fraction'] = float(testing.conflict_occurred.mean())
    report['constant_prevalence_baseline'] = {
        'tuning_recorded_event_fraction': float(tuning.conflict_occurred.mean()),
        'test_roc_auc': 0.5,
        'test_average_precision': float(testing.conflict_occurred.mean())}
    for score in SCORES:
        fpr, tpr, thresholds = roc_curve(tuning.conflict_occurred, tuning[score])
        finite = np.isfinite(thresholds)
        idx = np.flatnonzero(finite)[np.argmax((tpr - fpr)[finite])]
        threshold = float(thresholds[idx])
        pred = testing[score].ge(threshold).astype(int)
        tn, fp, fn, tp = map(int, confusion_matrix(testing.conflict_occurred, pred, labels=[0, 1]).ravel())
        report['scores'][score] = {
            'roc_auc': float(roc_auc_score(testing.conflict_occurred, testing[score])),
            'average_precision': float(average_precision_score(testing.conflict_occurred, testing[score])),
            'threshold_selected_on_tuning_only': threshold,
            'precision': tp / (tp + fp) if tp + fp else 0.0,
            'recall': tp / (tp + fn) if tp + fn else 0.0,
            'confusion_matrix': {'tn': tn, 'fp': fp, 'fn': fn, 'tp': tp}, 'alerts': int(pred.sum())}
    report['limitations'] = ['No operational readiness inference', 'Scores are not calibrated probabilities',
                            'No block-bootstrap intervals or established actionable lead time',
                            'Recorded-event negatives depend on reporting coverage',
                            'Temporal holdout alone does not establish spatial transfer']
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    p = sub.add_parser('audit', help='Audit historical data without imputing scores')
    p.add_argument('--input', type=Path, default=ROOT / 'validation_dataset_full.csv')
    p.add_argument('--output', type=Path)
    p = sub.add_parser('ingest-acled', help='Authorized API fetch or licensed CSV import')
    p.add_argument('--input', type=Path)
    p.add_argument('--coverage-start', required=True)
    p.add_argument('--coverage-end', required=True, help='Inclusive last complete event date')
    p.add_argument('--retrieved-at', help='Documented original retrieval time for an archived CSV')
    p = sub.add_parser('inspect-export', help='Check environmental coverage without requiring conflict labels')
    p.add_argument('--features', type=Path, required=True, action='append')
    p.add_argument('--metadata', type=Path, required=True, action='append')
    p.add_argument('--inventory', type=Path, required=True, action='append')
    p.add_argument('--output', type=Path, required=True)
    p = sub.add_parser('build', help='Join exported features and versioned event snapshots')
    p.add_argument('--features', type=Path, required=True, action='append', help='Repeat for multiple cutoff exports')
    p.add_argument('--metadata', type=Path, required=True, action='append')
    p.add_argument('--inventory', type=Path, required=True, action='append')
    p.add_argument('--predictor-snapshot', type=Path, required=True)
    p.add_argument('--target-snapshot', type=Path, required=True)
    p = sub.add_parser('evaluate', help='Compare baselines on a later holdout')
    p.add_argument('--input', type=Path, required=True)
    p.add_argument('--test-start', required=True)
    p.add_argument('--test-end', required=True)
    p.add_argument('--allow-retrospective', action='store_true')
    p.add_argument('--holdout-block', action='append', default=[])
    p.add_argument('--output', type=Path, required=True)
    sub.add_parser('check-access', help='Check setup without revealing credentials')
    args = parser.parse_args(argv)
    try:
        cfg = config()
        if args.command == 'audit':
            result = audit(args.input)
            if args.output:
                write_json(args.output, result)
        elif args.command == 'ingest-acled':
            start, end = utc(args.coverage_start).date().isoformat(), utc(args.coverage_end).date().isoformat()
            if utc(start) > utc(end):
                raise ValueError('Coverage start follows end')
            if args.retrieved_at and not args.input:
                raise ValueError('--retrieved-at is only for documented archived imports')
            observed = args.retrieved_at or datetime.now(timezone.utc).isoformat()
            rows = (pd.read_csv(args.input, keep_default_na=False).to_dict('records') if args.input
                    else fetch_acled(start, end, os.environ.get('ACLED_ACCESS_TOKEN')))
            snapshot = make_snapshot(rows, start, end, observed)
            private = ROOT / 'data/private'
            private.mkdir(parents=True, exist_ok=True, mode=0o700)
            path = private / f'acled-{snapshot["snapshot_id"]}.json'
            write_json(path, snapshot, private=True)
            result = {'snapshot': str(path), 'events': len(snapshot['events']), 'snapshot_id': snapshot['snapshot_id']}
        elif args.command in ('build', 'inspect-export'):
            features = pd.concat([pd.read_csv(path) for path in args.features], ignore_index=True)
            if args.command == 'inspect-export':
                result = inspect_export(features, args.metadata, args.inventory, cfg)
                result['features_sha256'] = [file_hash(path) for path in args.features]
                write_json(args.output, result)
                print(json.dumps(result, indent=2, allow_nan=False))
                return
            exports = verify_feature_exports(features, args.metadata, args.inventory, cfg)
            frame, info = build_dataset(features, load_snapshot(args.predictor_snapshot),
                                        load_snapshot(args.target_snapshot), cfg)
            manifest = {'config': cfg, 'config_sha256': digest(cfg),
                        'experiment_sha256': experiment_digest(cfg),
                        'features_sha256': [file_hash(path) for path in args.features],
                        'predictor_snapshot_sha256': file_hash(args.predictor_snapshot),
                        'target_snapshot_sha256': file_hash(args.target_snapshot), **exports, **info}
            run = digest(manifest)
            directory = ROOT / 'data/private' / f'run-{run}'
            directory.mkdir(parents=True, exist_ok=False, mode=0o700)
            csv_path = directory / 'dataset.csv'
            fd = os.open(csv_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, 'w') as handle:
                frame.to_csv(handle, index=False)
            write_json(directory / 'manifest.json', dict(manifest, dataset_sha256=file_hash(csv_path)), private=True)
            result = {'dataset': str(csv_path), 'rows': len(frame), 'run': run}
        elif args.command == 'evaluate':
            manifest_path = args.input.with_name('manifest.json')
            if not manifest_path.exists():
                raise ValueError('Build manifest is required beside dataset.csv')
            manifest = json.loads(manifest_path.read_text())
            if manifest['dataset_sha256'] != file_hash(args.input):
                raise ValueError('Dataset differs from build manifest')
            result = evaluate(pd.read_csv(args.input), args.test_start, args.test_end,
                              args.allow_retrospective, args.holdout_block)
            result.update(dataset_sha256=file_hash(args.input), config_sha256=manifest['config_sha256'])
            write_json(args.output, result)
        else:
            result = {'earthengine_library': bool(importlib.util.find_spec('ee')),
                      'earthengine_credentials_file': (Path.home() / '.config/earthengine/credentials').exists(),
                      'google_application_credentials_file': (Path.home() / '.config/gcloud/application_default_credentials.json').exists(),
                      'ee_project_configured': bool(os.environ.get('EE_PROJECT')),
                      'acled_token_configured': bool(os.environ.get('ACLED_ACCESS_TOKEN')), 'remote_access_tested': False}
        print(json.dumps(result, indent=2, allow_nan=False))
    except (ValueError, KeyError, TypeError, OSError, pd.errors.ParserError) as exc:
        parser.exit(2, f'Research pipeline stopped: {exc}\n')


if __name__ == '__main__':
    main()
