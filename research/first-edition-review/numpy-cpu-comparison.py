"""Bind the seven failure reproductions to their original ZIPs, interpreter and pip reports."""
from pathlib import Path
import re
import sys
from zipfile import ZipFile

from part17_reader_zip import HERE, digest, read, write
cases = __import__("numpy-cpu-cases")


def verify(work):
    base = work / "probe-torch"
    plus = work / "probe-plus"
    old,new = [read(d/"runs.json") for d in (base,plus)]
    packages = old["env"]["packages"]
    assert old["env"]["python"] == new["env"]["python"] == "3.13.7"
    assert "numpy" not in packages and packages["torch"] == "2.9.1+cpu"
    assert new["env"]["packages"] == {**packages,"numpy":"2.3.5"}
    installed = {}
    for label in ("torch291","plusNumpy"):
        for p in read(work/(label+".json"))["install"]:
            m = p["metadata"]
            assert m["version"] == new["env"]["packages"][m["name"]]
            installed[m["name"]] = p["download_info"]["archive_info"]["hashes"]["sha256"]
    assert installed["numpy"] == read(HERE/"reader-125-135.json")["wheel"]["digests"]["sha256"]
    assert set(installed) == new["env"]["packages"].keys()-{"pip"}
    count = 0
    result = {}
    for i in cases.CASES:
        n = str(i)
        a,b = old["results"][n],new["results"][n]
        assert a["path"] == b["path"] and digest(base/(n+".zip")) == digest(plus/(n+".zip")) == a["sha256"]
        assert a["sha256"] == b["sha256"] == cases.POOL[a["path"]]["sha256"]
        common = []
        for first,last in zip(a["calls"],b["calls"],strict=True):
            assert first["cmd"] == last["cmd"] and not last["code"]
            common.append(first["cmd"])
        fail = a["calls"][-1]
        assert fail["failure"] == "RuntimeError: Numpy is not available" and fail["code"]!=0
        assert all(not item["code"] for item in a["calls"][:-1])
        trace = (base/(n+".log")).read_text("utf8")
        hits = re.findall(r'File "([^"]+\.py)", line (\d+), in (.*)',trace)
        filename,line,fn = hits[-1]
        member = Path(filename).resolve(strict=True).relative_to((base/n).resolve()).as_posix()
        with ZipFile(base/(n+".zip")) as z:
            content=z.read(member).decode("utf8")
            assert ".numpy()" in content.splitlines()[int(line)-1]
            count+=1
        record = dict(archive=a["path"],sha256=a["sha256"],commands=common,
                      source=member,line=int(line),function=fn,exit_codes=[fail["code"],b["calls"][-1]["code"]],
                      error=fail["failure"],stdout=b["calls"][-1]["stdout_sha256"])
        if i in (139,140,141):
            output, = (plus/n).glob("**/my-model-check/results.json")
            previous, = (plus/n).glob("**/model-check-v*/results.json")
            assert digest(previous) == digest(output)
            record["model_check"] = dict(reference=previous.relative_to(plus/n).as_posix(),sha256=digest(output))
        elif i==198:
            output, = (plus/n).glob("**/my-center-11/run.json")
            reference, = (plus/n).glob("**/center-11/run.json")
            left,right = read(output),read(reference)
            del left["train_seconds"],right["train_seconds"]
            assert left == right
            record["refit"] = dict(reference=reference.relative_to(plus/n).as_posix(),
                                   different_field="train_seconds",initial=left["initial_tensor_sha256"],
                                   seed=left["seed"],files=left["files"])
        result[n]=record
    assert count==7
    write(HERE/"numpy-cpu-comparison.json",dict(driver=digest(Path(__file__)),
          runner=digest(Path(cases.__file__)),archives=digest(cases.INDEX),platform="Windows x64",
          python=old["env"]["python"],without=packages,added=dict(numpy="2.3.5"),wheel_sha256=installed,
          cases=result))
    print(count, [r["source"] for r in result.values()])


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    verify(Path(sys.argv[1]).resolve(strict=True))
