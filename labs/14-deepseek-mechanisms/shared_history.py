"""Follow a small causal candidate pool and count completed compressed KV entries."""
import argparse
import json

FIRST = (10, 9, 8, 7, 1, 0, -1)
NEXT = (2, 6, 12, 11, 9, 4, 5)


def trace(visible, budget, pin_latest=True):
    if not 1 <= visible <= len(FIRST) or not 1 <= budget <= 3:
        raise ValueError("Choose 1–7 visible positions and a budget of 1–3 blocks.")
    blocks = list(range((visible + 1) // 2))
    scores = [max(FIRST[2*b:min(2*b+2, visible)]) for b in blocks]
    newest = blocks[-1]
    chosen = sorted(blocks, key=lambda b: (pin_latest and b == newest, scores[b]), reverse=True)[:budget]
    slots = [i for i in range(len(FIRST)) if i // 2 in chosen]
    reachable = [i for i in slots if i < visible]
    picked = sorted(reachable, key=lambda i: NEXT[i], reverse=True)[:2]
    return dict(blocks=sorted(chosen), mask_slots=slots, reachable=reachable, picked=picked)


def global_bytes(tokens):
    if tokens < 0:
        raise ValueError("Token count must be nonnegative.")
    main = 512 // 2 + 512 // 16
    index = 128 // 2 + 128 // 32
    return (3 * (tokens // 2) + tokens) * (main + index)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--visible", type=int, choices=range(1,8), default=5)
    parser.add_argument("--blocks", type=int, choices=range(1,4), default=2)
    parser.add_argument("--unpin", action="store_true", help="Compare a scoring rule that does not reserve the newest block.")
    parser.add_argument("--tokens", type=int, default=3)
    args = parser.parse_args()
    if args.tokens < 0:
        parser.error("--tokens must be nonnegative")
    print(json.dumps(dict(trace=trace(args.visible,args.blocks,not args.unpin),tokens=args.tokens,
                          global_bytes=global_bytes(args.tokens)),indent=2))
