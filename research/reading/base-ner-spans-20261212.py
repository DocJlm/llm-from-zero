"""Replay the data representation path, without training or running an API."""
import ast
from collections import Counter
from contextlib import redirect_stdout
from fractions import Fraction
from hashlib import sha1, sha256
from io import StringIO
import json
import os
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

import torch
from torch.utils.data import Dataset, DataLoader
from torch.nn.utils.rnn import pad_sequence

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SNAPSHOT = ROOT / ".references/datawhalechina/base-llm"
EXTRA = ROOT / ".references/base-llm-figures-20261212"
MANIFEST = ROOT / "research/manifests/datawhalechina--base-llm.json"
CONFIG = json.loads(MANIFEST.read_bytes())
COMMIT = "b46efecd456cde9b3b0a572d289996dd106a1425"
LOCK = {r["path"]: r for r in CONFIG["files"]}
C8 = "code/C8/"
C14 = "code/C14/ner_deployment/"
RESULT = Path(__file__).with_suffix(".json")


def digest(b):
    return sha256(b).hexdigest()


def source(name, records, copy=None):
    f = copy or SNAPSHOT / name
    if not f.exists():
        f = EXTRA / name
    data = f.read_bytes()
    key = sha1(("blob %d\0" % len(data)).encode() + data).hexdigest()
    assert CONFIG["commit"] == COMMIT
    assert (key, len(data)) == (LOCK[name]["blob_sha"], LOCK[name]["bytes"]), name
    records[name] = dict(blob=key, bytes=len(data), sha256=digest(data))
    return f


def selected(name, records, names, base=None):
    """Only definitions reviewed in the frozen files; skip imports and entry points."""
    f = source(name, records)
    tree = ast.parse(f.read_text("utf8"))
    nodes = [n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name in names]
    assert [n.name for n in nodes] == names
    if name == C14+"predict.py":
        nodes = [n for n in nodes[0].body if isinstance(n, ast.FunctionDef) and n.name == "_extract_entities"]
        assert len(nodes) == 1
    env = dict(json=json, os=os, Counter=Counter, torch=torch, Dataset=Dataset,
               DataLoader=DataLoader, pad_sequence=pad_sequence)
    env.update(base or {})
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(f), "exec"), env)
    return {n.name: env[n.name] for n in nodes}


def load(records):
    from abc import ABC, abstractmethod
    env = {}
    for path, wanted in [
        ("src/utils/file_io.py", ["load_json"]),
        ("src/tokenizer/base.py", ["BaseTokenizer"]),
        ("src/tokenizer/vocabulary.py", ["Vocabulary"]),
        ("src/tokenizer/char_tokenizer.py", ["normalize_text", "CharTokenizer"]),
        ("src/data/dataset.py", ["NerDataset"]),
        ("src/data/data_loader.py", ["create_ner_dataloader"]),
        ("src/metrics/entity_metrics.py", ["_trans_entity2tuple","calculate_entity_level_metrics"]),
    ]:
        env.update(selected(C8+path, records, wanted, dict(env, ABC=ABC, abstractmethod=abstractmethod)))
        if path.startswith(("src/utils/","src/tokenizer/")):
            source(C14+path,records)
            assert records[C8+path] == records[C14+path]
    env.update(selected(C14+"predict.py", records, ["NerPredictor"]))
    cats = selected(C8+"01_build_category.py",records,["save_json","collect_entity_types_from_file","generate_tag_map"])
    words = selected(C8+"02_build_vocabulary.py",records,["save_json","normalize_text","create_char_vocab"])
    return env, cats, words


def gold(row):
    spans = set()
    for e in row["entities"]:
        a, end = e["start_idx"], e["end_idx"] + 1
        assert 0 <= a < end <= len(row["text"]) and row["text"][a:end] == e["entity"]
        spans.add((e["type"], a, end))
    return spans


def oracle(names, types):
    # A complete run is S or B followed by zero or more M and then E, all one type.
    tags = "".join(t[0] for t in names)
    result = set()
    for m in re.finditer(r"S|BM*E", tags):
        a, end = m.span()
        cats = {v[2:] for v in names[a:end]}
        if len(cats) == 1:
            kind, = cats
            assert kind in types
            result.add((kind,a,end))
    return result


def best_nonoverlapping(spans):
    finish = 0
    count = 0
    for _, a, b in sorted(spans, key=lambda t:t[2]):
        if a >= finish:
            finish = b
            count += 1
    return count


def best_by_prefix(spans, length):
    # dp[j] counts the best disjoint subset that ends before character j.
    starts = {}
    for _, a, b in spans:
        starts.setdefault(b, []).append(a)
    dp = [0]
    for end in range(1,length+1):
        choices = [dp[a]+1 for a in starts.get(end, ())]
        dp.append(max([dp[-1], *choices]))
    return dp[-1]


