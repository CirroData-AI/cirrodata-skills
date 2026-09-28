import tempfile
import unittest
from pathlib import Path
from unittest import mock

from scripts import validate_skill_product


ROOT = Path(__file__).resolve().parents[1]


class SkillProductTest(unittest.TestCase):
    def test_repository_skill_product_is_valid(self):
        self.assertEqual([], validate_skill_product.validate(ROOT))

    def test_compatibility_skill_cannot_be_implicit(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            skill_dir = root / "skills" / "legacy-stage"
            (skill_dir / "agents").mkdir(parents=True)
            (skill_dir / "SKILL.md").write_text(
                "---\nname: legacy-stage\ndescription: Explicit compatibility stage for a test workflow.\n---\n\n"
                "Use CIRRODATA_SKILLS_ROOT, cirrodata-skills root, and "
                "make -C \"$CIRRODATA_SKILLS_ROOT\".\n",
                encoding="utf-8",
            )
            (skill_dir / "agents" / "openai.yaml").write_text(
                "interface:\n"
                "  display_name: \"Legacy Stage\"\n"
                "  short_description: \"Explicit compatibility workflow stage\"\n"
                "  default_prompt: \"Use $legacy-stage for this explicit stage.\"\n",
                encoding="utf-8",
            )
            errors = validate_skill_product.validate_skill(root, "legacy-stage", compatibility=True)
            self.assertIn(
                "compatibility skill legacy-stage must disable implicit invocation",
                errors,
            )

    def test_public_prompt_must_name_the_skill(self):
        agent = {
            "interface": {
                "display_name": "Public Stage",
                "short_description": "A sufficiently long public stage description",
                "default_prompt": "Use the public workflow.",
            }
        }
        with mock.patch.object(validate_skill_product, "read_yaml", return_value=agent):
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                skill_dir = root / "skills" / "public-stage"
                (skill_dir / "agents").mkdir(parents=True)
                (skill_dir / "SKILL.md").write_text(
                    "---\nname: public-stage\ndescription: Public workflow stage used for testing.\n---\n\n"
                    "Use CIRRODATA_SKILLS_ROOT, cirrodata-skills root, and "
                    "make -C \"$CIRRODATA_SKILLS_ROOT\".\n",
                    encoding="utf-8",
                )
                errors = validate_skill_product.validate_skill(root, "public-stage", compatibility=False)
        self.assertIn("default_prompt for public-stage must mention $public-stage", errors)

    def test_candidate_skill_documents_strict_evidence_and_scratch_contract(self):
        skill = ROOT / "skills/doris-candidate-patch"
        text = (skill / "SKILL.md").read_text(encoding="utf-8")
        contract = (skill / "references/candidate-contract.md").read_text(encoding="utf-8")
        combined = text + contract
        self.assertIn("current run", combined)
        self.assertIn("Manifest-authorized source path", combined)
        self.assertIn("Reject absolute paths", combined)
        self.assertIn("candidate/.scratch/", combined)
        self.assertIn("Finalize once per attempt", combined)

    def test_compatibility_skills_cannot_bypass_cli_or_write_under_bundle(self):
        for name in ("doris-patch-plan", "doris-context-pack", "doris-regression-evidence"):
            with self.subTest(skill=name):
                text = (ROOT / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
                self.assertNotRegex(text, validate_skill_product.DIRECT_SCRIPT_PATTERN)
                self.assertNotIn(".skill-runs/", text)
                self.assertNotIn("CIRRODATA_SKILLS_ROOT/.generated", text)
                self.assertIn("cirrodata-skills bootstrap-check", text)
                self.assertIn("cirrodata-skills make --workspace", text)

    def test_declared_skill_script_versions_match_implementations(self):
        self.assertEqual([], validate_skill_product.validate(ROOT))

    def test_all_skills_use_bounded_progressive_disclosure(self):
        for skill_md in (ROOT / "skills").glob("*/SKILL.md"):
            with self.subTest(skill=skill_md.parent.name):
                text = skill_md.read_text(encoding="utf-8")
                frontmatter = validate_skill_product.read_frontmatter(skill_md)
                self.assertLessEqual(len(text.splitlines()), 40)
                self.assertLessEqual(len(frontmatter["description"]), 200)
                self.assertTrue(list((skill_md.parent / "references").glob("*.md")))
                self.assertIn("references/", text)

    def test_default_skill_documents_the_real_doctor_scope(self):
        text = (ROOT / "skills/doris-repair-cycle/SKILL.md").read_text(encoding="utf-8")
        self.assertIn('cirrodata-skills doctor --repo "$CIRRODATA_REPO" --base-ref "$BASE_REF"', text)
        self.assertNotIn("doctor --workspace", text)


if __name__ == "__main__":
    unittest.main()
