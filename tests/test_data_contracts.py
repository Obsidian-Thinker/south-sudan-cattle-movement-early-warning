import csv
import tempfile
import unittest
from pathlib import Path

from scripts.check_data_contracts import validate_file
from scripts.add_special_event_features import feature_values
from scripts.build_special_events_calendar import build_rows


class DataContractTests(unittest.TestCase):
    def write_csv(self, header, rows):
        handle = tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False, newline="")
        self.addCleanup(lambda: Path(handle.name).unlink(missing_ok=True))
        with handle:
            writer = csv.DictWriter(handle, fieldnames=header)
            writer.writeheader()
            writer.writerows(rows)
        return handle.name

    def test_valid_aggregate_conflict_file(self):
        path = self.write_csv(
            ["admin_unit_id", "admin_unit_name", "admin_level", "period_start", "period_end", "event_count", "fatalities"],
            [{
                "admin_unit_id": "SS-JON",
                "admin_unit_name": "Jonglei",
                "admin_level": "state",
                "period_start": "2024-01-01",
                "period_end": "2024-01-31",
                "event_count": "12",
                "fatalities": "18",
            }],
        )
        self.assertEqual(validate_file(path, "aggregate-conflict"), [])

    def test_duplicate_aggregate_period_is_rejected(self):
        row = {
            "admin_unit_id": "SS-JON",
            "admin_unit_name": "Jonglei",
            "admin_level": "state",
            "period_start": "2024-01-01",
            "event_count": "1",
            "fatalities": "0",
        }
        path = self.write_csv(list(row), [row, row])
        errors = validate_file(path, "aggregate-conflict")
        self.assertTrue(any("duplicate key" in error for error in errors))

    def test_invalid_news_and_cattle_ranges_are_rejected(self):
        news = self.write_csv(
            ["article_id", "source", "url", "published_date", "admin_unit_id", "topic", "signal_type", "evidence_confidence", "is_retrospective"],
            [{
                "article_id": "a1",
                "source": "Example",
                "url": "not-a-url",
                "published_date": "2024-01-01",
                "admin_unit_id": "SS-JON",
                "topic": "violence",
                "signal_type": "escalation",
                "evidence_confidence": "1.4",
                "is_retrospective": "maybe",
            }],
        )
        news_errors = validate_file(news, "news-context")
        self.assertGreaterEqual(len(news_errors), 3)

        cattle = self.write_csv(
            ["observation_id", "date", "observation_type", "longitude", "latitude", "weight"],
            [{
                "observation_id": "c1",
                "date": "2024-01-01",
                "observation_type": "gps_fix",
                "longitude": "200",
                "latitude": "7",
                "weight": "-1",
            }],
        )
        cattle_errors = validate_file(cattle, "cattle-observations")
        self.assertTrue(any("longitude" in error for error in cattle_errors))
        self.assertTrue(any("weight" in error for error in cattle_errors))

    def test_special_calendar_has_seasonal_religious_and_election_context(self):
        rows = build_rows()
        names = {row["event_name"] for row in rows}
        self.assertIn("Ramadan", names)
        self.assertIn("Eid al-Adha", names)
        self.assertIn("Dry-season cattle migration", names)
        self.assertIn("Planned general election", names)

        label = {
            "period_start": "2024-10-01",
            "period_end": "2024-10-07",
            "admin_unit_name": "Jonglei",
        }
        election = next(row for row in rows if row["event_id"] == "planned-election-2024")
        values = feature_values(label, [election], window_before=7, window_after=7)
        self.assertEqual(values["election_window_active"], "1")


if __name__ == "__main__":
    unittest.main()
