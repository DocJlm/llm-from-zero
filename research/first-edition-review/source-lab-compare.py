"""Compare two new reader runs byte for byte, then compare named historical JSON results."""
import argparse
import json
from pathlib import Path

from part17_reader_zip import HERE, digest, read, write

REFERENCES = {
    22:("validation/default/report.json","reproduction"), 31:("validation/default/report.json","runtime"),
    33:("validation/final/report.json","runtime"), 35:("validation/default/report.json","runtime"),
    36:("results/reference-cpu/results.json","runtime"), 38:("results/reference.json","environment"),
    40:("results/observed.json",""), 42:("results/reference-v3.json",""), 45:("results/reference-v2.json","environment"),
    46:("results/reference-v2.json","environment"), 47:("runs/2026-09-20-cpu-v1/report.json",None),
    48:("runs/2026-09-20-cpu-v1/report.json","environment"),
}


def compare(first, second, left_root, right_root):
    for key in ("source_commit","catalog_sha256","download_inventory","versions","stdlib_environment","source_entries",
                "examples","unit_tests","embedded_checks"):
        assert first[key]==second[key],key
    rows = []
    for a,b in zip(first["runs"],second["runs"],strict=True):
        assert a["lab"]==b["lab"] and a["git_tree"]==b["git_tree"]
        assert a["tests"]==b["tests"] and a["embedded_checks"]==b["embedded_checks"]
        assert a["outputs"]==b["outputs"]
        source = Path(a["example"]["args"][0]).parent
        left = left_root/source.name
        right = right_root/source.name
        for name,h in a["outputs"].items():
            assert h==digest(left/name)==digest(right/name)
            assert (left/name).read_bytes()==(right/name).read_bytes()
        hist = None
        if a["lab"] in REFERENCES:
            path, group = REFERENCES[a["lab"]]
            ref = left/source/path
            main, = [n for n in a["outputs"] if Path(n).name in ("report.json","generated.json","results.json")]
            new = left/main
            old_data,new_data = read(ref),read(new)
            field = None
            if group is not None:
                old_group = old_data[group] if group else old_data
                new_group = new_data[group] if group else new_data
                value = old_group.pop("python")
                current = new_group.pop("python")
                assert current==first["versions"]["python"] and value!=current
                field = dict(path=(group+"." if group else "")+"python",reference=value,observed=current)
            assert json.dumps(old_data,sort_keys=True,allow_nan=False)==json.dumps(new_data,sort_keys=True,allow_nan=False),source
            hist = dict(path=(source/path).as_posix(),sha256=digest(ref),changed_runtime_field=field,
                        exact_file=ref.read_bytes()==new.read_bytes())
        rows.append(dict(lab=a["lab"],page=a["slug"],outputs=a["outputs"],historical=hist))
    known=[r["historical"] for r in rows if r["historical"]]
    return dict(commit=first["source_commit"],examples=len(rows),identical_output_files=sum(len(r["outputs"]) for r in rows),
                historical_reports=len(known),historical_exact_files=sum(r["exact_file"] for r in known),
                changed_python_fields=sum(r["changed_runtime_field"] is not None for r in known),runs=rows)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("first_receipt","second_receipt","first_dir","second_dir"):
        parser.add_argument(name,type=Path)
    parser.add_argument("--report",type=Path,default=HERE/"source-lab-compare-20261211.json")
    args=parser.parse_args()
    result=compare(read(args.first_receipt),read(args.second_receipt),args.first_dir,args.second_dir)
    result.update(first_receipt=digest(args.first_receipt),second_receipt=digest(args.second_receipt))
    write(args.report,result)
    print({k:v for k,v in result.items() if k!="runs"})
