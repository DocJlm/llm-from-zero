"""Original room-number exercise. Freeze source order, answer key and all six requests per question."""
from hashlib import sha256
from pathlib import Path
import json
import random
import re

HERE = Path(__file__).resolve().parent
CARDS = HERE/"cards.json"
RULES = HERE/"rules.json"
CODES = ("00", "10", "01", "11", "X0", "X1")
SPLITS = ("development", "confirmation")


def encoded(data):
    return (json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2)+"\n").encode("utf8")


def digest(data):
    return sha256(data).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def save(path, data):
    with path.open("xb") as f:
        f.write(encoded(data))


def score(text, key, cite, condition, delivered):
    lines = [s.strip() for s in text.strip().splitlines()]
    first = lines[0] if lines else ""
    y = bool(delivered and first == key)
    format_ok = bool(delivered and re.fullmatch("[0-9]{3}",first))
    evidence = len(lines)==2 and lines[1]==str(cite) if condition[1]=="1" else len(lines)==1
    return dict(first_line=first, valid_code=format_ok, success=int(y),
                full=int(y and evidence), mentions=int(delivered and bool(re.search(
                    r"(?<![0-9])"+re.escape(key)+r"(?![0-9])",text))))


def build():
    rules, cards = read(RULES), read(CARDS)
    wording = rules["prompt"]
    seq = random.Random(rules["random_order_seed"])
    parents, questions = set(), set()
    cases = []
    for split in SPLITS:
        for source in cards[split]:
            parent = source["parent"]
            assert parent not in parents
            parents.add(parent)
            records = source["records"]
            assert len(records)==4 and len({tuple(row[:3]) for row in records})==4
            assert len({r[0] for r in records})==1 and all(r[0]!="Z" for r in records)
            numbers = [n for row in records for n in row[3:]]
            assert len(set(numbers))==8 and all(re.fullmatch("[0-9]{3}",v) for v in numbers)
            for q, index, field in source["questions"]:
                assert q not in questions and index in (1,2)
                questions.add(q)
                school,day,course,room,box = records[index-1]
                key = {"教室号":room,"材料柜号":box}[field]
                question = f"{school}校区{day}的{course}课，{field}是多少？"
                order = list(CODES)
                seq.shuffle(order)
                for cell in order:
                    passages = []
                    for j,r in enumerate(records[:2 if cell[0]=="0" else 4]):
                        campus = "Z" if cell[0]=="X" and j>=2 else r[0]
                        passages.append(f"[{j+1}] {campus}校区 | "+" | ".join(r[1:]))
                    user = "\n".join([wording["header"], *passages, question, wording["common"], wording[cell[1]]])
                    rendered = "<|im_start|>user\n"+user+"<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
                    assert user.count(key)==1 and key in passages[index-1]
                    cases.append(dict(id=q+"-"+cell, split=split, position=len(cases)+1, parent=parent,
                                      question=q, cell=cell, target=key, cite=index, passages=passages,
                                      user=user, prompt=rendered, prompt_sha256=digest(rendered.encode())))
    assert [sum(c["split"]==s for c in cases) for s in SPLITS] == [12,72]
    assert len(parents)==7 and len(questions)==14
    return cases


def controls():
    rows = []
    for label,text,expected in [
        ("identity-A","613\n1",(1,1)), ("identity-B","613\n1",(1,1)),
        ("one-digit","614\n1",(0,0)), ("wrong-citation","613\n2",(1,0)),
        ("explanation","答：613\n1",(0,0)), ("wide-digits","６１３\n1",(0,0)),
        ("empty","",(0,0)), ("truncated","613\n1",(0,0))]:
        result=score(text,"613",1,"01",label!="truncated")
        assert (result["success"],result["full"])==expected
        rows.append(dict(label=label,text=text,grade=result))
    assert rows[0]["grade"]==rows[1]["grade"]
    return rows
