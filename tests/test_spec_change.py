from __future__ import annotations

import unittest

from scripts import spec_change


class SpecChangeTaskBindingTest(unittest.TestCase):
    def test_backup_restore_plan_does_not_inherit_wrong_result_requirements(self) -> None:
        plan = {
            "task": {
                "task_type": "bugfix",
                "inferred_modules": ["Cloud", "BackupRestore"],
            },
            "candidate_root_causes": [
                {"reason": "Check restore state and replica semantics."}
            ],
        }

        change_type = spec_change.infer_change_type(
            "Fix cloud restore reserve_replica after FE restart", plan
        )
        requirements = spec_change.requirement_lines(
            change_type, "", {"status": "imported_from_issue"}
        )

        self.assertEqual("bugfix_backup_restore", change_type)
        self.assertTrue(any("metadata replay" in item for item in requirements))
        self.assertFalse(any("Nereids" in item for item in requirements))


if __name__ == "__main__":
    unittest.main()
