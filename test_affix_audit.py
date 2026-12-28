import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from affix_audit import candidates, missing

ROOT = Path(__file__).resolve().parent
RUFF = os.environ.get('TEST_RUFF')


class AuditTests(unittest.TestCase):
    def test_example(self):
        matches = list(candidates((ROOT / 'example.py').read_text(encoding='utf-8-sig')))
        self.assertEqual([2, 4], [row for row, _ in matches])
        self.assertIn('removesuffix', matches[1][1])

    def test_does_not_match_more_complex_code(self):
        snippets = [
            "if a.startswith(b''): a = a[0:]",
            "if a.startswith(b'xx'): a = a[2:3]",
            "if a.endswith(b'xx'): a = a[:-2:1]",
            "if a.endswith(b'xx', 1): a = a[:-2]",
            "if a.startswith(b'x'): b = a[1:]",
            "if a.startswith(b'x'): a = b[1:]",
            "if a.startswith(b'x'): a = a[True:]",
            "if a.startswith('xx'): a = a[2:]",
            "if a.startswith(b'xx'): a = a[len(b'xx'):]",
            "if a.startswith(b'xx'): a=a[2:]\nelse: a=b''",
        ]
        for snippet in snippets:
            with self.subTest(snippet=snippet):
                self.assertEqual([], list(candidates(snippet)))

    @patch('affix_audit.subprocess.run')
    def test_suppresses_matches_already_reported(self, run):
        run.return_value = subprocess.CompletedProcess(
            [], 1, b'[{"code":"FURB188","location":{"row":2}}]', b'')
        self.assertEqual([4], [row for row, _ in missing(ROOT / 'example.py', 'ruff')])

    @patch('affix_audit.subprocess.run')
    def test_does_not_mistake_engine_failure_for_missing_coverage(self, run):
        run.return_value = subprocess.CompletedProcess([], 2, b'', b'invalid flag')
        with self.assertRaisesRegex(ValueError, 'invalid flag'):
            missing(ROOT / 'example.py', 'ruff')

    @unittest.skipUnless(RUFF, 'set TEST_RUFF to Ruff 0.17.7 or 0.17.8')
    def test_real_cli(self):
        result = subprocess.run(
            [sys.executable, str(ROOT / 'affix_audit.py'), '--ruff', RUFF, str(ROOT / 'example.py')],
            capture_output=True, text=True, check=True, timeout=35)
        self.assertIn("review record.removeprefix(b'DAT\\x00')", result.stdout)
        self.assertIn("review record.removesuffix(b'\\r\\n')", result.stdout)
        self.assertIn('2 candidate(s)', result.stdout)


if __name__ == '__main__':
    unittest.main()
