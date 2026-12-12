
import unittest

from tools.calculator import engineering_calculator


class CalculatorTests(unittest.TestCase):

    def test_addition(self):
        self.assertEqual(
            engineering_calculator("10 + 20"),
            "Result: 30"
        )

    def test_percentage(self):
        self.assertEqual(
            engineering_calculator("84000 * 0.15"),
            "Result: 12600.0"
        )

    def test_power(self):
        self.assertEqual(
            engineering_calculator("2 ** 3"),
            "Result: 8"
        )

    def test_division_by_zero(self):
        result = engineering_calculator("10 / 0")
        self.assertIn("Calculation error", result)

    def test_unsupported_expression(self):
        result = engineering_calculator("import os")
        self.assertIn("Calculation error", result)


if __name__ == "__main__":
    unittest.main()
