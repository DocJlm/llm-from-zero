"""Original five-record dispatch cards and their exact span labels."""
import hashlib
import json
from pathlib import Path
import random

HERE = Path(__file__).resolve().parent
PLAN = json.loads((HERE / "plan.json").read_bytes())
KEYS = PLAN["keys"]
SYMBOLS = PLAN["symbols_per_code_slot"]
DOC_START = 4
DOC_STOP = DOC_START + 3 * KEYS
SEQ_LEN = DOC_STOP + 1
VOCAB = 4 + KEYS + 2 * SYMBOLS


def make_cards():
    rng = random.Random(PLAN["data_seed"])
    seen = set()
    cards = []
    while len(cards) < PLAN["train_cards"] + PLAN["test_cards"]:
        codes = tuple(rng.sample(range(SYMBOLS**2), KEYS))
        if codes in seen:
            continue
        seen.add(codes)
        order = list(range(KEYS))
        rng.shuffle(order)
        cards.append((codes, tuple(order)))
    return cards[:PLAN["train_cards"]], cards[PLAN["train_cards"]:]


def identity(cards):
    return hashlib.sha256(json.dumps(cards,separators=(",", ":")).encode()).hexdigest()


def example(card, query_key, order):
    codes, _ = card
    ids = [1, 3, 4 + query_key, 2]
    for key in order:
        first, last = divmod(codes[key], SYMBOLS)
        ids.extend([4 + key, 4 + KEYS + first, 4 + KEYS + SYMBOLS + last])
    ids.append(2)
    row = order.index(query_key)
    begin = DOC_START + 3*row + 1
    return ids, begin, begin+1, row


def move_to_row(order, key, row):
    others = [v for v in order if v != key]
    return others[:row] + [key] + others[row:]


def training_item(cards, index, layout, epoch):
    key = index % KEYS
    if layout == "center":
        row = PLAN["center_zero_based_row"]
    elif layout == "rotate":
        row = (index // KEYS + epoch) % KEYS
    else:
        raise ValueError("unknown training layout")
    return example(cards[index], key, move_to_row(cards[index][1], key, row))


def training_order(count, epoch):
    ids = list(range(count))
    random.Random(PLAN["data_seed"] + epoch + 1).shuffle(ids)
    return ids


def heldout_items(cards, mode):
    for index, card in enumerate(cards):
        asked = index % KEYS
        for variant in range(KEYS):
            if mode == "move_record":
                key = asked
                # Rotate the passage as a whole; only the target's position is prescribed.
                order = card[1]
                shift = (order.index(key)-variant) % KEYS
                order = order[shift:] + order[:shift]
            elif mode == "change_query":
                key = variant
                order = card[1]
            else:
                raise ValueError("unknown evaluation mode")
            yield index, variant, key, example(card, key, order)
