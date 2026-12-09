"""Use archived CPU bytes in new HTTP envelopes. No inference or timing comparison."""
import contextlib
from hashlib import sha256
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CPU = ROOT / "docs/public/labs/inference-cpu-record/inference-cpu-record.zip"
MANIFEST = json.loads((HERE / "part13-bundle.json").read_bytes())
LAB = ROOT / "labs/80-model-service"


def replay(out, name, source):
    from client import run
    from test_loopback import fixture
    key = "POST", "/v1/chat/completions"
    parent = name.removesuffix("response.body")
    read = lambda leaf: json.loads(source.read(parent + leaf))
    request, previous = read("request.json"), read("result.json")
    headers = {k.lower(): v for k, v in read("response-headers.json")}
    raw = source.read(name)
    assert sha256(raw).hexdigest() == previous["saved_body_sha256"]
    assert previous["http_status"] == 200
    stream = request["stream"]
    if stream:
        assert headers["transfer-encoding"] == "chunked"
    else:
        assert int(headers["content-length"]) == len(raw)
    stopped = previous["status"] == "client_stopped"
    stop = 2 if stopped else 0
    modes = ["chunked" if stream else "length"]
    if not stopped:
        modes.append("missing-zero" if stream else "short")
    results = []
    for i, mode in enumerate(modes):
        dest = out / mode
        response = (200, headers["content-type"], raw, mode)
        with fixture({key: response}) as (port, seen), contextlib.redirect_stdout(io.StringIO()):
            code = run(request, dest, port=port, timeout=4, stop_after_content_events=stop)
        assert seen == [key]
        actual = json.loads((dest / "result.json").read_bytes())
        assert code == int(stopped or i == 1)
        assert not actual["server_cleanup_observed"]
        assert actual["status"] == ("client_error" if i else previous["status"]), name
        saved = (dest / "response.body").read_bytes()
        assert saved == raw
        if i:
            assert actual["error_type"] == ("IncompleteRead" if stream else "ProtocolError")
            if stream:
                assert actual["done"] and actual["text"] == previous["text"]
            else:
                assert actual["text"] == ""
        else:
            for field in ("text", "finish_reason", "usage", "done", "model", "response_id", "content_events"):
                assert actual.get(field) == previous.get(field), (name, field)
            assert (dest / "answer.txt").read_bytes().decode().replace("\r\n", "\n") == previous["text"].replace("\r\n", "\n")
        results.append(dict(envelope=mode, status=actual["status"], code=code, error=actual.get("error_type")))
    return dict(file=name, bytes=len(raw), sha256=sha256(raw).hexdigest(), tests=results)


def main():
    provenance = json.loads((HERE / "part13-model-run.json").read_bytes())
    assert sha256(CPU.read_bytes()).hexdigest() == provenance["artifact_sha256"]
    for leaf in ("client.py", "test_loopback.py", "test_client.py", "probe.py"):
        assert sha256((LAB / leaf).read_bytes()).hexdigest() == MANIFEST["members"]["labs/80-model-service/" + leaf]
    sys.path.insert(0, str(LAB))
    with ZipFile(CPU) as z, TemporaryDirectory() as tmp:
        rows = [replay(Path(tmp) / str(i), name, z)
                for i, name in enumerate(z.namelist()) if name.endswith("/response.body")]
    assert len(rows) == 27
    assert sum(len(row["tests"]) == 2 for row in rows) == 26
    result = dict(python=sys.version, cpu=provenance["artifact_sha256"], reader=MANIFEST["sha256"],
                  scope="旧版 CPU 档案中已去掉 HTTP 分块编码的正文，以本机人工 HTTP 外层重放。只比较解析和终态。原分块边界、计时、连接和引擎状态不还原。主动取消仅重放已存前缀。",
                  records=rows)
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode())
    print(len(rows), sum(len(row["tests"]) for row in rows))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    main()
