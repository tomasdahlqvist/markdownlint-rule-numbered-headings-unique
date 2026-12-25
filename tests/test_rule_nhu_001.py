"""Integration tests for the PyMarkdownLnt plugin."""

import json
import re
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

    def test_shared_scan_and_fix_cases(self) -> None:
        cases = json.loads(
            (Path(__file__).parents[1] / "test" / "shared-cases.json").read_text(
                encoding="utf-8"
            )
        )
        for case in cases:
            with self.subTest(case=case["name"]), tempfile.TemporaryDirectory() as temp_dir:
                file = Path(temp_dir) / "document.md"
                file.write_text(case["input"], encoding="utf-8", newline="\n")
                command = [
                    str(PYMARKDOWN),
                    "--add-plugin",
                    str(PLUGIN_PATH),
                    "--disable-rules",
                    "*",
                    "--enable-rules",
                    "NHU001",
                ]
                scan = subprocess.run(
                    [*command, "scan", str(file)],
                    capture_output=True,
                    check=False,
                    text=True,
                )
                self.assertEqual(scan.returncode, 1, scan.stdout + scan.stderr)
                lines = [
                    int(line)
                    for line in re.findall(r":(\d+):\d+:.*NHU001", scan.stdout)
                ]
                self.assertEqual(sorted(lines), case["violations"], scan.stdout + scan.stderr)
                fixed = subprocess.run(
                    [*command, "fix", str(file)],
                    capture_output=True,
                    check=False,
                    text=True,
                )
                self.assertIn(fixed.returncode, (0, 3), fixed.stdout + fixed.stderr)
                self.assertEqual(fixed.stderr, "")
                self.assertEqual(file.read_text(encoding="utf-8"), case["fixed"])
                again = subprocess.run(
                    [*command, "fix", str(file)],
                    capture_output=True,
                    check=False,
                    text=True,
                )
                self.assertEqual(again.returncode, 0, again.stdout + again.stderr)
                self.assertEqual(file.read_text(encoding="utf-8"), case["fixed"])

    def test_fix_respects_pragma_and_preserves_line_endings(self) -> None:
        content = (
            "# Document\r\n\r\n## Item 1\r\n\r\n"
            "<!-- pyml disable-next-line NHU001 -->\r\n"
            "## Item 1\r\n\r\n## Item 1\r\n"
        )
        expected = content[: content.rfind("## Item 1")] + "## Item 3\r\n"
        with tempfile.TemporaryDirectory() as temp_dir:
            file = Path(temp_dir) / "document.md"
            file.write_bytes(content.encode("utf-8"))
            fixed = subprocess.run(
                [
                    str(PYMARKDOWN),
                    "--add-plugin",
                    str(PLUGIN_PATH),
                    "--disable-rules",
                    "*",
                    "--enable-rules",
                    "NHU001",
                    "fix",
                    str(file),
                ],
                capture_output=True,
                check=False,
                text=True,
            )
            self.assertEqual(fixed.returncode, 3, fixed.stdout + fixed.stderr)
            self.assertEqual(file.read_bytes(), expected.encode("utf-8"))

    def test_fix_with_other_enabled_rules(self) -> None:
        content = "# Document\n\n## Item 1\n\n## Item 1\n\n## Item 9\n"
        with tempfile.TemporaryDirectory() as temp_dir:
            file = Path(temp_dir) / "document.md"
            file.write_text(content, encoding="utf-8", newline="\n")
            fixed = subprocess.run(
                [
                    str(PYMARKDOWN),
                    "--add-plugin",
                    str(PLUGIN_PATH),
                    "fix",
                    str(file),
                ],
                capture_output=True,
                check=False,
                text=True,
            )
            self.assertEqual(fixed.returncode, 3, fixed.stdout + fixed.stderr)
            self.assertEqual(
                file.read_text(encoding="utf-8"),
                "# Document\n\n## Item 1\n\n## Item 10\n\n## Item 9\n",
            )


if __name__ == "__main__":
    unittest.main()
