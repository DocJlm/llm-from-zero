"""Independently replay the saved NumPy arithmetic, then execute each teaching block."""

import hashlib
import json
import math
from pathlib import Path
import re
import subprocess
import sys
import tempfile

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT / "labs/21-language-objectives"
SAVED = ROOT / "research/reading/language-objectives-run-20260919/report.json"
DRAFT = ROOT / "research/reading/language-objectives-drafts"


def close(actual, expected):
    np.testing.assert_allclose(actual, expected, rtol=2e-13, atol=2e-14)


def softmax(z):
    shifted = z-z.max(axis=-1, keepdims=True)
    return np.exp(shifted)/np.exp(shifted).sum(axis=-1, keepdims=True)


def scores_loss_grad(e, w, x, y):
    hidden = e[x]
    z = hidden @ w.T
    prob = softmax(z)
    valid = y != -100
    count = int(valid.sum())
    each = np.zeros_like(y, dtype=np.float64)
    # Stable log-sum-exp, independent of Torch and the lab loss function.
    shift = z-z.max(axis=-1, keepdims=True)
    logprob = shift-np.log(np.exp(shift).sum(axis=-1, keepdims=True))
    each[valid] = -logprob[valid, y[valid]]
    dz = prob.copy()
    rows, times = np.nonzero(valid)
    dz[rows, times, y[valid]] -= 1
    dz[~valid] = 0
    dz /= count
    de = np.zeros_like(e)
    dh = dz @ w
    for b, t in np.ndindex(x.shape):
        if x[b, t] != 259:  # only the input lookup path suppresses PAD.
            de[x[b, t]] += dh[b, t]
    dw = dz.reshape(-1, z.shape[-1]).T @ hidden.reshape(-1, hidden.shape[-1])
    return z, each, each.sum()/count, dz, de, dw


def verify_report(r):
    files = {
        "script_sha256": LAB/"language_objectives.py",
        "lab20_code_sha256": LAB.parent/"20-text-tokenization/text_tokenization.py",
        "tokenizer_sha256": LAB/"tokenizer.json",
        "corpus_sha256": LAB/"corpus.json",
    }
    for key, path in files.items():
        assert r["metadata"][key] == hashlib.sha256(path.read_bytes()).hexdigest(), key
    assert r["records"] == json.loads((LAB/"corpus.json").read_text(encoding="utf-8"))
    assert r["tokenizer"] == json.loads((LAB/"tokenizer.json").read_text(encoding="utf-8"))
    # Reconstruct bytes and the two specified merge rounds, without importing Lab20/21.
    docs = []
    for row in r["records"]:
        ids = list(row["text"].encode("utf-8"))
        for left, right, merged in [(65,73,257), (257,32,258)]:
            result, i = [], 0
            while i < len(ids):
                if i+1 < len(ids) and ids[i:i+2] == [left, right]:
                    result.append(merged); i += 2
                else:
                    result.append(ids[i]); i += 1
            ids = result
        docs.append([260]+ids+[256])
    assert r["padded"]["documents"] == docs
    x = np.full((3, 8), 259, dtype=np.int64)
    y = np.full((3, 8), -100, dtype=np.int64)
    for i, doc in enumerate(docs):
        x[i, :len(doc)-1] = doc[:-1]
        y[i, :len(doc)-1] = doc[1:]
    assert np.array_equal(r["padded"]["x"], x)
    assert np.array_equal(r["padded"]["y"], y)
    assert r["padded"]["lengths"] == [2,3,8]
    assert np.array_equal(r["padded"]["input_valid"], x != 259)
    assert np.array_equal(r["padded"]["loss_valid"], y != -100)
    packed = r["packed_first_two"]
    stream = docs[0]+docs[1]
    py = stream[1:]; py[len(docs[0])-1] = -100
    assert packed["x"] == stream[:-1] and packed["y"] == py
    doc_ids = [0]*len(docs[0])+[1]*(len(docs[1])-1)
    assert packed["input_doc_ids"] == doc_ids
    expected = [[j <= i and doc_ids[j] == doc_ids[i] for j in range(6)] for i in range(6)]
    assert packed["allowed_context"] == expected
    assert packed["loss_valid"] == [t != -100 for t in py]

    probe = r["embedding"]
    table = np.array(probe["weight"])
    ids = np.array(probe["ids"])
    close(probe["lookup"], table[ids])
    close(probe["onehot_product"], table[ids])
    grad = np.zeros_like(table)
    for index in ids.flat:
        grad[index] += 1
    close(probe["lookup_gradient"], grad)
    close(probe["onehot_gradient"], grad)
    tie = r["padding_tying"]
    e = np.array(tie["weight_before"])
    h = e[1]
    z = h @ e.T
    p = softmax(z)
    dz = p.copy(); dz[2] -= 1
    de = np.outer(dz, h)
    de[1] += dz @ e  # shared input-row contribution joins all output-row contributions.
    close(tie["tied_logits"], [z])
    close(tie["tied_probability"], [p])
    close(tie["tied_gradient"], de)
    close(tie["tied_loss"], -math.log(p[2]))
    close(tie["lookup_only_gradient"], [[0,0],[1,1],[0,0],[0,0]])
    assert tie["manually_changed_padding_output"] == [[9,9]]

    masked = r["masked_loss"]
    assert masked["count"] == 2
    close(masked["loss"], math.log(2))
    close(masked["each"], [[math.log(2), math.log(2), 0]])
    close(masked["gradient"], [[[-.25,.125,.125],[.125,-.25,.125],[0,0,0]]])
    context = masked["ignored_context_example"]
    g = -1/(1+math.exp(6))
    close(context["logits_gradient"], [[[0,0],[g,-g]]])
    close(context["input_gradient"], [[2*g],[2*g]])
    close(context["loss"], math.log1p(math.exp(-6)))

    step = r["one_step"]
    assert step["count"] == 13 and step["parameter_count"] == 1566
    assert np.array_equal(step["x"], x) and np.array_equal(step["labels"], y)
    a = np.arange(261*3, dtype=np.float64).reshape(261,3)
    e = (a % 11-5)/10; e[259] = 0
    w = (a % 7-3)/10
    close(step["before"]["embedding.weight"], e)
    close(step["before"]["head.weight"], w)
    z, each, loss, dz, de, dw = scores_loss_grad(e,w,x,y)
    close(step["logits_before"], z); close(step["per_position_loss"], each)
    close(step["loss_before"], loss); close(step["logit_gradients"], dz)
    close(step["parameter_gradients"]["embedding.weight"], de)
    close(step["parameter_gradients"]["head.weight"], dw)
    assert step["lr"] == .1
    new_e, new_w = e-.1*de, w-.1*dw
    close(step["after"]["embedding.weight"], new_e)
    close(step["after"]["head.weight"], new_w)
    new_z, _, new_loss, _, _, _ = scores_loss_grad(new_e,new_w,x,y)
    close(step["logits_after"], new_z); close(step["loss_after"], new_loss)
    assert new_loss < loss and new_loss > math.log(261)
    return {"loss_before":float(loss), "loss_after":float(new_loss), "uniform_loss":math.log(261),
            "valid_targets":13, "parameter_count":1566, "independent_engine":"NumPy float64; no lab imports"}


