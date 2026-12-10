"""Check the three immutable HW7 companion files without loading weights or executing the notebook."""
from collections import Counter
import csv
from hashlib import sha1, sha256
from io import StringIO
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REPO = "datawhalechina/leedl-tutorial"
COMMIT = "42006a081f7bd9b977bd830cc6baa9c83b1dfa07"
PREFIX = "Homework/HW7_Bert/"


def check():
    manifest = json.loads((HERE.parent / "manifests/datawhalechina--leedl-tutorial.json").read_bytes())
    assert manifest["repository"] == REPO and manifest["commit"] == COMMIT
    entries = {r["path"]:r for r in manifest["files"]}
    sources = {}

    def load(name):
        path = PREFIX + name
        raw = (ROOT/".references"/REPO/path).read_bytes()
        blob = sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        assert blob == entries[path]["blob_sha"] and len(raw) == entries[path]["bytes"]
        sources[name] = dict(path=path, blob=blob, bytes=len(raw), sha256=sha256(raw).hexdigest())
        return raw

    splits = {}
    dataset = {}
    for split in ("train", "test"):
        data = json.loads(load("hw7_" + split + ".json"))
        questions, paragraphs = data["questions"], data["paragraphs"]
        ids = [q["id"] for q in questions]
        assert all(type(i) is int for i in ids) and len(set(ids)) == len(ids)
        assert all(type(q["paragraph_id"]) is int and 0 <= q["paragraph_id"] < len(paragraphs) for q in questions)
        splits[split] = dict(questions=len(ids), unique_ids=len(set(ids)), paragraphs=len(paragraphs),
                             referenced_paragraphs=len({q["paragraph_id"] for q in questions}))
        dataset[split] = questions, paragraphs

    span = Counter()
    questions, paragraphs = dataset["train"]
    for q in questions:
        start, end, answer = q["answer_start"], q["answer_end"], q["answer_text"]
        paragraph = paragraphs[q["paragraph_id"]]
        assert isinstance(answer, str) and answer and type(start) is int and type(end) is int
        assert 0 <= start <= end < len(paragraph)
        span["inclusive_match"] += paragraph[start:end+1] == answer
        span["exclusive_match"] += paragraph[start:end] == answer
        span["single_character"] += start == end
        span["ascii_comma_in_gold"] += "," in answer
        span["ascii_space_in_gold"] += " " in answer

    with StringIO(load("result.csv").decode("utf-8-sig"), newline="") as stream:
        reader = csv.DictReader(stream)
        assert reader.fieldnames == ["ID", "Answer"]
        rows = list(reader)
    assert all(set(r) == {"ID", "Answer"} and isinstance(r["Answer"], str) for r in rows)
    predictions = {int(r["ID"]):r["Answer"] for r in rows}
    questions, paragraphs = dataset["test"]
    assert len(predictions) == len(rows) and set(predictions) == {q["id"] for q in questions}

    gold = Counter()
    predicted = Counter()
    id_ranges = {}
    for q in questions:
        labels = (q["answer_text"], q["answer_start"], q["answer_end"])
        if labels == (None, None, None):
            state = "json_null_triple"
        elif labels == ("null", "null", "null"):
            state = "string_null_triple"
        else:
            raise ValueError(("unexpected labels", q["id"]))
        gold[state] += 1
        ids = id_ranges.setdefault(state, [])
        ids.append(q["id"])
        answer = predictions[q["id"]]
        if not answer:
            predicted["empty"] += 1
        elif answer in paragraphs[q["paragraph_id"]]:
            predicted["nonempty_literal_substring"] += 1
        else:
            predicted["nonempty_outside_literal_substrings"] += 1
        for tag in ("[UNK]", "[SEP]", "[CLS]", ",", "，"):
            predicted["contains_" + tag] += tag in answer
    ranges = {}
    for state, ids in id_ranges.items():
        first, last = min(ids), max(ids)
        assert sorted(ids) == list(range(first, last+1))
        ranges[state] = [first, last]
    applicable = sum(gold.values())
    assert span["inclusive_match"] == len(dataset["train"][0]) and span["exclusive_match"] == 0
    assert applicable == len(predictions) and sum(predicted[k] for k in
        ("empty", "nonempty_literal_substring", "nonempty_outside_literal_substrings")) == applicable
    return dict(repository=REPO, commit=COMMIT, sources=sources, splits=splits, train_spans=dict(span),
                test_placeholders=dict(gold), test_id_ranges=ranges, prediction_rows=len(rows),
                predictions=dict(predicted), usable_test_references=0, test_exact_match=None,
                dev_json_in_repository=PREFIX+"hw7_dev.json" in entries,
                scope="三份固定数据逐行程序核对。子串按 Python 字符串原样比较，未规范化；测试无可用参考答案。")


if __name__ == "__main__":
    assert __debug__
    print(json.dumps(check(), ensure_ascii=False, indent=2))
