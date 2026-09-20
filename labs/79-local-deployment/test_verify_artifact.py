"""One small unittest suite; only temporary three-byte text fixtures."""

from contextlib import redirect_stderr, redirect_stdout
import io
from pathlib import Path
import tempfile
import unittest

import verify_artifact as helper


CONTENT = b"abc"
CONTENT_SHA256 = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"


class ArtifactVerificationTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="llm-artifact-unit-")
        self.addCleanup(self.temporary.cleanup)
        self.path = Path(self.temporary.name) / "tiny-input.txt"
        self.path.write_bytes(CONTENT)

    def test_valid_identity_and_input_unchanged(self):
        result = helper.verify_file(
            self.path, expected_size=3, expected_sha256=CONTENT_SHA256
        )
        self.assertEqual(result["size_bytes"], 3)
        self.assertEqual(result["sha256"], CONTENT_SHA256)
        self.assertEqual(self.path.read_bytes(), CONTENT)

    def test_wrong_hash_rejected_and_input_unchanged(self):
        with self.assertRaisesRegex(helper.VerificationError, "SHA-256 不符"):
            helper.verify_file(self.path, expected_size=3, expected_sha256="0" * 64)
        self.assertEqual(self.path.read_bytes(), CONTENT)

    def test_wrong_size_rejected_and_input_unchanged(self):
        with self.assertRaisesRegex(helper.VerificationError, "大小不符"):
            helper.verify_file(
                self.path, expected_size=4, expected_sha256=CONTENT_SHA256
            )
        self.assertEqual(self.path.read_bytes(), CONTENT)

    def test_missing_file_is_not_created(self):
        missing = self.path.with_name("missing-input.txt")
        with self.assertRaises(FileNotFoundError):
            helper.verify_file(
                missing, expected_size=3, expected_sha256=CONTENT_SHA256
            )
        self.assertFalse(missing.exists())

    def test_cli_failures_are_nonzero_without_success_output(self):
        for path in [self.path.with_name("missing-input.txt"), self.path]:
            with self.subTest(path=path.name):
                stdout, stderr = io.StringIO(), io.StringIO()
                with redirect_stdout(stdout), redirect_stderr(stderr):
                    code = helper.main([str(path)])
                self.assertNotEqual(code, 0)
                self.assertEqual(stdout.getvalue(), "")
                self.assertIn("校验失败", stderr.getvalue())
        self.assertEqual(self.path.read_bytes(), CONTENT)


if __name__ == "__main__":
    unittest.main(verbosity=2)
