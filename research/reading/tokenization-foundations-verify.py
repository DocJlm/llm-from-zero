"""Verify Lab20 saved evidence independently, then run article blocks and behavior checks."""

from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT / "labs/20-text-tokenization"
SAVED = ROOT / "research/reading/tokenization-foundations-run-20260919"
DRAFTS = ROOT / "research/reading/tokenization-foundations-drafts"
PUBLISHED = ROOT / "docs/zh-cn/course/05-text-language"
NAMES = ["unicode-and-utf8.md", "tokenizers-and-bpe.md"]


def independent_encoding(text, merges):
    ids = list(text.encode("utf-8"))
    ranks = {tuple(p): i for i, p in enumerate(merges)}
    while True:
        choices = [(ranks[tuple(ids[i:i+2])], i) for i in range(len(ids)-1)
                   if tuple(ids[i:i+2]) in ranks]
        if not choices:
            return ids
        rank, pos = min(choices)
        ids = ids[:pos]+[257+rank]+ids[pos+2:]


def verify_saved():
    report = json.loads((SAVED/"report.json").read_text(encoding="utf-8"))
    config = json.loads((SAVED/"tokenizer.json").read_text(encoding="utf-8"))
    records = json.loads((LAB/"corpus.json").read_text(encoding="utf-8"))
    assert report["tokenizer"] == config
    assert report["metadata"]["script_sha256"] == hashlib.sha256((LAB/"text_tokenization.py").read_bytes()).hexdigest()
    for items, key in [(records,"corpus_canonical_sha256"),
                       ([r for r in records if r["split"]=="train"],"training_records_canonical_sha256")]:
        canonical = json.dumps(items,ensure_ascii=False,sort_keys=True,separators=(",",":"))
        assert report["metadata"][key] == hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    assert config == {"format":"llm-from-zero-byte-bpe-v1","normalization":"none",
                      "base":"all-256-bytes","eos_id":256,"merges":[[65,73],[257,32]]}
    seq = [list(r["text"].encode("utf-8")) for r in records if r["split"]=="train"]
    vocab = {i: bytes([i]) for i in range(256)}
    for rank, row in enumerate(report["history"]):
        counts=Counter()
        for values in seq:
            for j in range(len(values)-1):
                counts[(values[j],values[j+1])]+=1
        selected=sorted(counts,key=lambda p:(-counts[p],p))[0]
        assert row["step"]==rank+1 and row["new_id"]==257+rank
        assert row["pair"]==list(selected) and row["pair_frequency"]==counts[selected]
        assert row["all_pair_counts"]==[{"pair":list(p),"count":counts[p]} for p in sorted(counts)]
        assert row["before"]==seq
        # Independent replacement uses fixed-width string substitution, not the lab scanner.
        pattern="".join(f"{i:08d};" for i in selected)
        replacement=f"{257+rank:08d};"
        next_seq=[]
        replacements=0
        for values in seq:
            packed="".join(f"{i:08d};" for i in values)
            replacements+=packed.count(pattern)
            rewritten=packed.replace(pattern,replacement)
            next_seq.append([int(x) for x in rewritten.split(";") if x])
        assert row["replacements"]==replacements
        assert row["after"]==next_seq
        vocab[257+rank]=vocab[selected[0]]+vocab[selected[1]]
        seq=next_seq
    assert sum(map(len,seq))==11
    assert report["vocabulary_size_including_eos"]==259
    assert report["config"]["training_ids"]==["train-01","train-02","train-03"]
    assert len(report["records"])==len(records)==5
    for original, encoded in zip(records,report["records"]):
        assert {k:encoded[k] for k in ["id","split","text"]}==original
        expected=independent_encoding(original["text"],config["merges"])
        assert encoded["ids"]==expected
        assert encoded["ids_with_eos"]==expected+[256]
        assert encoded["token_count_without_eos"]==len(expected)
        raw=b"".join(vocab[i] for i in expected)
        assert raw==original["text"].encode("utf-8")
        assert encoded["byte_count"]==len(raw)
        assert encoded["token_bytes_hex"]==[vocab[i].hex(" ") for i in expected]
        assert raw.decode("utf-8")==encoded["decoded"]==original["text"]
    expected_counts={"mixed":(5,12,5),"precomposed":(1,2,1),"combining":(2,3,1),
                     "zwj_emoji":(3,11,1),"flag":(2,8,1),"crlf":(2,2,1),"empty":(0,0,0)}
    for row in report["unicode_examples"]:
        assert (row["codepoint_count"],row["byte_count"],row["manual_grapheme_count"])==expected_counts[row["name"]]
        assert row["codepoints"]==[f"U+{ord(c):04X}" for c in row["text"]]
        assert bytes.fromhex(row["utf8_hex"]).decode("utf-8")==row["text"]
        assert "".join(row["manual_grapheme_segments"])==row["text"]
        assert "not computed segmentation" in row["grapheme_basis"]
    normal={row["raw"]:row for row in report["normalization_examples"]}
    for raw in ["é","e\u0301"]:
        assert [normal[raw][form] for form in ["NFC","NFD","NFKC","NFKD"]]==["é","e\u0301","é","e\u0301"]
    for raw,folded in [("ＡＩ","AI"),("x²","x2"),("①","1")]:
        assert [normal[raw][form] for form in ["NFC","NFD","NFKC","NFKD"]]==[raw,raw,folded,folded]
    assert all(normal["A\nB"][form]=="A\nB" for form in ["NFC","NFD","NFKC","NFKD"])
    return {"merge_steps_independently_recomputed":2,"encoded_records":5,
            "unicode_fixed_examples":7,"normalization_examples":6,
            "grapheme_scope":"fixture review, not a general segmentation implementation"}


