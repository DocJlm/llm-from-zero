"""Exercise ZIP notice verification with a disposable Git index and tiny original archives."""
from importlib.util import module_from_spec, spec_from_file_location
from io import BytesIO
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile


SPEC = spec_from_file_location('notices', Path(__file__).resolve().parents[1]/'scripts/experiment-notices.py')
notices = module_from_spec(SPEC)
SPEC.loader.exec_module(notices)
BOOK = b'fixture: license'
NAME = 'labs/fixture/book.zip'


def example(text):
    out = BytesIO()
    with ZipFile(out, 'w') as archive:
        archive.writestr('LICENSE.md', BOOK)
        archive.writestr('THIRD_PARTY_NOTICES.md', b'fixture: original')
        archive.writestr('readme.txt', text)
    return out.getvalue()


class IndexedNoticeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='book-notice-')
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.public = self.root/'docs/public'
        self.file = self.public/NAME
        self.file.parent.mkdir(parents=True)
        self.rel = self.file.relative_to(self.root).as_posix()
        self.input = example(b'old')
        self.file.write_bytes(self.input)
        self.git('init', '--quiet', '--object-format=sha1')
        self.git('config', 'core.autocrlf', 'false')
        self.git('add', '--force', '--', self.rel)
        env = patch.multiple(notices, ROOT=self.root, PUBLIC=self.public)
        env.start()
        self.addCleanup(env.stop)

    def git(self, *args):
        return subprocess.check_output(['git', *args], cwd=self.root)

    def hide(self):
        self.git('update-index', '--skip-worktree', self.rel)
        self.file.unlink()

    def inspect(self, data=None):
        return notices.inspect(NAME, notices.sha(data if data is not None else self.input),
                               notices.sha(BOOK), {}, notices.indexed_archives())

    def test_omitted_matches_present_without_recreating_a_file(self):
        expected = self.inspect()
        self.hide()
        self.assertEqual(expected, self.inspect())
        self.assertFalse(self.file.exists())
        self.assertEqual(self.git('ls-files', '-t', self.rel)[:2], b'S ')

    def test_unintentional_deletion_is_not_an_omission(self):
        self.file.unlink()
        with self.assertRaisesRegex(ValueError, 'not marked'):
            self.inspect()
        self.assertFalse(self.file.exists())

    def test_changed_disk_archive_and_updated_chart_cannot_hide_unstaged_edit(self):
        changed = example(b'new')
        self.file.write_bytes(changed)
        with self.assertRaisesRegex(ValueError, 'index'):
            self.inspect(changed)
        self.git('add', '--', self.rel)
        self.assertEqual(self.inspect(changed)['sha256'], notices.sha(changed))

    def test_staged_edit_with_old_disk_file_and_old_chart(self):
        self.file.write_bytes(example(b'new'))
        self.git('add', '--', self.rel)
        self.file.write_bytes(self.input)
        with self.assertRaisesRegex(ValueError, 'index'):
            self.inspect()

    def test_omitted_archive_still_checks_chart(self):
        self.hide()
        with self.assertRaisesRegex(ValueError, 'checksum'):
            self.inspect(example(b'new'))

    def test_modified_output_with_skip_bit_is_not_ignored(self):
        self.hide()
        self.file.write_bytes(example(b'new'))
        with self.assertRaises(ValueError):
            self.inspect()

    def test_no_git_fallback_for_a_directory(self):
        self.hide()
        self.file.mkdir()
        with self.assertRaisesRegex(ValueError, 'regular'):
            self.inspect()

    def test_link_is_not_followed(self):
        with patch.object(Path, 'is_symlink', return_value=True):
            with self.assertRaisesRegex(ValueError, 'link'):
                self.inspect()


if __name__ == '__main__':
    unittest.main()
