#!/usr/bin/env python3
"""Verify monthly export structure and coverage before joining any outcomes."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from research_pipeline import ROOT, digest, file_hash, write_json


def inspect_inventory(inventory, study):
    required = {'role', 'window_id', 'observation_start', 'observation_end', 'collection_id',
                'scene_id', 'scene_time_start', 'study_sha256', 'run_id'}
    if required - set(inventory) or inventory.empty:
        raise ValueError('Missing source inventory schema')
    fingerprint = digest(study)
    if (not inventory.study_sha256.eq(fingerprint).all() or
            not inventory.run_id.eq(study['study_id'] + '_' + fingerprint[:12]).all()):
        raise ValueError('Source inventory study mismatch')
    if inventory.duplicated(['role', 'window_id', 'collection_id', 'scene_id']).any():
        raise ValueError('Duplicate scene in one source window')
    months = pd.period_range(study['start'], pd.Timestamp(study['end_exclusive']) - pd.Timedelta(days=1), freq='M')
    windows = {('study', str(month)): month.to_timestamp() - pd.DateOffset(months=study['observation_lag_months'])
               for month in months}
    for year in range(study['baseline_start_year'], study['baseline_end_year'] + 1):
        for month in range(1, 13):
            windows[('climatology', f'{year}-{month:02d}')] = pd.Timestamp(year, month, 1)
    collections = {'UCSB-CHG/CHIRPS/DAILY', 'MODIS/061/MOD13Q1'}
    expected_groups = {(role, key, collection) for role, key in windows for collection in collections}
    actual_groups = set(inventory.groupby(['role', 'window_id', 'collection_id']).groups)
    if actual_groups != expected_groups:
        raise ValueError('Missing or unexpected source windows/collections')
    for (role, key, collection), part in inventory.groupby(['role', 'window_id', 'collection_id']):
        end = windows[(role, key)]
        start = end - pd.DateOffset(months=study['feature_window_months'])
        stop = end - pd.Timedelta(days=16) if collection == 'MODIS/061/MOD13Q1' else end
        times = pd.to_datetime(pd.to_numeric(part.scene_time_start, errors='raise'), unit='ms', utc=True).dt.tz_localize(None)
        # EE image.id() can return the collection-local index after filtering.
        # Accept it only when the explicit collection and timestamp independently
        # identify the exact expected scene; never guess an arbitrary scene ID.
        local_ids = part.scene_id.astype(str).str.removeprefix(collection + '/')
        expected_ids = times.dt.strftime('%Y_%m_%d' if collection == 'MODIS/061/MOD13Q1' else '%Y%m%d')
        if (not pd.to_datetime(part.observation_start).eq(start).all() or
                not pd.to_datetime(part.observation_end).eq(end).all() or
                not (times.ge(start) & times.lt(stop)).all() or
                not local_ids.eq(expected_ids).all()):
            raise ValueError('Source time interval or collection identity mismatch')
        if collection == 'UCSB-CHG/CHIRPS/DAILY':
            expected_dates = set(pd.date_range(start, end - pd.Timedelta(days=1), freq='D'))
            if set(times) != expected_dates or len(part) != len(expected_dates):
                raise ValueError('Incomplete daily rainfall source window')
    return {'rows': len(inventory), 'windows': len(windows), 'collections': sorted(collections),
            'scene_versions_missing': int(inventory.scene_version.isna().sum()) if 'scene_version' in inventory else len(inventory),
            'historical_publication_availability_verified': False}


def inspect(frame, metadata, study):
    required = {'state', 'month', 'feature_cutoff', 'observation_end', 'quality_ok',
                'climate_valid_fraction', 'rainfall_anomaly_z', 'ndvi_anomaly_z',
                'study_sha256', 'run_id', 'availability_status'}
    if required - set(frame) or frame.empty or len(metadata) != 1:
        raise ValueError('Missing panel schema or unique metadata record')
    study_hash = digest(study)
    record = metadata.iloc[0]
    if (record.study_sha256 != study_hash or json.loads(record.config_json) != study or
            record.boundary_asset != study['boundary_asset'] or record.availability_status != 'retrospective'):
        raise ValueError('Metadata/configuration mismatch')
    months = pd.period_range(study['start'], pd.Timestamp(study['end_exclusive']) - pd.Timedelta(days=1), freq='M')
    expected = {(state, str(month)) for state in study['states'] for month in months}
    keys = set(zip(frame.state, frame.month))
    if (keys != expected or frame.duplicated(['state', 'month']).any() or
            len(frame) != len(expected) or int(record.expected_rows) != len(expected)):
        raise ValueError('Missing, extra or duplicate state-month keys')
    if (not frame.study_sha256.eq(study_hash).all() or
            not frame.run_id.eq(study['study_id'] + '_' + study_hash[:12]).all() or
            not frame.availability_status.eq('retrospective').all()):
        raise ValueError('Mixed study runs or availability claims')
    cutoff = pd.to_datetime(frame.month + '-01', format='%Y-%m-%d')
    expected_end = cutoff - pd.DateOffset(months=study['observation_lag_months'])
    if (not pd.to_datetime(frame.feature_cutoff, errors='raise').eq(cutoff).all() or
            not pd.to_datetime(frame.observation_end, errors='raise').eq(expected_end).all()):
        raise ValueError('Incorrect observation lag or cutoff')
    quality = pd.to_numeric(frame.quality_ok, errors='raise')
    coverage = pd.to_numeric(frame.climate_valid_fraction, errors='raise')
    if (not quality.isin([0, 1]).all() or not coverage.between(0, 1).all() or
            not quality.eq(coverage.ge(study['minimum_state_coverage']).astype(int)).all()):
        raise ValueError('Invalid coverage or quality decisions')
    for field in ['rainfall_anomaly_z', 'ndvi_anomaly_z']:
        values = pd.to_numeric(frame[field], errors='raise')
        if (not np.isfinite(values[quality.eq(1)]).all() or
                not values[quality.eq(0)].isna().all()):
            raise ValueError('Missing accepted anomalies or filled failed-quality rows')
    by_state = {}
    for state, part in frame.groupby('state'):
        by_state[state] = {'rows': len(part), 'quality_accepted': int(part.quality_ok.sum()),
                           'minimum_coverage': float(part.climate_valid_fraction.min())}
    return {'study_sha256': study_hash, 'rows': len(frame),
            'quality_accepted': int(quality.sum()), 'quality_withheld': int(quality.eq(0).sum()),
            'by_state': by_state, 'forecast_metrics': None,
            'availability': 'retrospective',
            'lineage_limitation': 'Dynamic source-scene lineage has not been independently verified'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--features', type=Path, required=True)
    parser.add_argument('--metadata', type=Path, required=True)
    parser.add_argument('--inventory', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    study = json.loads((ROOT / 'config/panel_study.json').read_text())
    report = inspect(pd.read_csv(args.features), pd.read_csv(args.metadata), study)
    report.update(features_sha256=file_hash(args.features), metadata_sha256=file_hash(args.metadata))
    if args.inventory:
        report['source_inventory'] = inspect_inventory(pd.read_csv(args.inventory), study)
        report['inventory_sha256'] = file_hash(args.inventory)
        report['lineage_limitation'] = 'Selected-scene metadata checked; source pixels/revisions and historical availability not independently archived'
    write_json(args.output, report)
    print(json.dumps(report, indent=2))
