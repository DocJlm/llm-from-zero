"""Exercise the tutorial's staging and ignore claims with two local Git repositories."""
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory


def check(root):
    env = {k:v for k,v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_ALLOW_PROTOCOL="file",
               GIT_AUTHOR_DATE="2020-01-01T00:00:00+00:00", GIT_COMMITTER_DATE="2020-01-01T00:00:00+00:00")
    def git(folder, *args):
        return subprocess.run(["git", "-c", "user.name=Reader", "-c", "user.email=reader@example.invalid",
                               "-c", "core.autocrlf=false", "-C", str(folder), *args], env=env,
                              check=True, capture_output=True, encoding="utf8").stdout.rstrip("\n")

    work = root / "work"
    bare = root / "classroom.git"
    git(root, "init", "-b", "main", str(work))
    git(root, "init", "--bare", "-b", "main", str(bare))
    git(work, "remote", "add", "origin", str(bare))
    tracked = work / "previous.run"
    tracked.write_bytes(b"v1\n")
    git(work, "add", "previous.run")
    git(work, "commit", "-m", "First observation")
    git(work, "push", "origin", "main")
    first = git(bare, "rev-parse", "main")

    (work / ".gitignore").write_bytes(b"*.run\n")
    (work / "new.run").write_bytes(b"discarded scratch\n")
    tracked.write_bytes(b"v2\n")
    git(work, "add", ".")
    staged = git(work, "diff", "--cached", "--name-only").splitlines()
    assert staged == [".gitignore", "previous.run"]
    tracked.write_bytes(b"v3\n")
    git(work, "commit", "-m", "Save staged v2")
    second = git(work, "rev-parse", "HEAD")
    remote_before_push = git(bare, "rev-parse", "main")
    assert second != first == remote_before_push
    assert git(work, "show", "HEAD:previous.run") == "v2" and tracked.read_bytes() == b"v3\n"
    git(work, "push", "origin", "main")
    assert git(bare, "rev-parse", "main") == second and git(bare, "show", "main:previous.run") == "v2"
    remote_names = git(bare, "ls-tree", "--name-only", "main").splitlines()
    assert remote_names == staged and git(work, "check-ignore", "new.run") == "new.run"
    return dict(git=git(root,"--version"), first=first, second=second, remote_before_second_push=remote_before_push,
                staged=staged, local_working_copy="v3", second_commit_contents="v2", remote_after_push=second,
                remote_names=remote_names, ignored_untracked="new.run", transport="local file paths")


if __name__ == "__main__":
    assert __debug__
    with TemporaryDirectory() as tmp:
        print(json.dumps(check(Path(tmp)), indent=2, ensure_ascii=False))
