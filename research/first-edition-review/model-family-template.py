"""Run the optional Qwen template probe from the delivered bundle with two external local files."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from importlib import import_module
from model_family_archive import HERE, NAME, ROOT, read
from part17_reader_zip import digest, write

replay = import_module("model-family-replay")


def verify(base, interpreter, tokenizer_dir):
    archive = replay.fetch(base.rstrip("/") + f"/labs/{NAME}/{NAME}.zip")
    content = replay.check_package(archive)
    script = "labs/24-qwen3/template_probe.py"
    assert not any(Path(name).name in {"tokenizer.json", "tokenizer_config.json"} for name in content)
    reference_file = ROOT / "research/reading/qwen3-lab-template-report.json"
    expected = read(reference_file)
    env = {**os.environ, "CUDA_VISIBLE_DEVICES": "", "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1",
           "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1", "PYTHONNOUSERSITE": "1"}
    with TemporaryDirectory(prefix="family-qwen-template-") as temporary:
        root = Path(temporary)
        reader = root / script
        reader.parent.mkdir(parents=True)
        reader.write_bytes(content[script])
        inputs = root / "tokenizer"
        inputs.mkdir()
        for name, sha in expected["source_sha256"].items():
            path = tokenizer_dir / name
            assert path.is_file() and digest(path) == sha
            shutil.copyfile(path, inputs / name)
        output = root / "prompt-forms.json"
        command = [interpreter, "-X", "utf8", script, "--tokenizer-dir", "tokenizer", "--output", output.name]
        good = subprocess.run(command, cwd=root, env=env, capture_output=True, timeout=120)
        assert good.returncode == 0, good.stderr.decode("utf8", "replace")
        actual = read(output)
        assert actual == expected
        (inputs / "tokenizer_config.json").write_bytes(b"{}")
        command[-1] = "wrong-input.json"
        bad = subprocess.run(command, cwd=root, env=env, capture_output=True, timeout=120)
        assert bad.returncode and b"missing or different fixed tokenizer file: tokenizer_config.json" in bad.stderr
        assert not (root / command[-1]).exists()
        return dict(source=base, archive_sha256=replay.fingerprint(archive), script_sha256=digest(reader),
                    report_sha256=digest(output), historical_report_sha256=digest(reference_file),
                    versions=actual["versions"], source_sha256=actual["source_sha256"],
                    rendered_cases=list(actual["cases"]), vocab=actual["vocab"], valid_exit=good.returncode,
                    modified_config_exit=bad.returncode, downloaded_weights=False)


if __name__ == "__main__":
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("site")
    args.add_argument("python", type=Path)
    args.add_argument("tokenizer", type=Path)
    args.add_argument("receipt", type=Path)
    opt = args.parse_args()
    report = verify(opt.site, opt.python.resolve(strict=True), opt.tokenizer.resolve(strict=True))
    write(opt.receipt, report)
    print(json.dumps(report, ensure_ascii=False))
