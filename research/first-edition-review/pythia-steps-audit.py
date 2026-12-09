"""Cross-check the two local CPU replays, pinned HF snapshots and the raw ARC-Easy row."""
from hashlib import sha1, sha256
from pathlib import Path
from statistics import mean
import json
import math
import sys

HERE = Path(__file__).resolve().parent
WORK = Path(".references/pythia-steps-20261209")
LAB = Path("labs/03-checkpoint-observer")
SOURCE = Path("research/starter-downloads-v1")
CACHE = Path(".references/starter-pythia-replay/hub/models--EleutherAI--pythia-70m/snapshots")
sys.path.insert(0, str(Path("labs/02-model-budget").resolve()))
from storage import inspect_header, worked_examples


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def header(file):
    with file.open("rb") as f:
        return json.loads(f.read(int.from_bytes(f.read(8),"little")))


def main():
    assert not sys.flags.optimize
    checked = read(HERE/"pythia-steps-weights.json")["checked"]
    paths = {"main":WORK/"main.safetensors", "step143000":CACHE/checked["step143000"]["revision"]/"model.safetensors"}
    original = Path(".references/papers/pythia-v2")
    assert header(paths["main"]) == read(original/"hf-70m-safetensors-header.json")
    file_info = {}
    for key,path in paths.items():
        row = checked[key]
        assert digest(path) == row["sha256"]
        details = inspect_header(path)
        assert worked_examples()[row["revision"][:8]] == details
        entries = header(path)
        entries.pop("__metadata__", None)
        assert sum(math.prod(e["shape"]) for e in entries.values()) == details["elements"]
        scalar_names = [k for k,v in entries.items() if v["shape"] == []]
        assert len(scalar_names) == details["scalars"]
        assert all(k.endswith("attention.masked_bias") for k in scalar_names)
        file_info[key] = dict(**details, tensors=len(entries), scalars_by_name=scalar_names)
    assert file_info["main"]["elements"]-checked["main"]["api_summary"]["total"] == 6
    ref = read(LAB/"results/reference-cpu.json")
    assert ref == read(Path("docs/public/data/pythia-checkpoint-observer.json"))
    assert ref["script_sha256"] == digest(LAB/"observe.py")
    assert ref["data_sha256"] == digest(LAB/"examples.json")
    runs = []
    for path in [WORK/"replay.json", WORK/"bundle/checkpoint-replay.json"]:
        replay = read(path)
        assert dict(replay,created_utc=ref["created_utc"]) == ref
        runs.append(dict(time=replay["created_utc"],sha256=digest(path)))
    comparison = read(WORK/"bundle/checkpoint-comparison.json")
    assert comparison["archive_sha256"] == read(SOURCE/"replay.json")["sha256"]
    assert comparison["matching_continuations"] == 18 and comparison["max_nll_error"] == 0
    zh, totals = [], []
    for c in ref["checkpoints"]:
        items = [x for x in c["examples"] if x["language"]=="zh"]
        zh.append(items)
        assert [x["id"] for x in items] == ["zh-file","zh-model","zh-check"]
        assert [x["scored_tokens"] for x in items] == [16,23,27]
        total = sum(x["nll_sum"] for x in items)
        assert total/66 == c["by_language"]["zh"]["mean_nll"]
        totals.append(dict(step=c["step"],sum=total,per_token=total/66,per_sentence=mean(x["mean_nll"] for x in items)))
    changes = []
    for x,y in zip(zh[1],zh[2],strict=True):
        assert x["input_token_ids"] == y["input_token_ids"]
        delta = y["nll_sum"] - x["nll_sum"]
        changes.append(dict(id=x["id"],before=x["nll_sum"],after=y["nll_sum"],change=delta,contribution=delta/66))
    assert math.isclose(sum(d["contribution"] for d in changes),totals[2]["per_token"]-totals[1]["per_token"])
    manifest = read(Path("research/manifests/EleutherAI--pythia.json"))
    name = "evals/pythia-v1/pythia-1.4b-deduped/five-shot/1.4b-deduped-5shot_step143000.json"
    entry, = [e for e in manifest["files"] if e["path"] == name]
    raw = (Path(".references/EleutherAI/pythia") / name).read_bytes()
    assert sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest() == entry["blob_sha"]
    assert sha256(raw).hexdigest()==entry["sha256"]
    arc = json.loads(raw)["results"]["arc_easy"]
    assert all(format(arc[k],".3f") == "0.010" for k in ("acc_stderr","acc_norm_stderr"))
    result = dict(reference_sha256=digest(LAB/"results/reference-cpu.json"),replays=runs,
                  identical_except_timestamp=True, runtime=ref["runtime"], archive_sha256=comparison["archive_sha256"],
                  compared=18, files=file_info, totals=totals, changes=changes,
                  arc_easy=dict(commit=manifest["commit"],path=name,sha256=entry["sha256"],fields=arc))
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(result,indent=2)+"\n").encode())
    print("checked both files, both CPU runs and the four ARC-Easy fields")


if __name__ == "__main__":
    main()