def main():
    report = json.loads(SAVED.read_text(encoding="utf-8"))
    numerical = verify_report(report)
    blocks = []
    answer_containers = {}
    for name in ["embedding.md", "next-token-objective.md"]:
        page = DRAFT/name
        if not page.exists():
            page = ROOT/"docs/zh-cn/course/05-text-language"/name
        text = page.read_text(encoding="utf-8")
        answer_containers[name] = text.count("<summary>展开解答</summary>")
        assert answer_containers[name] == 6
        for i, code in enumerate(re.findall(r"^```python\n(.*?)^```", text, re.M | re.S), 1):
            with tempfile.TemporaryDirectory(prefix="llm-language-objective-block-") as tmp:
                script = Path(tmp)/"example.py"
                script.write_text(code, encoding="utf-8")
                result = subprocess.run([sys.executable,"-B","-X","utf8",str(script)],cwd=ROOT,
                                        capture_output=True,text=True,encoding="utf-8",timeout=60)
            assert result.returncode == 0, f"{name} block {i}\n{result.stderr}"
            blocks.append({"chapter":name,"block":i,"stdout":result.stdout,"stderr":result.stderr})
    assert len(blocks) == 9
    tests = subprocess.run([sys.executable,"-B","-X","utf8",str(LAB/"check_examples.py")],
                           cwd=ROOT,capture_output=True,text=True,encoding="utf-8",timeout=60)
    assert tests.returncode == 0, tests.stderr
    output = {"numerical":numerical, "blocks":blocks, "answer_containers":answer_containers,
              "answer_scope":"Containers counted only; explanations manually read, not proven by this script.",
              "tests_stdout":tests.stdout, "tests_stderr":tests.stderr,
              "report_sha256":hashlib.sha256(SAVED.read_bytes()).hexdigest(),
              "script_sha256":report["metadata"]["script_sha256"],
              "metadata":report["metadata"],
              "not_checked":["browser rendering", "GPU", "full-context language modeling", "quality/generalization"]}
    destination = ROOT/"research/reading/language-objectives-validation.json"
    destination.write_text(json.dumps(output,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"numpy_replay":"passed","python_blocks":len(blocks),"behavior_checks":22,
                      "answer_containers":12,"answer_correctness":"manual review only",
                      "report_sha256":output["report_sha256"]},ensure_ascii=False))


if __name__ == "__main__":
    main()
