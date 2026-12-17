"""Regression checks for the current offline-only CI contract."""
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]


class CICostGuardTests(unittest.TestCase):
    def test_workflows_do_not_reference_provider_secrets_or_paid_storage(self):
        for workflow in (ROOT / ".github" / "workflows").glob("*.yaml"):
            text = workflow.read_text()
            with self.subTest(workflow=workflow.name):
                self.assertNotIn("secrets.aks_security_agent", text)
                self.assertNotIn("actions/upload-artifact@", text)
                self.assertNotIn("actions/cache@", text)
                self.assertNotIn("scripts/runner-loop.sh paid", text)

    def test_preflight_has_no_provider_call(self):
        text = (ROOT / ".github/workflows/openai-preflight.yaml").read_text()
        self.assertNotIn("api.openai.com", text)
        self.assertNotIn("OPENAI_API_KEY", text)

    def test_runner_rejects_paid_mode(self):
        import subprocess
        result = subprocess.run(
            ["bash", str(ROOT / "scripts/runner-loop.sh"), "paid"],
            cwd=ROOT, capture_output=True, text=True, timeout=5,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("Paid inference disabled", result.stderr)


if __name__ == "__main__":
    unittest.main()
