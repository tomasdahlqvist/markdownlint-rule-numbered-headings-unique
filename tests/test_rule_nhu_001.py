"""Integration tests for the PyMarkdownLnt plugin."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import pymarkdownlnt_rule_numbered_headings_unique as plugin_package

PYMARKDOWN = Path(sys.executable).parent / (
    "pymarkdown.exe" if sys.platform == "win32" else "pymarkdown"
)
PLUGIN_PATH = Path(plugin_package.__file__).with_name("rule_nhu_001.py")


class RuleNhu001Tests(unittest.TestCase):
    def run_pymarkdown(self, content: str) -> subprocess.CompletedProcess[str]:
        with tempfile.TemporaryDirectory() as temp_dir:
            markdown_file = Path(temp_dir) / "document.md"
            markdown_file.write_text(content, encoding="utf-8")
            return subprocess.run(
                [
                    str(PYMARKDOWN),
                    "--add-plugin",
                    str(PLUGIN_PATH),
                    "--disable-rules",
                    "MD024",
                    "scan",
                    str(markdown_file),
                ],
                capture_output=True,
                check=False,
                text=True,
            )

    def test_reports_duplicate_generated_and_custom_heading_ids(self) -> None:
        result = self.run_pymarkdown(
            "# Release notes\n\n"
            "## Release 1\n\n"
            "### release-1\n\n"
            "## Other {#release-1}\n"
        )

        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("NHU001", result.stdout + result.stderr)
        self.assertGreaterEqual((result.stdout + result.stderr).count("NHU001"), 2)

    def test_allows_unique_numbers_and_ignores_code_blocks(self) -> None:
        result = self.run_pymarkdown(
            "# Release notes\n\n"
            "## Release 1\n\n"
            "## Release 2\n\n"
            "````markdown\n"
            "## Release 1\n"
            "````\n"
        )

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertNotIn("NHU001", result.stdout + result.stderr)

    def test_reports_setext_heading_duplicates(self) -> None:
        result = self.run_pymarkdown(
            "# Release notes\n\n"
            "Release 2\n"
            "---------\n\n"
            "## Release 2\n"
        )

        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("NHU001", result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
