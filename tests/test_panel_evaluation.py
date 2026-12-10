import json
import unittest

import pandas as pd

from evaluate_panel import evaluate, threshold
from research_pipeline import ROOT


class PanelEvaluationTests(unittest.TestCase):
    def setUp(self):
        self.study = json.loads((ROOT / 'config/panel_study.json').read_text())
        self.plan = json.loads((ROOT / 'config/panel_analysis.json').read_text())
        self.plan['bootstrap_replicates'] = 20
        rows = []
        for year in [2019, 2022, 2024]:
            for month in range(1, 7):
                for state_index, state in enumerate(self.study['states'][:4]):
                    row = dict(state=state, month=f'{year}-{month:02d}',
                               conflict_occurred=(state_index + month) % 2, quality_ok=1,
                               rainfall_anomaly_z=(month - 3) / 3, ndvi_anomaly_z=state_index / 3)
                    for window in [1, 3, 12]:
                        row[f'history_record_count_{window}m'] = (state_index + month) % 3
                        row[f'history_uncertain_months_{window}m'] = 0
                    rows.append(row)
        self.frame = pd.DataFrame(rows)

    def test_test_labels_do_not_change_fitted_parameters_or_tuned_thresholds(self):
        first, _ = evaluate(self.frame, self.study, self.plan)
        changed = self.frame.copy()
        later = changed.month.str.startswith('2024')
        changed.loc[later, 'conflict_occurred'] = 1 - changed.loc[later, 'conflict_occurred']
        second, _ = evaluate(changed, self.study, self.plan)
        self.assertEqual(first['training_only_fitted_parameter_sha256'], second['training_only_fitted_parameter_sha256'])
        for model in first['metrics']:
            self.assertEqual(first['metrics'][model]['threshold'], second['metrics'][model]['threshold'])

    def test_quality_and_unknown_labels_define_shared_model_rows(self):
        frame = self.frame.copy()
        frame.loc[frame.index[-1], 'quality_ok'] = 0
        frame.loc[frame.index[-2], 'conflict_occurred'] = float('nan')
        report, predictions = evaluate(frame, self.study, self.plan)
        self.assertEqual({item['rows'] for item in report['metrics'].values()}, {22})
        self.assertEqual(report['uncertain_label_scenarios_not_ground_truth']['all_uncertain_assigned_0']['assumed_labels'], 1)
        self.assertEqual(len(predictions[predictions.split.eq('test')]), 23)

    def test_single_class_later_period_stops_metrics(self):
        frame = self.frame.copy()
        frame.loc[frame.month.str.startswith('2024'), 'conflict_occurred'] = 0
        with self.assertRaisesRegex(ValueError, 'both outcomes'):
            evaluate(frame, self.study, self.plan)


if __name__ == '__main__':
    unittest.main()
