"""Run the three original reader downloads and their single-variable changes in clean directories."""
import json
from pathlib import Path
from subprocess import run
import sys
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import ZipFile
from part17_reader_zip import HERE, ROOT, digest, read, write

specs = [
    ("126-glm-blank-infilling", "inspect_layout.py", "generation_order", [0, 1], "case-forward.json"),
    ("127-glm130b-gradient-shrink", "inspect_gradient.py", "alpha", 0, "case-alpha-zero.json"),
    ("128-chatglm-context-budget", "inspect_cache.py", "comparison_tokens", 1024, "case-short.json")
]


def replay(work, name, script, key, value, filename):
    sub = Path("labs", name)
    site = ROOT/"docs/public"/sub
    slug = name.split("-", 1)[1]
    entry, = [r for r in read(HERE/"lab-deliverables.json")["materials"][slug]["packages"] if r.startswith(sub.as_posix()+"/")]
    package = ROOT/"docs/public"/entry
    assert digest(package)==read(HERE/"lab-deliverables.json")["materials"][slug]["packages"][entry]["sha256"]
    with urlopen("http://127.0.0.1:4270/llm-from-zero/"+(sub/package.name).as_posix(), timeout=30) as response:
        path = work/package.name
        path.write_bytes(response.read())
    assert digest(path) == digest(package)
    with ZipFile(path) as bundle:
        assert bundle.testzip() is None
        assert all(work in (work/p).resolve().parents for p in bundle.namelist())
        bundle.extractall(work)
    for f in [script, "case-v1.json", "RESEARCH-DESIGN-V1.md"]:
        assert digest(work/sub/f) == digest(ROOT/sub/f)
    assert digest(site/(script+".txt")) == digest(work/sub/script)
    assert digest(site/"case-v1.json") == digest(work/sub/"case-v1.json")
    assert digest(site/"research-design-v1.txt") == digest(work/sub/"RESEARCH-DESIGN-V1.md")
    original = read(work/sub/"case-v1.json")
    assert original[key] != value
    write(work/filename, dict(original, **{key:value}))
    reports = []
    for i, file in enumerate((work/sub/"case-v1.json", work/filename)):
        out = work/"labs/runs"/("original" if not i else "changed")
        cli = [sys.executable, "-B", "-X", "utf8", str(sub/script)]
        if i:
            cli.extend(["--case", filename])
        cli.extend(["--out",str(out)])
        run(cli,cwd=work,check=True,capture_output=True)
        row = read(out/"report.json")
        for f,ref in zip((file,work/sub/script),row["sources"],strict=True):
            assert ref["name"] == f.name and ref["sha256"] == digest(f) == digest(out/f.name)
        old = digest(out/"report.json")
        retry = run(cli,cwd=work,capture_output=True)
        assert retry.returncode and b"output directory already exists" in retry.stderr and digest(out/"report.json")==old
        if not i:
            assert old == digest(work/sub/"results/cpu-v2/report.json") == digest(site/"cpu-report-v2.json")
        reports.append(row)
    a,b = reports
    if key == "generation_order":
        assert a["all_orders"] == b["all_orders"]
        assert a["layout"]["source"] == b["layout"]["source"]
        for row in reports:
            assert row["layout"]["visible_edges"] == 65 and row["layout"]["target_positions"] == 5
            assert row["information_flow"]["uniform_average_wrong_two_layers"]["exact"] == "1/12"
        selection = [r["layout"]["inputs"][5:] for r in reports]
    elif key == "alpha":
        selection = [[r["gradients"][1]["embedding_gradient"], r["shared_output_path"][1]["shared_parameter_gradient"]] for r in reports]
        assert selection == [[1.5,6.6],[0.,6.]]
        assert a["operations"] == b["operations"]
    else:
        selection = []
        for before, after in zip(a["release_ledgers"], b["release_ledgers"],strict=True):
            assert before["id"]==after["id"]
            k = "at_comparison_tokens_KV_bytes"
            assert before[k]==after[k]*2
            full = "full_declared_window_KV_bytes"
            assert before[full]==after[full]
            selection.append([before["id"], before[k], after[k], before[full]])
        assert len(selection)==7
    return dict(archive=digest(package),default=digest(work/"labs/runs/original/report.json"),
                change=key, new_value=value, changed_report=reports[1], selected=selection,
                refused_overwrites=2)


def sources():
    files = {}
    for stem in ("glm-primary-intake-v1","glm130b-primary-v1","chatglm-primary-v1"):
        manifest = read(ROOT/f"research/manifests/{stem}.json")
        for row in manifest["sources"]:
            name = row.get("path","")
            if name.endswith(("blocklm_utils.py","main-log-en.md","/config.json","/tokenizer_config.json")):
                assert digest(ROOT/name)==row["sha256"]
                files[name] = row["sha256"]
    for item in read(ROOT/"labs/128-chatglm-context-budget/case-v1.json")["releases"]:
        base=".references/chatglm-primary-v1/hf/"+item["source"]["repository"].split("/")[-1]+"/"
        assert files[base+"config.json"] == item["source"]["config_sha256"]
        cfg=read(ROOT/base/"config.json")
        heads=cfg["num_attention_heads"]
        assert (heads,cfg["num_layers"],cfg.get("seq_length",cfg.get("max_sequence_length")),
                cfg.get("multi_query_group_num",heads),cfg.get("kv_channels",cfg["hidden_size"]//heads)) == (
                    item["query_heads"],item["layers"],item["sequence_length"],item["kv_heads"],item["head_dim"])
        if item["tokenizer_config_sha256"]:
            assert files[base+"tokenizer_config.json"] == item["tokenizer_config_sha256"]
            assert str(read(ROOT/base/"tokenizer_config.json")["model_max_length"]) == str(item["tokenizer_max_length_text"])
    return files


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    evidence = dict(checker=digest(Path(__file__)), sources=sources(), runs={})
    for spec in specs:
        with TemporaryDirectory() as temp:
            evidence["runs"][spec[0]] = replay(Path(temp).resolve(),*spec)
            print(spec[0], evidence["runs"][spec[0]]["selected"],flush=True)
    write(Path(__file__).with_suffix(".json"),evidence)
