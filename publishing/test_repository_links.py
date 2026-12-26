"""Run the repository-link check on a tiny Git history with an unrelated commit."""
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import prepare


class RepositoryLinks(unittest.TestCase):
    base = "https://github.com/DocJlm/llm-from-zero/"

    @classmethod
    def setUpClass(cls):
        temp = TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name)

        def git(*args, data=b""):
            return subprocess.check_output(["git", "-c", "user.name=Fixture", "-c",
                "user.email=fixture@example.invalid", *args], cwd=cls.root, input=data).decode().strip()

        git("init", "-q", "--initial-branch=edition")
        blob = git("hash-object", "-w", "--stdin", data=b"reader\n")
        sub = git("mktree", data=f"100644 blob {blob}\t甲 乙.txt\n".encode())
        tree = git("mktree", data=f"040000 tree {sub}\tdocs\n".encode())
        cls.old = git("commit-tree", tree, "-m", "old")
        cls.side = git("commit-tree", tree, "-m", "outside")
        cls.tip = git("commit-tree", tree, "-p", cls.old, "-m", "release")
        git("update-ref", "refs/heads/edition", cls.tip)

    def check(self, *items):
        with patch.object(prepare, "ROOT", self.root):
            return prepare.repository_targets(prepare.anchors(
                "".join(f'<a href="{self.base}{s}">read</a>' for s in items).encode()), self.tip)

    def test_branch_and_ancestor(self):
        a = self.check("tree/main/docs", "blob/main/docs/甲%20乙.txt#L1",
                       "blob/main/docs/甲%20乙.txt#L3", "edit/main/docs/甲%20乙.txt?x=1",
                       f"blob/{self.old}/docs/甲%20乙.txt", "releases/download/v1.0.0/test.zip")
        self.assertEqual(a["fixed_revisions"], [self.old])
        self.assertEqual(a["routes"], 4)
        self.assertNotEqual(a["sha256"], self.check("tree/main/docs")["sha256"])

    def test_outside_or_unknown_history(self):
        for ref in (self.side, "f" * 40, "test"):
            with self.subTest(ref=ref), self.assertRaisesRegex(ValueError, "revision|Revision"):
                self.check(f"blob/{ref}/docs/甲%20乙.txt")

    def test_path_and_type(self):
        for path in ("tree/main/docs/甲%20乙.txt", "blob/main/docs", "edit/main/docs/no.txt",
                     "blob/main/%2e%2e/docs", "tree/main/docs%0AHEAD:", "blob/main/"):
            with self.subTest(path=path), self.assertRaisesRegex(ValueError, "repository"):
                self.check(path)


if __name__ == "__main__":
    unittest.main()