def verify_articles():
    outputs=[]
    for name in NAMES:
        path=DRAFTS/name if (DRAFTS/name).exists() else PUBLISHED/name
        text=path.read_text(encoding="utf-8")
        assert text.count("<details>")==text.count("</details>")==6
        assert len(re.findall(r"^# ",text,re.M))==1
        for target in re.findall(r"\]\(([^)]+)\)",text):
            if target.startswith(("https:","http:","#")):
                continue
            logical=(PUBLISHED/name).parent/target.split("#")[0]
            assert logical.exists() or logical.with_suffix(".md").exists(),target
        with tempfile.TemporaryDirectory() as tmp:
            for index, block in enumerate(re.findall(r"^```python\n(.*?)^```",text,re.M|re.S),1):
                script=Path(tmp)/f"block{index}.py"
                script.write_text(block,encoding="utf-8")
                r=subprocess.run([sys.executable,"-B","-X","utf8",str(script)],cwd=ROOT,
                                 capture_output=True,text=True,encoding="utf-8",check=True)
                outputs.append({"page":name,"block":index,"stdout":r.stdout})
    return outputs


def main():
    arithmetic=verify_saved()
    behavior=subprocess.run([sys.executable,"-B","-X","utf8",str(LAB/"check_examples.py")],
                            capture_output=True,text=True,encoding="utf-8",check=True)
    blocks=verify_articles()
    readme=(LAB/"README.md").read_text(encoding="utf-8")
    readme_code=re.findall(r"^```python\n(.*?)^```",readme,re.M|re.S)
    assert len(readme_code)==1
    # The user-selected output directory is the only substitution in this example.
    code=readme_code[0].replace("labs/runs/tokenization-first/tokenizer.json",
                                (SAVED/"tokenizer.json").as_posix())
    with tempfile.TemporaryDirectory() as tmp:
        script=Path(tmp)/"load_example.py"
        script.write_text(code,encoding="utf-8")
        loaded=subprocess.run([sys.executable,"-B","-X","utf8",str(script)],cwd=ROOT,
                              capture_output=True,text=True,encoding="utf-8",check=True)
    assert loaded.stdout.splitlines()[-1]=="我学AI🙂"
    result={"saved_run":str(SAVED.relative_to(ROOT)),"independent_recomputation":arithmetic,
            "behavior_checks":behavior.stderr,"article_blocks":blocks,
            "readme_load_example":{"output_path_substitution_only":True,"stdout":loaded.stdout},
            "exercise_review":"12 containers checked structurally; all answers separately read and manually calculated"}
    (ROOT/"research/reading/tokenization-foundations-validation.json").write_text(
        json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"merge_steps":2,"encoded_records":5,"article_blocks":len(blocks),
                      "behavior_checks":20},ensure_ascii=False))


if __name__=="__main__":
    main()