def summarize(split, path, tagmap, vocab, env, train_vocab):
    tokenizer = env["CharTokenizer"](vocab)
    id2tag = {i:s for s,i in tagmap.items()}
    types = {n[2:] for n in tagmap if n != "O"}
    dataset = env["NerDataset"](path,tokenizer,tagmap)
    observed, chars, raw = Counter(), Counter(), Counter()
    sequence = sha256()
    for i,r in enumerate(dataset.records):
        text = r["text"]
        tokens = tokenizer.text_to_tokens(text)
        assert len(tokens) == len(text)
        raw.update(text)
        chars.update(tokens)
        observed["rows"] += 1
        observed["changed_texts"] += int(tokens != list(text))
        observed["changed_positions"] += sum(x != y for x,y in zip(tokens,text,strict=True))
        observed["unknown_train_only"] += sum(x not in train_vocab for x in tokens)
        observed["unknown_combined"] += sum(x not in vocab.token_to_id for x in tokens)
        original = gold(r)
        flat = best_nonoverlapping(original)
        assert flat == best_by_prefix(original,len(text))
        observed["annotations"] += len(r["entities"])
        observed["unique_per_record"] += len(original)
        observed["nonoverlap_max"] += flat
        overlap = flat < len(original)
        observed["overlap_rows"] += int(overlap)
        actual = dataset[i]
        assert actual["token_ids"].tolist() == tokenizer.tokens_to_ids(tokens)
        ids = actual["label_ids"]
        tags = [id2tag[x] for x in ids.tolist()]
        recovered = env["_trans_entity2tuple"](ids,id2tag)
        assert recovered == oracle(tags, types)
        outside = env["_extract_entities"](None,tokens,tags)
        assert recovered == {(e["type"],e["start"],e["end"]) for e in outside}
        assert all(e["text"] == "".join(tokens[e["start"]:e["end"]]) for e in outside)
        observed["normalized_entity_text_differences"] += sum(
            e["text"] != text[e["start"]:e["end"]] for e in outside)
        sequence.update((json.dumps([i,sorted(recovered)],separators=(",",":"))+"\n").encode())
        r["entities"].reverse()
        try:
            reversed_ids = dataset[i]["label_ids"]
        finally:
            r["entities"].reverse()
        reverse = env["_trans_entity2tuple"](reversed_ids,id2tag)
        assert reverse == oracle([id2tag[x] for x in reversed_ids.tolist()],types)
        if not overlap:
            assert original == recovered == reverse
        observed["reversed_labels_changed_rows"] += int(not torch.equal(ids,reversed_ids))
        observed["reversed_spans_changed_rows"] += int(recovered != reverse)
        for key, decoded in [("forward",recovered),("reversed",reverse)]:
            observed[key+"_exact_rows"] += int(decoded == original)
            observed[key+"_matched"] += len(original & decoded)
            observed[key+"_lost"] += len(original - decoded)
            observed[key+"_extra"] += len(decoded - original)
            observed[key+"_decoded"] += len(decoded)
            observed[key+"_below_max_rows"] += int(len(original & decoded) < flat)
            assert len(original & decoded) <= flat
    observed["raw_chars"] = sum(raw.values())
    observed["raw_distinct"] = len(raw)
    observed["normalized_distinct"] = len(chars)
    if split == "train":
        assert len(raw) == 2837 and [raw[c] for c in "，。的、性病血1可）有（"] == [
            28101,14938,14271,9909,8756,7079,6580,5905,5816,5723,5623,5614]
        assert [(e["start_idx"],e["end_idx"],e["type"]) for e in dataset.records[0]["entities"]] == [
            (3,7,"pro"),(9,13,"pro"),(16,33,"dis"),(35,38,"pro")]
    for key in ("forward","reversed"):
        assert observed[key+"_matched"]+observed[key+"_lost"] == observed["unique_per_record"]
        assert observed[key+"_matched"]+observed[key+"_extra"] == observed[key+"_decoded"]
    observed["forward_retained_fraction"] = str(Fraction(observed["forward_matched"],observed["unique_per_record"]))
    return dict(counts=observed, decoded_sha256=sequence.hexdigest())


def score_copy(env, path, vocab, tagmap):
    loader = env["create_ner_dataloader"](path,env["CharTokenizer"](vocab),tagmap,batch_size=32)
    ids, masks = [], []
    for row in loader:
        label, mask = row["label_ids"],row["attention_mask"]
        assert torch.equal(mask.bool(),label != -100)
        ids.append(label)
        masks.append(mask)
    score = env["calculate_entity_level_metrics"](ids,ids,masks,{i:k for k,i in tagmap.items()})
    assert score == dict(precision=1.,recall=1.,f1=1.)
    return dict(batches=len(ids), valid_tokens=sum(int(m.sum()) for m in masks), **score)


