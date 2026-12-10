"""Run both pinned Lab32 last checkpoints on the development anchors and check each logit separately."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

import torch

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def extract(lab_dir):
    plan_file = HERE / "plan.json"
    plan = read(plan_file)
    for name, expected in plan["inputs"].items():
        if digest(lab_dir/name) != expected:
            raise ValueError("Lab32 input changed: " + name)
    sys.path.insert(0,str(lab_dir))
    import training_upgrade as lab
    from verify_saved import independent_logits

    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    documents, vocab = lab.read_data()
    results = {}
    comparisons = {}
    for limit in (8,32):
        folder = lab_dir / f"outputs/formal-20260920/context{limit}"
        checkpoint = lab.load(folder / "last.pt")
        report = read(folder / "report.json")
        config = lab.read_config(lab_dir / f"configs/context{limit}.json")
        assert config.history_limit == limit and report["step"] == checkpoint["step"] == 200
        assert report["vocabulary"] == vocab
        model = lab.PortableDecoder(len(vocab),config).eval()
        model.load_state_dict(checkpoint["model"])
        losses, errors = [], []
        anchors = lab.anchors(documents,vocab,config)["development"]
        with torch.inference_mode():
            for row in anchors:
                document, pos, target = row["document"],row["target_position"],row["target"]
                ids = torch.tensor([row["inputs"]],dtype=torch.long)
                positions = torch.tensor([row["positions"]],dtype=torch.long)
                logits = model(ids,positions)[0,-1].double()
                independent = independent_logits(ids,positions,checkpoint["model"],report["config"])[0,-1]
                torch.testing.assert_close(logits,independent,rtol=1e-5,atol=3e-5)
                loss = float(torch.logsumexp(logits,0)-logits[target])
                length = ids.shape[1]
                assert length == min(limit,pos)
                item = results.setdefault((document,pos),dict(document=document,position=pos,target=target))
                assert item["target"] == target and str(limit) not in item
                item[str(limit)] = dict(length=length, prediction=int(logits.argmax()), nll=loss)
                losses.append(loss)
                errors.append(float((logits-independent).abs().max()))
        reference = report["evaluations"][-1]["development"]
        mean = math.fsum(losses)/len(anchors)
        assert reference["targets"] == len(anchors) == 392 and math.isclose(mean,reference["mean_nll"],abs_tol=3e-5,rel_tol=0)
        comparisons[str(limit)] = dict(archived_mean=reference["mean_nll"],individual_mean=mean,
                                       max_logit_error_vs_float64=max(errors),targets=len(anchors))
    rows = [results[key] for key in sorted(results)]
    assert len(rows) == 392 and sum(r["target"]==lab.UNK for r in rows)==54
    return dict(plan_sha256=digest(plan_file), python=sys.version.split()[0], torch=str(torch.__version__),
                device="cpu", steps=200, optimizer_updates_here=0, unknown_id=lab.UNK, vocabulary_size=len(vocab),
                comparisons=comparisons, rows=rows)


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lab32",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True,help="new JSON file")
    args=parser.parse_args()
    if args.out.exists():
        parser.error("--out must be a new file")
    result=extract(args.lab32.resolve(strict=True))
    with args.out.open("x",encoding="utf8",newline="\n") as out:
        json.dump(result,out,ensure_ascii=False,indent=2,allow_nan=False)
        out.write("\n")
    print(result["comparisons"])
