"""Exercise new preparation only; keep existing model/inference outputs untouched."""
from datetime import datetime, timezone
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile

ROOT = Path(__file__).resolve().parents[1]
path = ROOT/"labs/89-retrieval-vectors/prepare_model.py"
spec = importlib.util.spec_from_file_location("_lab89_prepare_check",path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
model = json.loads((ROOT/"labs/89-retrieval-vectors/config.json").read_text(encoding="utf-8"))["model"]
sources = {Path(row["path"]).name:ROOT/row["path"] for row in model["file_bindings"]}
network_attempts = []


def forbidden(request, **kwargs):
    raise AssertionError("Existing/check-only/corrupt paths must not download")


def replay_verified_source(request, **kwargs):
    name = request.full_url.rsplit("/",1)[-1]
    assert request.full_url == f"https://huggingface.co/{model['id']}/resolve/{model['revision']}/{name}"
    network_attempts.append(name)
    return sources[name].open("rb")  # Deliberate I/O boundary substitute, not a real remote request.


def expect_error(operation, prefix):
    try:
        operation()
    except module.PreparationError as error:
        assert str(error).startswith(prefix), str(error)
        return str(error)
    raise AssertionError("Expected preparation rejection")


existing = module.prepare(model,check_only=True,opener=forbidden)
assert len(existing["files"]) == 6 and all(row["action"]=="verified_existing" for row in existing["files"])
records = []
with tempfile.TemporaryDirectory(prefix="lab89-setup-") as name:
    root = Path(name).resolve()
    assert root.parent == Path(tempfile.gettempdir()).resolve() and root.name.startswith("lab89-setup-")
    missing = expect_error(lambda:module.prepare(model,root,True,forbidden),"missing_files")
    assert list(root.iterdir()) == []
    records.append({"case":"empty_check_only","actual":missing,"created_files":False})
    cold = module.prepare(model,root,False,replay_verified_source)
    assert len(cold["files"]) == 6 and len(network_attempts)==6
    again = module.prepare(model,root,False,forbidden)
    assert all(row["action"]=="verified_existing" for row in again["files"])
    records.append({"case":"cold_cache_all_six","scope":"Network reads substituted with independently SHA-verified local snapshots",
                    "files":cold["files"],"second_run_downloads":0})

    # Preserve a deliberately corrupt pre-existing file; all downloads must remain suppressed.
    first = root/model["file_bindings"][0]["path"]
    first.write_bytes(b"deliberately invalid existing teaching fixture")
    before = first.read_bytes()
    error = expect_error(lambda:module.prepare(model,root,False,forbidden),"existing_file_mismatch")
    assert first.read_bytes()==before
    records.append({"case":"corrupt_existing_preserved","actual":error})

    small = next(row for row in model["file_bindings"] if Path(row["path"]).name=="tokenizer_config.json")
    bad_folder = root/"bad-transfer"
    bad_folder.mkdir()
    for label,payload,expected in [
        ("wrong_hash",b"x"*small["bytes"],"download_hash_mismatch"),
        ("oversize",b"x"*(small["bytes"]+1),"download_oversize")]:
        target = bad_folder/(label+".json")
        error = expect_error(lambda:module.download_one("https://example.invalid/test",target,small,
                                                        lambda *a,**k:io.BytesIO(payload)),expected)
        assert list(bad_folder.iterdir())==[]
        records.append({"case":label,"actual":error,"own_temporary_files_cleaned":True})
    escaped = {**model,"directory":"../outside-model-cache"}
    records.append({"case":"outside_directory","actual":expect_error(
        lambda:module.prepare(escaped,root,False,forbidden),"directory_outside_workspace")})

    # Small real official transfer also exercises the default urllib opener. No weight redownload.
    remote_target = root/"one-real-transfer"/"tokenizer_config.json"
    remote_url = f"https://huggingface.co/{model['id']}/resolve/{model['revision']}/tokenizer_config.json"
    remote = module.download_one(remote_url,remote_target,small)
    records.append({"case":"real_official_small_file","result":remote})
for row in model["file_bindings"]:
    module.inspect(ROOT/row["path"],row)
old_run = json.loads((ROOT/"research/application-dense-run-v1.json").read_text(encoding="utf-8"))
for row in old_run["sources"]:
    if Path(row["path"]).suffix==".py":
        assert hashlib.sha256((ROOT/row["path"]).read_bytes()).hexdigest()==row["sha256"]
result = {"status":"preparation_checks_passed","recorded_utc":datetime.now(timezone.utc).isoformat(),
          "existing_real_cache":existing,"cases":records,
          "helper_sha256":hashlib.sha256(path.read_bytes()).hexdigest(),
          "README_sha256":hashlib.sha256((path.parent/"README.md").read_bytes()).hexdigest(),
          "total_model_bytes":sum(r["bytes"] for r in model["file_bindings"]),
          "core_and_test_sources_unchanged":True,"model_forward":False,
          "scope_limit":"Not a new full pip environment installation; cold six-file transfer uses local snapshot replay, plus one actual official small-file transfer."}
out = ROOT/"research/application-dense-model-preparation-validation.json"
assert not out.exists()
out.write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode("utf-8"))
print(json.dumps({"status":result["status"],"cases":len(records),"model_files_verified":6,
                  "total_model_bytes":result["total_model_bytes"],"real_download_bytes":remote["bytes"],
                  "model_forward":False},ensure_ascii=False))
