"""Replay only local protocol fixtures from the two reader ZIPs. Run once per Python."""
import hashlib
import json
from io import BytesIO
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = "9c30f7456b4be720f6488e1029834ab50fa8cf15"
LAB = "labs/80-model-service"
BUNDLE = json.loads((HERE / "part13-bundle.json").read_bytes())
PREFIX = "inference-experiments/"


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def unpack(raw, dest):
    with ZipFile(BytesIO(raw)) as z:
        names = z.namelist()
        assert len(names) == len(set(names)) and z.testzip() is None
        assert all(k.startswith(PREFIX) and ".." not in Path(k).parts for k in names)
        z.extractall(dest)
        return {k[len(PREFIX):]: sha(z.read(k)) for k in names}


def execute(folder, args, expected):
    result = subprocess.run([sys.executable, "-B", "-X", "utf8", *args], cwd=folder,
                            capture_output=True, encoding="utf8", timeout=45)
    assert result.returncode == expected, (args, result.stdout, result.stderr)
    return result.stdout, result.stderr


def tests(folder, lab, pattern, expected=0):
    _, transcript = execute(folder, ["-m", "unittest", "discover", "-s", lab, "-p", pattern, "-v"], expected)
    cases = re.findall(r"^(test_\w+) .*? \.\.\. (ok|FAIL|ERROR)$", transcript, re.M)
    assert len(cases) == int(re.search(r"Ran (\d+) tests", transcript)[1])
    assert "skipped" not in transcript
    return dict(cases)


def main():
    old = subprocess.check_output(["git", "show", BASE + ":" + BUNDLE["archive"]], cwd=ROOT)
    new = (ROOT / BUNDLE["archive"]).read_bytes()
    assert sha(old) == "22f3fcbd5bb6385c123c66981e5bd785f928b7947f98a3805c11dcdb50670d01"
    assert sha(new) == BUNDLE["sha256"]
    with TemporaryDirectory() as tmp:
        a, b = Path(tmp) / "旧版", Path(tmp) / "新版"
        before, after = unpack(old, a), unpack(new, b)
        assert after == BUNDLE["members"] and before.keys() <= after.keys()
        changes = sorted(k for k in after if before.get(k) != after[k])
        assert changes == ["START.txt"] + [LAB + "/" + name for name in (
            "README.md", "client.py", "probe.py", "test_client.py", "test_loopback.py")]
        a, b = a / PREFIX, b / PREFIX
        # Run just the transport cases with the old client, without importing the new probe.
        source = (b / LAB / "test_loopback.py").read_text("utf8")
        cut = source.split("class ProbeTests", 1)[0].replace("from probe import probe", "")
        (a / LAB / "test_regression.py").write_bytes(cut.encode())
        failed = tests(a, LAB, "test_regression.py", 1)
        assert sorted(k for k, v in failed.items() if v == "FAIL") == [
            "test_done_but_missing_zero_chunk", "test_done_but_one_byte_short", "test_more_events_after_done"]
        assert len(failed) == 5 and "ERROR" not in failed.values()
        client = tests(b, LAB, "test*.py")
        benchmark = tests(b, "labs/81-inference-benchmark", "test*.py")
        assert len(client) == 19 and len(benchmark) == 8
        assert set(client.values()) == set(benchmark.values()) == {"ok"}
        assert (b / LAB / "request.json").read_bytes() == (a / LAB / "request.json").read_bytes()
        sys.path.insert(0, str(b / LAB))
        from test_loopback import ProbeTests, fixture
        from test_client import STREAM
        session = ProbeTests()
        session.setUp()
        results = {}
        for phase in ("ready", "wrong", "metrics", "short", "complete"):
            replies, script, args = session.replies.copy(), "probe.py", []
            if phase == "wrong":
                replies["GET", "/v1/models"] = 200, "application/json", b'{"data":[{"id":"other"}]}', "length"
            if phase == "metrics":
                replies = {("GET", "/metrics"): (200, "text/plain", b"fixture_count 1\n", "length")}
                args = ["--metrics"]
            if phase in ("short", "complete"):
                script, args = "client.py", ["--request", LAB + "/request.json", "--stream"]
                framing = "short" if phase == "short" else "chunked"
                replies = {("POST", "/v1/chat/completions"): (200, "text/event-stream", STREAM, framing)}
            with fixture(replies) as (port, seen):
                output, _ = execute(b, [LAB + "/" + script, *args, "--port", str(port), "--out", phase],
                                    int(phase in ("wrong", "short")))
            assert seen == list(replies)
            if script == "client.py":
                record = json.loads((b / phase / "result.json").read_bytes())
                assert record["done"] and record["text"] == "这是人工样例。"
                assert record["status"] == ("client_error" if phase == "short" else "completed_stop")
            results[phase] = dict(seen=seen, stdout=output.splitlines())
    return dict(python=sys.version, baseline=BASE, old_sha256=sha(old), new_sha256=sha(new), changes=changes,
                old_stream_cases=failed, lab80=client, lab81=benchmark, cli=results,
                scope="本机 HTTP 人工数据与离线用例，未运行模型、vLLM、吞吐或质量评测。")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    result = main()
    path = HERE / ("part13-service-" + sys.version.split()[0] + ".json")
    path.write_bytes((json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode())
    print(path.name, result["cli"])
