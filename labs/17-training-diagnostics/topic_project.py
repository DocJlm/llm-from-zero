"""Frozen representation and scoring shared by the two standalone project commands."""
from hashlib import sha256
import json
from pathlib import Path

import torch
from torch.nn import functional as F

from training_diagnostics import CLASS_NAMES, KEYWORDS, TopicMLP, feature_rows

HERE = Path(__file__).resolve().parent


def load_rows(name):
    rows = json.loads((HERE / name).read_bytes())
    if not rows or len({r[0] for r in rows}) != len(rows):
        raise ValueError("empty split or duplicate sample ID")
    for sample_id, text, label in rows:
        if not isinstance(sample_id,str) or not isinstance(text,str) or type(label) is not int or not 0 <= label < len(CLASS_NAMES):
            raise ValueError("invalid labeled request")
    return rows


def fingerprint(value):
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",",":")).encode("utf-8")
    return sha256(raw).hexdigest()


def representation():
    return dict(classes=CLASS_NAMES, keywords=KEYWORDS, width=[3,8,3], dtype="float64",
                feature_code=sha256((HERE/"training_diagnostics.py").read_bytes()).hexdigest())


def tensors(rows):
    features = torch.tensor(feature_rows(rows), dtype=torch.float64)
    labels = torch.tensor([r[2] for r in rows], dtype=torch.long)
    return features, labels


def predictions(model, rows):
    model.eval()
    x, y = tensors(rows)
    with torch.no_grad():
        scores = model(x)
        losses = F.cross_entropy(scores, y, reduction="none")
        classes = scores.argmax(dim=1).tolist()
    samples = [dict(id=r[0], features=f, label=r[2], prediction=c, loss=loss)
               for r, f, c, loss in zip(rows, feature_rows(rows), classes, losses.tolist(), strict=True)]
    return dict(count=len(samples), correct=sum(s["prediction"]==s["label"] for s in samples),
                mean_loss=losses.mean().item(), samples=samples)


def selected_model(snapshot):
    if snapshot.get("kind") != "selected-topic-model-v1" or snapshot["representation"] != representation():
        raise ValueError("expected matching selected weights (best.pt)")
    model = TopicMLP()
    model.load_state_dict(snapshot["model"])
    return model
