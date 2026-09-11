import tempfile
import unittest
from pathlib import Path

from scripts import validate_localization_debt


class LocalizationDebtTest(unittest.TestCase):
    def test_current_producers_do_not_exceed_debt_budget(self) -> None:
        root = Path(__file__).resolve().parents[1]
        self.assertEqual([], validate_localization_debt.validate(root))

    def test_new_path_literal_and_constructor_are_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "producer.py"
            path.write_text('x = "be/src/new_route.cpp"\ny = RootCauseHypothesis()\n', encoding="utf-8")
            paths, constructors, _ = validate_localization_debt.source_debt(path)
            self.assertEqual(1, paths)
            self.assertEqual(1, constructors)

    def test_forbidden_inline_path_table_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "producer.py"
            path.write_text("PRODUCTION_EXPANSION_PATHS = {}\n", encoding="utf-8")
            _, _, forbidden = validate_localization_debt.source_debt(path)
            self.assertEqual({"PRODUCTION_EXPANSION_PATHS"}, forbidden)
