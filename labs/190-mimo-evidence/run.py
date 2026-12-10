"""Recompute selected MiMo evidence offline. No inference or weight loading."""
import argparse
from decimal import Decimal
from fractions import Fraction
import json
from pathlib import Path
import random

FACTS = json.loads(Path(__file__).with_name("facts.json").read_text(encoding="utf-8"))


def infer_heads(rows, queries, key_dim, value_dim):
    count, remainder = divmod(rows - queries * key_dim, key_dim + value_dim)
    if count <= 0 or remainder:
        raise ValueError("QKV rows do not give a positive integer number of KV heads")
    return count


def geometry(edition, positions, batch=1, element_bytes=2):
    m = FACTS["models"][edition]
    if not 0 <= positions <= m["max_positions"] or batch < 1 or element_bytes not in (1, 2, 4):
        raise ValueError("positions outside configuration, invalid batch or element width")
    heads = {kind: infer_heads(shape[0], m["q_heads"], m["key_dim"], m["value_dim"])
             for kind, shape in m["qkv_shapes"].items()}
    if heads != m["config_heads"]:
        raise ValueError("header and configuration disagree")
    full = len(m["global_layers"])
    local = m["layers"] - full
    stride = batch * element_bytes * (m["key_dim"] + m["value_dim"])
    global_bytes = stride * full * heads["GA"] * positions
    window_bytes = stride * local * heads["SWA"] * min(positions, m["window"])
    total = global_bytes + window_bytes
    baseline = global_bytes + stride * local * heads["SWA"] * positions
    return dict(model=m["model"], positions=positions, batch=batch, element_bytes=element_bytes,
                kv_heads=heads, global_bytes=global_bytes, window_bytes=window_bytes,
                total_bytes=total, MiB=total / 2**20, unwindowed_bytes=baseline,
                fraction=str(Fraction(total, baseline)) if baseline else None)


DEMO = (
    ("原通知写着16点闭馆。请给出通知版本和闭馆时间。", ("原版", "16点")),
    ("更正通知将闭馆改为18点。请给出版本和新时间。", ("更正版", "18点")),
    ("按最新通知，报出版本和闭馆时间。", ("更正版", "18点")),
)


def draw(rng, choices, positive, teacher_positive):
    take_positive = rng.random() < positive
    return dict(token=choices[int(take_positive)],
                student_p=positive if take_positive else round(1 - positive, 4),
                teacher_p=teacher_positive if take_positive else round(1 - teacher_positive, 4))


def prefix(seed):
    rng = random.Random(seed)
    history = []
    turns = []
    for i, (question, answer) in enumerate(DEMO):
        history.append(dict(role="user", text=question))
        version = draw(rng, ("原版", "更正版"), (.25, .75, .60)[i], (.05, .95, .90)[i])
        corrected = version["token"] == "更正版"
        time = draw(rng, ("16点", "18点"), .80 if corrected else .25, .95 if corrected else .10)
        turns.append(dict(turn=i + 1, fixed_prefix=list(history), student_tokens=[version, time],
                          demonstration=list(answer)))
        history.append(dict(role="assistant", text=" ".join(answer)))
    return turns


def tables():
    total, _, loss = map(Decimal, FACTS["billion_tokens"]["Total"])
    visual, _, visual_loss = map(Decimal, FACTS["billion_tokens"]["Visual"])
    ratios = {"visual_of_all": (visual, total), "loss_within_visual": (visual_loss, visual),
              "visual_of_all_loss": (visual_loss, loss), "loss_within_all": (loss, total)}
    result = {key: f"{100 * n / d:.2f}%" for key, (n, d) in ratios.items()}
    scores = {}
    for task, row in FACTS["scores"].items():
        base, sft, rl = (Decimal(row[k]) for k in ("base", "sft", "domain_rl"))
        scores[task] = dict(metric=row["metric"], sft_minus_base_pp=str(sft - base),
                            domain_rl_minus_sft_pp=str(rl - sft))
    return dict(from_displayed_counts=result, score_differences=scores)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    geo = modes.add_parser("geometry")
    geo.add_argument("edition", choices=FACTS["models"])
    geo.add_argument("positions", type=int)
    geo.add_argument("--batch", type=int, default=1)
    geo.add_argument("--element-bytes", type=int, default=2, choices=(1, 2, 4))
    modes.add_parser("prefix").add_argument("--seed", type=int, default=3)
    modes.add_parser("tables")
    args = parser.parse_args()
    try:
        if args.mode == "geometry":
            result = geometry(args.edition, args.positions, args.batch, args.element_bytes)
        elif args.mode == "prefix":
            result = prefix(args.seed)
        else:
            result = tables()
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
