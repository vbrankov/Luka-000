import unittest
from game.policeman import Policeman


class TestPoliceman(unittest.TestCase):
    def test_patrol_reduces_stamina(self):
        p = Policeman(name="Test", badge_number="000")
        start = p.stamina
        _ = p.patrol("TestArea")
        self.assertLess(p.stamina, start)

    def test_attempt_arrest_outcome_boolean(self):
        p = Policeman(name="Test", badge_number="000")
        result = p.attempt_arrest(suspect_resistance=0.0)
        self.assertIsInstance(result, bool)

    def test_use_taser_depletes_charges(self):
        p = Policeman(name="Test", badge_number="000", taser_charges=1)
        outcome = p.use_taser(suspect_resistance=0.0)
        self.assertIn(outcome, ("taser_hit", "taser_miss", None))
        self.assertEqual(p.taser_charges, 0)


if __name__ == "__main__":
    unittest.main()
