"""只读复算 Lab21 的指定微型模型，用 NumPy 逐位置计算，不导入训练程序或 PyTorch。"""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
V, C, PAD, BOS, EOS, IGNORE = 261, 3, 259, 260, 256, -100


def require(ok, field):
    if not ok:
        raise ValueError(f"{field} 与这次实验的预期不符")


def compare(field, actual, expected):
    """先验形状，不能让一个碰巧相同的数广播成整列。"""
    got, want = np.asarray(actual), np.asarray(expected)
    require(got.shape == want.shape, field + " 形状")
    if want.dtype.kind in "biu":
        require(got.dtype.kind == want.dtype.kind, field + " 类型")
        ok = got == want
    else:
        require(got.dtype.kind in "fi", field + " 类型")
        ok = np.isfinite(got) & np.isclose(got, want, rtol=2e-13, atol=2e-14)
    if not ok.all():
        where = tuple(int(i) for i in np.argwhere(~ok)[0])
        raise ValueError(f"{field}{where} 记录为 {got[where]}，复算为 {want[where]}")


def inputs(report):
    for key, path in {
        "script_sha256": HERE / "language_objectives.py",
        "lab20_code_sha256": HERE.parent / "20-text-tokenization/text_tokenization.py",
        "tokenizer_sha256": HERE / "tokenizer.json",
        "corpus_sha256": HERE / "corpus.json",
    }.items():
        require(report["metadata"][key] == sha256(path.read_bytes()).hexdigest(), key)
    config = dict(pad=PAD, bos=BOS, eos=EOS, ignore=IGNORE, vocab=V, channels=C,
                  lr=0.1, class_weights=None, label_smoothing=0.0)
    for key, value in config.items():
        require(report["config"][key] == value, "config." + key)
    records = json.loads((HERE / "corpus.json").read_bytes())
    codec = json.loads((HERE / "tokenizer.json").read_bytes())
    require(records == report["records"], "records")
    require(codec == report["tokenizer"] and codec["merges"] == [[65, 73], [257, 32]]
            and codec["eos_id"] == EOS and codec["normalization"] == "none", "tokenizer")

    # 只针对这两条合并规则。每轮按从左到右的不重叠顺序消费相邻编号。
    docs = []
    for item in records:
        ids = list(item["text"].encode("utf8"))
        for left, right, new in [(65, 73, 257), (257, 32, 258)]:
            out = []
            for token in ids:
                if token == right and out and out[-1] == left:
                    out[-1] = new
                else:
                    out.append(token)
            ids = out
        docs.append([BOS, *ids, EOS])
    lengths = [len(doc)-1 for doc in docs]
    require(lengths == [2, 3, 8], "文档长度")
    x = np.full((3, 8), PAD, dtype=np.int64)
    y = np.full_like(x, IGNORE)
    for i, doc in enumerate(docs):
        x[i, :lengths[i]], y[i, :lengths[i]] = doc[:-1], doc[1:]
    padded = report["padded"]
    require(padded["documents"] == docs, "padded.documents")
    for key, expected in dict(x=x, y=y, lengths=lengths, input_valid=x!=PAD, loss_valid=y!=IGNORE).items():
        compare("padded." + key, padded[key], expected)
    packed = report["packed_first_two"]
    require(packed["documents"] == docs[:2], "packed_first_two.documents")
    owners = [0]*len(docs[0]) + [1]*len(docs[1])
    stream = docs[0] + docs[1]
    targets = [token if owners[i] == owners[i+1] else IGNORE for i, token in enumerate(stream[1:])]
    allowed = [[j<=i and a==b for j,b in enumerate(owners[:-1])] for i,a in enumerate(owners[:-1])]
    for key, expected in dict(x=stream[:-1], y=targets, input_doc_ids=owners[:-1],
                              loss_valid=np.array(targets)!=IGNORE, allowed_context=allowed).items():
        compare("packed_first_two." + key, packed[key], expected)
    return x, y


def forward_backward(e, w, x, y):
    # 每个目标贡献一次。相同编号可能出现在几篇文档里，要向同一行累加。
    count = int(np.count_nonzero(y != IGNORE))
    scores = np.empty((*x.shape, V))
    losses = np.zeros(x.shape)
    dz = np.zeros_like(scores)
    de, dw = np.zeros_like(e), np.zeros_like(w)
    for i, j in np.ndindex(x.shape):
        token, target = x[i, j], y[i, j]
        h = e[token]
        z = scores[i, j] = w @ h
        if target == IGNORE:
            continue
        shifted = z - z.max()
        weights = np.exp(shifted)
        losses[i, j] = math.log(weights.sum()) - shifted[target]
        g = weights / weights.sum()
        g[target] -= 1
        g /= count
        dz[i, j] = g
        dw += np.outer(g, h)
        if token != PAD:
            de[token] += g @ w
    return scores, losses, float(losses.sum()/count), dz, de, dw


def verify(report):
    x, y = inputs(report)
    step = report["one_step"]
    for key, value in dict(x=x, labels=y, count=13, parameter_count=2*V*C, lr=0.1).items():
        compare("one_step." + key, step[key], value)
    a = np.arange(V*C, dtype=np.float64).reshape(V, C)
    e, w = (a%11-5)/10, (a%7-3)/10
    e[PAD] = 0
    z, each, before, dz, de, dw = forward_backward(e, w, x, y)
    new_e, new_w = e - .1*de, w - .1*dw
    new_z, _, after, *_ = forward_backward(new_e, new_w, x, y)
    for phase, emb, head in [("before",e,w), ("parameter_gradients",de,dw), ("after",new_e,new_w)]:
        compare(phase+".embedding.weight", step[phase]["embedding.weight"], emb)
        compare(phase+".head.weight", step[phase]["head.weight"], head)
    for key, value in dict(logits_before=z, logits_after=new_z, loss_before=before,
                           loss_after=after, logit_gradients=dz, per_position_loss=each).items():
        compare("one_step." + key, step[key], value)
    return dict(valid_targets=int((y!=IGNORE).sum()), parameter_count=e.size+w.size,
                loss_before=before, loss_after=after, uniform_loss=math.log(V),
                input_bos_count=int((x==BOS).sum()), input_bos_gradient=de[BOS].tolist())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path, help="本次运行写出的 report.json")
    args = parser.parse_args()
    try:
        result = verify(json.loads(args.report.read_bytes()))
    except (OSError, ValueError, KeyError, TypeError, IndexError, OverflowError) as exc:
        parser.error(f"复算未通过，检查报告和配套文件。{exc}")
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