def illustration(env, tokenizer):
    tokens = tokenizer.text_to_tokens("去蓝桥书店吧")
    output = {}
    for label,tags in [
        ("outer_last",["O","B-shop","M-shop","M-shop","E-shop","O"]),
        ("inner_last",["O","B-place","E-place","M-shop","E-shop","O"])
    ]:
        output[label] = env["_extract_entities"](None,tokens,tags)
    assert [v[0]["text"] for v in output.values()] == ["蓝桥书店","蓝桥"]
    assert [len(v) for v in output.values()] == [1,1]
    direct = "  去Ａ区！  "
    clean = direct.strip()
    tokens = tokenizer.text_to_tokens(clean)
    item, = env["_extract_entities"](None,tokens,["O","B-zone","E-zone","O"])
    assert (item["start"],item["end"],item["text"]) == (1,3,"A区")
    assert clean[1:3] == direct[3:5] == "Ａ区"
    return dict(overlap=output, normalized=dict(input=direct,clean=clean,entity=item,raw_range=[3,5]))


def run():
    assert CONFIG["commit"] == COMMIT
    torch.set_num_threads(1)
    rec = {}
    env,cats,words = load(rec)
    paths = {k:source(C8+"data/CMeEE-V2_"+k+".json",rec) for k in ("train","dev")}
    tags = source(C8+"data/categories.json",rec)
    vocab = source(C8+"data/vocabulary.json",rec)
    tagmap = json.loads(tags.read_bytes())
    book = env["Vocabulary"](vocab)
    for item in ("data/categories.json","data/vocabulary.json"):
        source(C14+item,rec,SNAPSHOT/C8/item if (SNAPSHOT/C8/item).exists() else EXTRA/C8/item)
        assert rec[C8+item] == rec[C14+item]
    config = json.loads(source(C14+"checkpoints/config.json",rec).read_bytes())
    assert (config["vocab_file"],config["tags_file"]) == (vocab.name,tags.name)
    for item in [C8+"05_train.py",C8+"src/trainer/trainer.py",C14+"main.py",
                 "docs/chapter8/01_named_entity_recognition.md","docs/chapter8/04_evaluation_and_prediction.md"]:
        source(item,rec)
    assert len(book) == len(set(book.tokens))
    assert len(tagmap) == 37 and book.pad_id == 0 and book.unk_id == 1
    builds = {}
    with TemporaryDirectory() as folder, redirect_stdout(StringIO()):
        for name,inputs in [("train",[paths["train"]]),("combined",list(paths.values()))]:
            out_tags = Path(folder)/(name+"_tags.json")
            out_vocab = Path(folder)/(name+"_vocab.json")
            cats["generate_tag_map"](inputs,out_tags)
            words["create_char_vocab"](inputs,out_vocab,1)
            assert json.loads(out_tags.read_bytes()) == tagmap
            tokens = json.loads(out_vocab.read_bytes())
            builds[name] = dict(vocabulary_size=len(tokens),categories=len(tagmap),
                                vocabulary_lf_sha256=digest(out_vocab.read_text("utf8").encode()),
                                categories_lf_sha256=digest(out_tags.read_text("utf8").encode()))
            if name == "train":
                train_vocab = set(tokens)
                train_ids = {v:i for i,v in enumerate(tokens)}
            else:
                assert tokens == book.tokens
                assert builds[name]["categories_lf_sha256"] == digest(tags.read_bytes())
                assert builds[name]["vocabulary_lf_sha256"] == digest(vocab.read_bytes())
                builds["common_ids_changed"] = sum(book.token_to_id[t] != i for t,i in train_ids.items())
    data = {k:summarize(k,p,tagmap,book,env,train_vocab) for k,p in paths.items()}
    test = score_copy(env, paths["dev"],book,tagmap)
    assert test["valid_tokens"] == data["dev"]["counts"]["raw_chars"]
    return dict(commit=COMMIT, inputs=rec, manifest=digest(MANIFEST.read_bytes()),
                script=digest(Path(__file__).read_bytes()), python=sys.version.split()[0],
                torch=torch.__version__, device="cpu", model_runs=0,
                vocabulary=builds, counts=data, dev_label_self_comparison=test,
                synthetic=illustration(env,env["CharTokenizer"](book)))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Assertions required")
    report=run()
    if sys.argv[1:] == ["--write"]:
        RESULT.write_bytes((json.dumps(report, ensure_ascii=False,indent=2)+"\n").encode())
    else:
        assert not sys.argv[1:] and report == json.loads(RESULT.read_bytes())
    for key in ("counts","vocabulary","dev_label_self_comparison"):
        print(key, report[key])
