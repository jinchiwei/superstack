"""Exercise safe global-preference updates without touching the real home directory."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
START = '<!-- superstack:communication:start -->'
END = '<!-- superstack:communication:end -->'


class PreferenceInstallTests(unittest.TestCase):
    def run_install(self, target, host='codex'):
        return subprocess.run([sys.executable, str(ROOT/'scripts/install-preferences'),
                               '--host', host, '--target', str(target)], capture_output=True, text=True)

    def test_preserves_existing_rules_and_reruns_without_duplicates(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder)/'AGENTS.md'
            original = '# My rules\n\nNever add AI coauthors.\n'
            target.write_text(original)
            first = self.run_install(target)
            self.assertEqual(first.returncode, 0, first.stderr)
            content = target.read_text()
            self.assertTrue(content.startswith(original))
            self.assertIn((ROOT/'preferences/communication.md').read_text().strip(), content)
            self.assertEqual(self.run_install(target).returncode, 0)
            self.assertEqual(target.read_text(), content)
            self.assertEqual(content.count(START), 1)

    def test_replaces_only_the_managed_block(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder)/'CLAUDE.md'
            target.write_text('Before\n'+START+'\nOld rule\n'+END+'\nAfter\n')
            self.assertEqual(self.run_install(target, 'claude').returncode, 0)
            content = target.read_text()
            self.assertTrue(content.startswith('Before\n'))
            self.assertTrue(content.endswith('\nAfter\n'))
            self.assertNotIn('Old rule', content)

    def test_creates_missing_parent(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder)/'new'/'CLAUDE.md'
            self.assertEqual(self.run_install(target, 'claude').returncode, 0)
            self.assertTrue(target.is_file())

    def test_malformed_markers_fail_without_changing_file(self):
        for text in [START+'\nUnfinished', END+'\n'+START, START+START+END]:
            with tempfile.TemporaryDirectory() as folder:
                target = Path(folder)/'AGENTS.md'
                target.write_text(text)
                self.assertNotEqual(self.run_install(target).returncode, 0)
                self.assertEqual(target.read_text(), text)


if __name__ == '__main__':
    unittest.main()
