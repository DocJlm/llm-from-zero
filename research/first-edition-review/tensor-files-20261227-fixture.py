"""Independent byte checks for the missing-marker exercise and the random model."""
import hashlib
from contextlib import chdir, redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "labs/122-capability-project"))
os.environ.update(HF_HUB_OFFLINE="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1")
import torch
import transformers
from public_engine_v1 import read_checkpoint
from test_public_pipeline_v1 import tiny


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    name = "capability-project-v2.zip"
    value, = [s for s in (ROOT / "docs/public/labs/archive-checksums.txt").read_text("utf8").splitlines()
              if s.endswith("/" + name)]
    expected, path = value.split("  ")
    archive = ROOT / "docs/public" / path
    assert sha(archive.read_bytes()) == expected
    folder = "labs/122-capability-project/results/public-pipeline-checks-v1/"
    with TemporaryDirectory(prefix="book-fixture-") as td, ZipFile(archive) as z:
        root = Path(td)
        model = tiny().eval()
        model.save_pretrained(root, safe_serialization=True)
        original = z.read(folder + "tiny-local-model/model.safetensors")
        assert (root / "model.safetensors").read_bytes() == original
        unmarked = root / folder / "unmarked.pt"
        target = root / folder / "full-continuous/step-003.pt"
        target.parent.mkdir(parents=True)
        unmarked.write_bytes(z.read(folder + unmarked.name))
        target.write_bytes(z.read(folder + "full-continuous/" + target.name))
        marker = target.with_suffix(".identity.json")
        marker.write_bytes(z.read(folder + "full-continuous/" + marker.name))
        data = target.read_bytes()
        assert data == unmarked.read_bytes()
        assert folder + "unmarked.identity.json" not in z.namelist()
        lesson = (ROOT / "docs/zh-cn/labs/capability-project.md").read_text("utf8")
        code = lesson.split("{#missing-marker}", 1)[1].split("~~~python\n", 1)[1].split("~~~", 1)[0]
        stdout = StringIO()
        with chdir(root), redirect_stdout(stdout):
            exec(code, {"__name__": "__main__"})
        assert stdout.getvalue().splitlines() == ["内容相同 True", "step-003.pt 324093 ef8672ab021b True",
                                                 "unmarked.pt 324093 ef8672ab021b False"]
        with patch.object(torch, "load", side_effect=StopIteration) as sentinel:
            try:
                read_checkpoint(unmarked, sha(data))
            except FileNotFoundError as error:
                assert Path(error.filename).name == "unmarked.identity.json"
            else:
                raise AssertionError("missing marker not rejected")
            sentinel.assert_not_called()
            unmarked.with_suffix(".identity.json").write_bytes(marker.read_bytes())
            try:
                read_checkpoint(unmarked, sha(data))
            except ValueError as error:
                assert str(error) == "checkpoint marker/external identity"
            else:
                raise AssertionError("renamed copy of original receipt was accepted")
            sentinel.assert_not_called()
            try:
                read_checkpoint(target, sha(data))
            except StopIteration:
                sentinel.assert_called_once()
            else:
                raise AssertionError("marked control never reached the loader")
    assert not root.exists()
    print(json.dumps(dict(zipSHA256=expected, torch=torch.__version__, transformers=transformers.__version__,
                          parameters=sum(p.numel() for p in model.parameters()), randomModelSHA256=sha(original),
                          bytes=len(data), bothSHA256=sha(data), missingMarker="rejected before torch.load",
                          renamedMarker="rejected before torch.load", marked="intercepted at torch.load",
                          example=stdout.getvalue().splitlines(), released=True), indent=2))


if __name__ == "__main__":
    main()
