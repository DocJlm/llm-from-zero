"""Audit the actual pre-generation scorer cases and the later copied-table check."""
from itertools import product
from pathlib import Path
import sys

from part17_reader_zip import HERE, ROOT, digest, read, write

LAB = ROOT/"labs/119-failure-evidence/output-budget"
sys.path.insert(0,str(LAB))
import study
from inspect_pairs import inspect


def audit():
    rows, _ = inspect()
    plan = read(study.DEFAULT_OUTPUT/"freeze.json")
    controls = plan["controls"]
    assert controls == study.protocol.controls()
    assert all("[1]" not in case["text"] for case in controls)
    # Synthesise scorer inputs only. Real response files stay byte-for-byte intact.
    cases = []
    for row in rows:
        key, cite = row["target"], str(row["cite"])
        wrong = str((int(key)+1) % 1000).zfill(3)
        other = "2" if cite=="1" else "1"
        versions = [("exact", key+"\n"+cite, 1, 1),
                    ("wrong target", wrong+"\n"+cite, 0, 0),
                    ("wrong row", key+"\n"+other, 1, 0),
                    ("whole table", "\n".join(row["rows"]), 0, 0),
                    ("table then answer", "\n".join(row["rows"]+[key,cite]), 0, 0),
                    ("answer then table", "\n".join([key,cite,*row["rows"]]), 1, 0),
                    ("blank middle", key+"\n\n"+cite, 1, 0),
                    ("outer whitespace", " \n"+key+"  \n"+cite+" \n", 1, 1)]
        for (variant, text, first, full), delivered in product(versions,(True,False)):
            got = study.protocol.score(text, key, row["cite"], "11", delivered)
            assert (got["success"],got["full"]) == (int(delivered and first),int(delivered and full))
            cases.append([row["id"],variant,delivered,got["success"],got["full"]])
    return dict(freeze=study.engine.sha(study.DEFAULT_OUTPUT/"freeze.json"), checker=digest(Path(__file__)),
                scorer=plan["inputs"]["protocol.py"], frozen_labels=[c["label"] for c in controls],
                planned_copy_example_present_before_generation=False, after_generation=len(cases),
                question_count=len(rows), correctly_rejected_copied_tables=sum(
                    variant=="whole table" and delivered and full==0 for _,variant,delivered,_,full in cases),
                grade_pairs={f"{first},{full}":sum(c[3:]==[first,full] for c in cases)
                             for first,full in [(0,0),(1,0),(1,1)]})


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    result = audit()
    output = HERE/"room-budgets-scorer.json"
    if sys.argv[1:]==["--write"]:
        write(output,result)
    else:
        assert not sys.argv[1:] and read(output)==result
    print(result)
