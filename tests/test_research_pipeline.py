"""All events/features in these tests are synthetic fixtures, never research data."""
import copy
from contextlib import redirect_stdout, redirect_stderr
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd
from pyproj import Transformer

import research_pipeline as pipeline


def event(identity='fixture-past', date='2023-11-15', lon=30, lat=8, **extra):
    return dict(event_id_cnty=identity, event_date=date, event_type='Battles', country='South Sudan',
                longitude=lon, latitude=lat, geo_precision=1, time_precision=1, **extra)


def experiment():
    cfg = pipeline.config()
    gx, gy = pipeline.grid_indices([30], [8], cfg)
    inverse = Transformer.from_crs(cfg['crs'], 'EPSG:4326', always_xy=True)
    lon, lat = inverse.transform((gx[0] + .5) * cfg['scale_m'], -(gy[0] + .5) * cfg['scale_m'])
    dates = ['2023-12-01', '2024-02-01', '2024-04-01']
    rows = []
    for date in dates:
        for offset in [0, 40]:
            rows.append(dict(run_id='synthetic-test-' + date, model_version=cfg['model_version'],
                             config_sha256=pipeline.digest(cfg), boundary_version=cfg['boundary_version'],
                             experiment_sha256=pipeline.experiment_digest(cfg),
                             feature_cutoff=date, observation_end=date, availability_status='retrospective',
                             source_snapshot_ids='synthetic-fixture', grid_x=int(gx[0]) + offset,
                             grid_y=int(gy[0]), quality_ok=1,
                             resource_suitability=.8 if not offset else .2,
                             resource_stress=.7 if not offset else .1))
    events = [event(lon=lon, lat=lat)]
    events += [event('fixture-target-' + date, date[:8] + '10', lon=lon, lat=lat) for date in dates]
    snapshot = pipeline.make_snapshot(events, '2022-01-01', '2024-05-31', '2024-06-02')
    return cfg, pd.DataFrame(rows), snapshot


class AuditTests(unittest.TestCase):
    def test_historical_data_is_audited_without_imputation(self):
        path = pipeline.ROOT / 'validation_dataset_full.csv'
        before = pipeline.file_hash(path)
        report = pipeline.audit(path)
        self.assertEqual(report['rows'], 532)
        self.assertEqual(report['missing']['ewi'], 411)
        self.assertEqual(report['priority_mismatches'], 257)
        self.assertEqual(report['complete_original_scores'], 121)
        self.assertIsNone(report['forecast_metrics'])
        self.assertEqual(pipeline.file_hash(path), before)

    def test_research_audit_has_no_forecast_metrics(self):
        result = subprocess.run([sys.executable, str(pipeline.ROOT / 'research_pipeline.py'), 'audit'],
                                capture_output=True, text=True, check=True)
        self.assertIsNone(json.loads(result.stdout)['forecast_metrics'])
        self.assertNotIn('DEPLOY', result.stdout)

    def test_config_is_synchronized(self):
        result = subprocess.run([__import__('sys').executable, str(pipeline.ROOT / 'scripts/render_gee_config.py'), '--check'])
        self.assertEqual(result.returncode, 0)


