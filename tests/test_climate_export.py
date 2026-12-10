import json
import unittest

import pandas as pd

from research_pipeline import ROOT, digest
from scripts.inspect_climate_panel import inspect, inspect_inventory


class ClimateExportTests(unittest.TestCase):
    def setUp(self):
        self.study = json.loads((ROOT / 'config/panel_study.json').read_text())
        self.study.update(start='2013-01-01', end_exclusive='2013-03-01', states=['Unity', 'Jonglei'])
        fingerprint = digest(self.study)
        rows = []
        for state in self.study['states']:
            for month in pd.period_range('2013-01', '2013-02', freq='M'):
                cutoff = month.to_timestamp()
                rows.append(dict(state=state, month=str(month), feature_cutoff=str(cutoff.date()),
                                 observation_end=str((cutoff - pd.DateOffset(months=1)).date()),
                                 quality_ok=1, climate_valid_fraction=0.9, rainfall_anomaly_z=-0.5,
                                 ndvi_anomaly_z=0.1, study_sha256=fingerprint,
                                 run_id=self.study['study_id'] + '_' + fingerprint[:12],
                                 availability_status='retrospective'))
        self.frame = pd.DataFrame(rows)
        self.metadata = pd.DataFrame([dict(study_sha256=fingerprint, config_json=json.dumps(self.study),
                                         boundary_asset=self.study['boundary_asset'], expected_rows=4,
                                         availability_status='retrospective')])

    def test_complete_panel_is_coverage_only_without_accuracy_claims(self):
        report = inspect(self.frame, self.metadata, self.study)
        self.assertEqual(report['rows'], 4)
        self.assertEqual(report['quality_accepted'], 4)
        self.assertIsNone(report['forecast_metrics'])

    def test_missing_final_month_and_duplicate_keys_stop_inspection(self):
        for frame in [self.frame.iloc[:-1], pd.concat([self.frame, self.frame.iloc[:1]])]:
            with self.assertRaisesRegex(ValueError, 'state-month'):
                inspect(frame, self.metadata, self.study)

    def test_future_observations_and_mixed_runs_are_rejected(self):
        for field, value in [('observation_end', '2013-01-15'), ('study_sha256', 'changed')]:
            frame = self.frame.copy()
            frame.loc[0, field] = value
            with self.assertRaises(ValueError):
                inspect(frame, self.metadata, self.study)

    def test_quality_failure_cannot_have_filled_anomalies(self):
        frame = self.frame.copy()
        frame.loc[0, ['quality_ok', 'climate_valid_fraction']] = [0, 0.5]
        with self.assertRaisesRegex(ValueError, 'filled'):
            inspect(frame, self.metadata, self.study)
        frame.loc[0, ['rainfall_anomaly_z', 'ndvi_anomaly_z']] = float('nan')
        self.assertEqual(inspect(frame, self.metadata, self.study)['quality_withheld'], 1)

    def test_inventory_checks_every_window_and_rejects_missing_or_future_scenes(self):
        study = dict(self.study, baseline_start_year=2001, baseline_end_year=2001)
        windows = [('study', str(month), month.to_timestamp() - pd.DateOffset(months=1))
                   for month in pd.period_range('2013-01', '2013-02', freq='M')]
        windows += [('climatology', f'2001-{month:02d}', pd.Timestamp(2001, month, 1))
                    for month in range(1, 13)]
        rows = []
        for role, key, end in windows:
            start = end - pd.DateOffset(months=3)
            for collection, dates in [
                    ('UCSB-CHG/CHIRPS/DAILY', pd.date_range(start, end - pd.Timedelta(days=1))),
                    ('MODIS/061/MOD13Q1', [start])]:
                for day in dates:
                    rows.append(dict(role=role, window_id=key, observation_start=str(start.date()),
                                     observation_end=str(end.date()), collection_id=collection,
                                     scene_id=collection + '/' + day.strftime('%Y_%m_%d' if collection == 'MODIS/061/MOD13Q1' else '%Y%m%d'),
                                     scene_time_start=day.value // 1_000_000, study_sha256=digest(study),
                                     run_id=study['study_id'] + '_' + digest(study)[:12]))
        inventory = pd.DataFrame(rows)
        self.assertEqual(inspect_inventory(inventory, study)['windows'], 14)
        with self.assertRaisesRegex(ValueError, 'Incomplete daily'):
            inspect_inventory(inventory.iloc[1:], study)
        changed = inventory.copy()
        changed.loc[0, 'scene_time_start'] = pd.Timestamp('2030-01-01').value // 1_000_000
        with self.assertRaisesRegex(ValueError, 'time interval'):
            inspect_inventory(changed, study)


if __name__ == '__main__':
    unittest.main()
