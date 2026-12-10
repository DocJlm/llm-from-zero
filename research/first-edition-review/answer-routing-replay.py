"""Replay both reader archives in a new directory and independently score each assignment."""
import argparse
from collections import Counter
from itertools import groupby
import json
import math
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from part17_reader_zip import HERE, digest, read, write


def unpack(file, folder, expected):
    assert digest(file) == expected
    with ZipFile(file) as archive:
        names = archive.namelist()
        assert archive.testzip() is None and len(names) == len(set(names))
        for name in names:
            assert (folder / name).resolve().is_relative_to(folder)
        archive.extractall(folder)
    return len(names)


def independent(rows, unknown):
    ordered = sorted(rows, key=lambda r: (r["32"]["length"], r["document"], r["position"]))
    selected = {policy: [] for policy in ("all8","first","second","all32")}
    agreement = Counter()
    for _, group in groupby(ordered, key=lambda r: r["32"]["length"]):
        bucket = list(group)
        for index, row in enumerate(bucket):
            assigned = ("first","second")[index % 2] if index < len(bucket) // 2 * 2 else None
            for policy, entries in selected.items():
                long = policy in ("all32",assigned)
                entries.append((long,row["32" if long else "8"],row["target"]))
            agreement[(row["8"]["prediction"] == row["target"], row["32"]["prediction"] == row["target"])] += 1
    result = {}
    for policy, entries in selected.items():
        lengths = [branch["length"] for _, branch, _ in entries]
        result[policy] = dict(targets=len(entries),unknown=sum(t == unknown for _,_,t in entries),
            long_calls=sum(long for long,_,_ in entries),hits=sum(branch["prediction"] == t for _,branch,t in entries),
            mean_nll=math.fsum(branch["nll"] for _,branch,_ in entries)/len(entries),
            input_positions=sum(lengths),dense_score_cells=sum(n*n for n in lengths))
    return result, [agreement[key] for key in ((True,True),(True,False),(False,True),(False,False))]


def verify(route_zip, training_zip, cpu):
    cpu = Path(cpu).resolve(strict=True)
    bundle = read(HERE/"answer-routing-bundle.json")
    with TemporaryDirectory() as temp:
        folder = Path(temp).resolve()
        route_members = unpack(route_zip,folder,bundle["sha256"])
        lab = folder/"answer-routing/labs/191-answer-routing"
        plan = read(lab/"plan.json")
        train_members = unpack(training_zip,folder,plan["source_bundle_sha256"])
        old = folder/"first-training/labs/32-training-upgrade"
        reference = lab/"rows.json"
        fresh = folder/"fresh.json"
        def run(args, ok=True):
            process = subprocess.run(args,cwd=lab,capture_output=True,timeout=1200)
            if ok:
                process.check_returncode()
                return process.stdout
            assert process.returncode != 0
            return process.stderr
        scoring = [sys.executable,"-B","-I","-S","-X","utf8","route.py"]
        result = json.loads(run(scoring))
        saved = read(reference)
        independent_result, agreement = independent(saved["rows"],saved["unknown_id"])
        assert independent_result == result
        assert agreement == [34,15,14,329]
        assert result["first"]["input_positions"] == result["second"]["input_positions"] == 5744
        assert result["first"]["dense_score_cells"] == result["second"]["dense_score_cells"] == 126704
        anchor = json.loads(run(scoring+["--show","test-01","6"]))
        assert [anchor["anchor"][branch]["prediction"] for branch in ("8","32")] == [65,92]
        assert anchor["anchor"]["target"] == 65
        assert b"unknown document" in run(scoring+["--show","missing","0"],ok=False)
        # Three same-length anchors force an odd tail; reverse the input order as well.
        fixture = dict(saved, rows=[dict(saved["rows"][0],document=name) for name in ("z","y","x")])
        odd = folder/"odd.json"
        write(odd,fixture)
        odd_result = json.loads(run(scoring+["--rows",str(odd)]))
        assert odd_result == independent(fixture["rows"],saved["unknown_id"])[0]
        odd_anchor = json.loads(run(scoring+["--rows",str(odd),"--show","z","1"]))
        assert odd_anchor["chosen"] == {"all8":8,"first":8,"second":8,"all32":32}
        rebuild = [str(cpu),"-B","-I","-X","utf8","rebuild.py","--lab32",str(old),"--out",str(fresh)]
        run(rebuild)
        assert fresh.read_bytes() == reference.read_bytes()
        assert json.loads(run(scoring+["--rows",str(fresh)])) == result
        assert b"must be a new file" in run(rebuild,ok=False)
        assert digest(fresh) == digest(reference)
        return dict(archives={route_zip.name:dict(sha256=digest(route_zip),members=route_members),
                              training_zip.name:dict(sha256=digest(training_zip),members=train_members)},
                    rows=dict(bytes=fresh.stat().st_size,sha256=digest(fresh),identical=True),
                    result=result,agreement=agreement,anchor=anchor,odd_tail=odd_anchor["chosen"],
                    comparisons=saved["comparisons"],python=saved["python"],torch=saved["torch"],
                    logits_compared=2*len(saved["rows"])*saved["vocabulary_size"],
                    checker=digest(Path(__file__)))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("route_zip",type=Path)
    parser.add_argument("training_zip",type=Path)
    parser.add_argument("cpu",type=Path)
    args = parser.parse_args()
    report = verify(args.route_zip,args.training_zip,args.cpu)
    write(HERE/"answer-routing-replay.json",report)
    print(report["logits_compared"],report["rows"],report["agreement"])
