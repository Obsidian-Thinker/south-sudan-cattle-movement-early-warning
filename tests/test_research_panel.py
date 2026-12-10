"""Synthetic source records verify ambiguity and temporal separation."""
import json
import unittest

import pandas as pd

from research_panel import STUDY_PATH, make_targets


def record(identity=1, start='2020-12-05', end=None, **changes):
    row = dict(id=identity, country='South Sudan', year=int(start[:4]), adm_1='Unity state',
               date_start=start, date_end=end or start, date_prec=1, where_prec=1,
               event_clarity=1, type_of_violence=2)
    return dict(row, **changes)


class PanelTests(unittest.TestCase):
    def setUp(self):
        self.study = json.loads(STUDY_PATH.read_text())

    def row(self, panel, state, month):
        return panel[(panel.state == state) & (panel.month == month)].iloc[0]

    def test_month_precision_and_state_precision_are_not_treated_as_exact_points(self):
        panel, report = make_targets(pd.DataFrame([record(start='2020-12-01', end='2020-12-31',
                                                        date_prec=4, where_prec=4)]), self.study)
        self.assertEqual(self.row(panel, 'Unity', '2020-12').conflict_occurred, 1)
        self.assertEqual(report['annual_feasibility'][0]['exact_day_and_location'], 0)
        self.assertEqual(len(panel), 1560)
        self.assertIsNone(report['forecast_metrics'])

    def test_cross_month_dates_create_unknowns_in_every_possible_month(self):
        panel, _ = make_targets(pd.DataFrame([record(start='2020-12-30', end='2021-01-02', date_prec=2)]), self.study)
        for month in ['2020-12', '2021-01']:
            row = self.row(panel, 'Unity', month)
            self.assertTrue(pd.isna(row.conflict_occurred))
            self.assertEqual(row.label_status, 'uncertain')

    def test_country_only_location_does_not_become_one_precise_state(self):
        panel, _ = make_targets(pd.DataFrame([record(where_prec=5)]), self.study)
        december = panel[panel.month == '2020-12']
        self.assertEqual(december.conflict_occurred.isna().sum(), 10)

    def test_positive_record_dominates_ambiguity_without_erasing_flag(self):
        panel, _ = make_targets(pd.DataFrame([record(), record(identity=2, event_clarity=2)]), self.study)
        row = self.row(panel, 'Unity', '2020-12')
        self.assertEqual(row.conflict_occurred, 1)
        self.assertEqual(row.uncertain_record_count, 1)

    def test_history_excludes_current_and_future_target_records(self):
        panel, _ = make_targets(pd.DataFrame([record(), record(identity=2, start='2021-01-10')]), self.study)
        december = self.row(panel, 'Unity', '2020-12')
        january = self.row(panel, 'Unity', '2021-01')
        self.assertEqual(december.history_record_count_1m, 0)
        self.assertEqual(january.history_record_count_1m, 1)
        self.assertEqual(january.eligible_record_count, 1)
        self.assertEqual(december.split, 'train')
        self.assertEqual(january.split, 'tune')

    def test_duplicate_events_unmapped_states_and_invalid_codes_fail(self):
        for rows in [[record(), record()], [record(adm_1='Unknown state')], [record(date_prec=0)],
                     [record(start='2021-01-10', end='2021-01-01')]]:
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                make_targets(pd.DataFrame(rows), self.study)


if __name__ == '__main__':
    unittest.main()