class IngestionTests(unittest.TestCase):
    def test_pagination_and_deduplication(self):
        pages = iter([{'status': 200, 'data': [event()]}, {'status': 200, 'data': []}])
        rows = pipeline.fetch_acled('2023-01-01', '2023-12-31', 'not-a-real-token', lambda *_: next(pages))
        normalized = pipeline.normalize_events(rows + rows, '2023-01-01', '2023-12-31')
        self.assertEqual(len(normalized), 1)

    def test_repeated_page_is_not_accepted(self):
        with self.assertRaisesRegex(ValueError, 'repeated'):
            pipeline.fetch_acled('2023-01-01', '2023-12-31', 'fixture-token',
                                 lambda *_: {'status': 200, 'data': [event()]})

    def test_failed_api_response_is_not_saved(self):
        with self.assertRaises(ValueError):
            pipeline.fetch_acled('2023-01-01', '2023-12-31', 'fixture-token', lambda *_: {'status': 403})

    def test_credentials_are_required_before_any_request(self):
        fetch = __import__('unittest.mock', fromlist=['Mock']).Mock()
        with self.assertRaisesRegex(ValueError, 'absent'):
            pipeline.fetch_acled('2023-01-01', '2023-12-31', None, fetch)
        fetch.assert_not_called()

    def test_conflicting_revisions_invalid_coordinates_and_coverage(self):
        for events in [[event(), dict(event(), latitude=7)], [dict(event(), latitude=float('nan'))],
                       [dict(event(), country='Sudan')], [event(date='2025-01-01')],
                       [dict(event(), time_precision=1.5)]]:
            with self.subTest(events=events), self.assertRaises(ValueError):
                pipeline.normalize_events(events, '2023-01-01', '2023-12-31')

    def test_snapshot_hash_detects_tampering(self):
        cfg, features, snapshot = experiment()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'snapshot.json'
            pipeline.write_json(path, snapshot, private=True)
            self.assertEqual(pipeline.load_snapshot(path), snapshot)
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            altered = copy.deepcopy(snapshot)
            altered['events'][0]['latitude'] = 9
            path.write_text(json.dumps(altered))
            with self.assertRaisesRegex(ValueError, 'integrity'):
                pipeline.load_snapshot(path)

    def test_immutable_output(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'run.json'
            pipeline.write_json(path, {'run': 1})
            with self.assertRaises(FileExistsError):
                pipeline.write_json(path, {'run': 2})
            self.assertEqual(json.loads(path.read_text()), {'run': 1})


class DatasetTests(unittest.TestCase):
    def test_real_earth_engine_center_coordinates_are_verified_then_normalized(self):
        cfg, features, snapshot = experiment()
        inverse = Transformer.from_crs(cfg['crs'], 'EPSG:4326', always_xy=True)
        lon, lat = inverse.transform((features.grid_x.to_numpy() + .5) * cfg['scale_m'],
                                     -(features.grid_y.to_numpy() + .5) * cfg['scale_m'])
        centers = features.assign(grid_x=features.grid_x + .5, grid_y=features.grid_y + .5,
                                  longitude=lon, latitude=lat)
        normalized = pipeline.normalize_grid_coordinates(centers, cfg)
        self.assertEqual(normalized.grid_x.tolist(), features.grid_x.tolist())
        self.assertEqual(normalized.grid_y.tolist(), features.grid_y.tolist())
        self.assertTrue(normalized.source_grid_coordinate_format.eq('pixel_center').all())
        with self.assertRaisesRegex(ValueError, 'disagree'):
            pipeline.normalize_grid_coordinates(centers.assign(longitude=0), cfg)
        with self.assertRaisesRegex(ValueError, 'neither'):
            pipeline.normalize_grid_coordinates(features.assign(grid_x=features.grid_x + .25), cfg)

    def test_labels_are_future_only_and_history_past_only(self):
        cfg, features, snapshot = experiment()
        frame, _ = pipeline.build_dataset(features, snapshot, snapshot, cfg)
        first = frame.iloc[:2]
        self.assertEqual(first.conflict_occurred.tolist(), [1, 0])
        self.assertEqual(first.history_event_count.tolist(), [1, 0])
        self.assertEqual(first.conflict_history.tolist(), [.5, 0])
        self.assertFalse(frame.as_of_verified.any())
        self.assertTrue(first.iloc[0].target_event_ids.startswith('fixture-target'))

    def test_cutoff_event_is_target_not_history_and_end_is_excluded(self):
        cfg, features, snapshot = experiment()
        location = snapshot['events'][0]
        events = [event('fixture-at-cutoff', '2023-12-01', lon=location['longitude'], lat=location['latitude']),
                  event('fixture-at-end', '2023-12-31', lon=location['longitude'], lat=location['latitude'])]
        snapshot = pipeline.make_snapshot(events, '2022-01-01', '2024-05-31', '2024-06-02')
        frame, _ = pipeline.build_dataset(features.iloc[:2], snapshot, snapshot, cfg)
        self.assertEqual(frame.iloc[0].history_event_count, 0)
        self.assertEqual(frame.iloc[0].target_event_ids, 'fixture-at-cutoff')

    def test_imprecise_events_are_excluded_and_counted(self):
        cfg, features, snapshot = experiment()
        rows = [dict(e, geo_precision=2) for e in snapshot['events']]
        snapshot = pipeline.make_snapshot(rows, '2022-01-01', '2024-05-31', '2024-06-02')
        frame, info = pipeline.build_dataset(features, snapshot, snapshot, cfg)
        self.assertEqual(frame.conflict_occurred.sum(), 0)
        self.assertEqual(frame.history_event_count.sum(), 0)
        self.assertEqual(info['excluded_imprecise_or_other_type_events'][snapshot['snapshot_id']], len(rows))

    def test_incomplete_coverage_duplicate_rows_and_config_drift_rejected(self):
        cfg, features, snapshot = experiment()
        short = pipeline.make_snapshot([], '2023-11-01', '2024-05-31', '2024-06-02')
        with self.assertRaisesRegex(ValueError, 'cover'):
            pipeline.build_dataset(features, short, snapshot, cfg)
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            pipeline.build_dataset(pd.concat([features, features]), snapshot, snapshot, cfg)
        with self.assertRaisesRegex(ValueError, 'hash'):
            pipeline.build_dataset(features.assign(experiment_sha256='wrong'), snapshot, snapshot, cfg)


class EvaluationTests(unittest.TestCase):
    def setUp(self):
        cfg, features, snapshot = experiment()
        self.frame, _ = pipeline.build_dataset(features, snapshot, snapshot, cfg)

    def test_retrospective_data_cannot_silently_become_forecasts(self):
        with self.assertRaisesRegex(ValueError, 'As-of'):
            pipeline.evaluate(self.frame, '2024-04-01', '2024-05-01')
        result = pipeline.evaluate(self.frame, '2024-04-01', '2024-05-01', True)
        self.assertEqual(result['status'], 'retrospective_research_only')
        self.assertEqual(result['rows_tuning_complete'], 4)
        self.assertEqual(result['rows_test_complete'], 2)
        self.assertEqual(result['operational_readiness'], 'not_established')

    def test_test_scores_do_not_change_selected_thresholds(self):
        before = pipeline.evaluate(self.frame, '2024-04-01', '2024-05-01', True)
        altered = self.frame.copy()
        altered.loc[altered.feature_cutoff == '2024-04-01', pipeline.SCORES] = .4
        after = pipeline.evaluate(altered, '2024-04-01', '2024-05-01', True)
        for name in pipeline.SCORES:
            self.assertEqual(before['scores'][name]['threshold_selected_on_tuning_only'],
                             after['scores'][name]['threshold_selected_on_tuning_only'])

    def test_future_observations_and_shared_target_ids_rejected(self):
        altered = self.frame.copy()
        altered.loc[0, 'observation_end'] = '2030-01-01'
        with self.assertRaisesRegex(ValueError, 'timing'):
            pipeline.evaluate(altered, '2024-04-01', '2024-05-01', True)
        altered = self.frame.copy()
        altered.loc[4, 'target_event_ids'] = altered.loc[0, 'target_event_ids']
        with self.assertRaisesRegex(ValueError, 'both tuning'):
            pipeline.evaluate(altered, '2024-04-01', '2024-05-01', True)

    def test_missing_scores_single_class_and_legacy_schema_do_not_crash_into_metrics(self):
        altered = self.frame.copy()
        altered.loc[4, 'resource_stress'] = np.nan
        with self.assertRaisesRegex(ValueError, 'both outcomes'):
            pipeline.evaluate(altered, '2024-04-01', '2024-05-01', True)
        with self.assertRaisesRegex(ValueError, 'schema'):
            pipeline.evaluate(pd.read_csv(pipeline.ROOT / 'validation_dataset_full.csv'),
                              '2024-04-01', '2024-05-01', True)

    def test_spatial_holdout_excludes_heldout_blocks_from_tuning(self):
        frame = self.frame.copy()
        # Two synthetic distant blocks, each containing both outcomes at all dates.
        copied = frame.copy()
        copied['grid_id'] += '-other-block'
        copied['spatial_block'] = 'fixture-other-block'
        copied['target_event_ids'] = copied.target_event_ids.map(lambda v: v + '-other' if v else '')
        frame = pd.concat([frame, copied], ignore_index=True)
        block = frame.iloc[0].spatial_block
        # Put both outcomes of the original pair into the selected block.
        frame.loc[:5, 'spatial_block'] = block
        result = pipeline.evaluate(frame, '2024-04-01', '2024-05-01', True, [block])
        self.assertEqual(result['rows_tuning_complete'], 4)
        self.assertEqual(result['rows_test_complete'], 2)


class CommandWorkflowTests(unittest.TestCase):
    def test_import_export_build_and_evaluate_with_synthetic_fixtures(self):
        cfg, features, snapshot = experiment()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            events_path = root / 'authorized-fixture.csv'
            pd.DataFrame(snapshot['events']).to_csv(events_path, index=False)
            feature_path, metadata_path, inventory_path = [root / n for n in ['features.csv', 'metadata.csv', 'sources.csv']]
            metadata, inventory = [], []
            for cutoff, part in features.groupby('feature_cutoff'):
                run_config = dict(cfg, analysis_date=cutoff)
                run_hash = pipeline.digest(run_config)
                features.loc[part.index, 'config_sha256'] = run_hash
                inventory_id = 'fixture-inventory-' + cutoff
                features.loc[part.index, 'source_snapshot_ids'] = inventory_id
                metadata.append(dict(run_id=part.iloc[0].run_id, config_json=json.dumps(run_config),
                                     config_sha256=run_hash, source_snapshot_ids=inventory_id))
                inventory.append(dict(inventory_id=inventory_id, collection='synthetic',
                                      scene_id='fixture-only', scene_time=cutoff))
            features.to_csv(feature_path, index=False)
            pd.DataFrame(metadata).to_csv(metadata_path, index=False)
            pd.DataFrame(inventory).to_csv(inventory_path, index=False)
            def invoke(args):
                out = io.StringIO()
                with redirect_stdout(out), redirect_stderr(io.StringIO()):
                    pipeline.main(args)
                return json.loads(out.getvalue())
            with patch.object(pipeline, 'ROOT', root):
                inspected = invoke(['inspect-export', '--features', str(feature_path),
                                    '--metadata', str(metadata_path), '--inventory', str(inventory_path),
                                    '--output', str(root / 'environmental-coverage.json')])
                self.assertEqual(inspected['rows'], 6)
                self.assertIsNone(inspected['forecast_metrics'])
                imported = invoke(['ingest-acled', '--input', str(events_path),
                                   '--coverage-start', '2022-01-01', '--coverage-end', '2024-05-31',
                                   '--retrieved-at', '2024-06-02'])
                built = invoke(['build', '--features', str(feature_path), '--metadata', str(metadata_path),
                                '--inventory', str(inventory_path), '--predictor-snapshot', imported['snapshot'],
                                '--target-snapshot', imported['snapshot']])
                output = root / 'research_metrics.json'
                args = ['evaluate', '--input', built['dataset'], '--test-start', '2024-04-01',
                        '--test-end', '2024-05-01', '--output', str(output)]
                with self.assertRaises(SystemExit) as failure:
                    invoke(args)
                self.assertEqual(failure.exception.code, 2)
                self.assertFalse(output.exists())
                evaluated = invoke(args + ['--allow-retrospective'])
                self.assertEqual(evaluated['status'], 'retrospective_research_only')
                self.assertEqual(evaluated['rows_test_complete'], 2)
                self.assertTrue(output.exists())
                with open(built['dataset'], 'a') as handle:
                    handle.write('\n')
                with self.assertRaises(SystemExit):
                    invoke(args + ['--allow-retrospective'])

    def test_export_inventory_and_run_configuration_are_required(self):
        cfg, features, _ = experiment()
        with tempfile.TemporaryDirectory() as directory:
            meta = Path(directory) / 'meta.csv'
            sources = Path(directory) / 'sources.csv'
            pd.DataFrame([dict(run_id='wrong', config_json=json.dumps(cfg), config_sha256=pipeline.digest(cfg),
                               source_snapshot_ids='missing')]).to_csv(meta, index=False)
            pd.DataFrame([dict(inventory_id='other', collection='synthetic', scene_id='fake',
                               scene_time='2024-01-01')]).to_csv(sources, index=False)
            with self.assertRaisesRegex(ValueError, 'metadata runs'):
                pipeline.verify_feature_exports(features, [meta], [sources], cfg)


if __name__ == '__main__':
    unittest.main()
