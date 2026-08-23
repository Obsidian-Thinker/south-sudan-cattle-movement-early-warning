import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
GEE_SCRIPT = (ROOT / "gee" / "cattle_movement_risk_model.js").read_text()
VALIDATOR = (ROOT / "validate_model.py").read_text()


class RepositorySafetyTests(unittest.TestCase):
    def test_gee_weights_sum_to_one(self):
        names = [
            "EWI_CATTLE_CONVERGENCE_WEIGHT",
            "EWI_CONFLICT_RISK_WEIGHT",
            "EWI_RESOURCE_STRESS_WEIGHT",
            "EWI_ACCESS_CONSTRAINTS_WEIGHT",
        ]
        values = []
        for name in names:
            match = re.search(rf"var {name} = ([0-9.]+);", GEE_SCRIPT)
            self.assertIsNotNone(match, name)
            values.append(float(match.group(1)))
        self.assertAlmostEqual(sum(values), 1.0)

    def test_synthetic_mode_is_explicitly_labeled(self):
        self.assertIn("CONFLICT_DATA_MODE = 'asset'", GEE_SCRIPT)
        self.assertIn("CONFLICT_DATA_MODE === 'none'", GEE_SCRIPT)
        self.assertIn("'synthetic_demo'", GEE_SCRIPT)
        self.assertIn("Synthetic conflict hotspots are enabled", GEE_SCRIPT)
        self.assertIn("NOT VALIDATED FOR OPERATIONAL DECISIONS", GEE_SCRIPT)

    def test_recent_water_and_cattle_inputs_are_explicit(self):
        self.assertIn("LANDSAT/LC08/C02/T1_L2", GEE_SCRIPT)
        self.assertIn("LANDSAT/LC09/C02/T1_L2", GEE_SCRIPT)
        self.assertIn("landsat_water_change_30d", GEE_SCRIPT)
        self.assertIn("CATTLE_OBSERVATIONS_MODE = 'none'", GEE_SCRIPT)
        self.assertIn("not in EWI", GEE_SCRIPT)
        self.assertIn("FAO/GAUL/2015/level1", GEE_SCRIPT)
        self.assertIn("south_sudan_admin1_model_summary", GEE_SCRIPT)

    def test_ethnic_risk_surface_is_not_in_model(self):
        self.assertNotIn("ethnicBoundaryRisk", GEE_SCRIPT)
        self.assertNotIn("var humanScore", GEE_SCRIPT)

    def test_validator_does_not_impute_missing_ewi(self):
        self.assertNotIn("fillna", VALIDATOR)
        self.assertIn("will not impute scores", VALIDATOR)
        self.assertIn("No deployment recommendation", VALIDATOR)


if __name__ == "__main__":
    unittest.main()
