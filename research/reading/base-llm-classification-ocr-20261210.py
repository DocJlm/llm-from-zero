"""Bind two figure-source observations to the fixed tutorial and check the displayed resistance equation."""
from fractions import Fraction
from hashlib import sha1, sha256
import json
from pathlib import Path
import re
import struct

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SNAPSHOT = ROOT/".references/datawhalechina/base-llm"


def check():
    manifest = json.loads((ROOT/"research/manifests/datawhalechina--base-llm.json").read_bytes())
    entries = {r["path"]:r for r in manifest["files"]}
    chapter = "docs/chapter7/01_text_classification.md"
    ocr = "docs/chapter19/01_multimodal_definition.md"
    picture = "docs/chapter19/images/19_1_3.png"
    files = {}
    for name in ("base-llm测试版.pdf",chapter,ocr,picture):
        raw = (SNAPSHOT/name).read_bytes()
        blob = sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
        assert blob == entries[name]["blob_sha"]
        files[name] = dict(bytes=len(raw),git_blob=blob,sha256=sha256(raw).hexdigest())
    text = (SNAPSHOT/chapter).read_text(encoding="utf8").splitlines()
    diagram = "\n".join(text[12:27])
    # Preserve node identities and both branch labels; punctuation may surround a node ID.
    edges = []
    for line in diagram.splitlines():
        if "-->" in line:
            left, right = line.strip().split("-->")
            label = re.search(r"--\s*(.+)$",left)
            edges.append([left[0],right.lstrip()[0],label[1].strip() if label else ""])
    assert edges == [["A","B",""],["B","C",""],["D","E",""],["E","F",""],
                     ["F","G","是/Yes"],["F","D","否/No"],["G","D",""],["C","D",""]]
    assert "subset='test'" in text[58] and "test_dataset_raw.data" in text[267]
    assert "val_accuracy > self.best_accuracy" in text[433] and "state_dict()" in text[436]
    assert "images/19_1_3.png" in (SNAPSHOT/ocr).read_text(encoding="utf8").splitlines()[127]
    raw = (SNAPSHOT/picture).read_bytes()
    assert raw[:8] == b"\x89PNG\r\n\x1a\n"
    size = struct.unpack(">II",raw[16:24])
    assert size == (1413,649)
    examples = []
    for k in (1,3):
        r1 = r2 = Fraction(1)
        r3 = 3*r2+3*r1/Fraction(k*k)
        opened = r1+k*k*(r2+r3)
        closed = 4*(r1+k*k*r2)
        assert opened == closed
        examples.append(dict(k=k,r1=str(r1),r2=str(r2),r3=str(r3),common=str(closed)))
    return dict(repository=manifest["repository"],commit=manifest["commit"],files=files,
                graph=dict(physical_page=216,printed_page=215,source_lines=[13,27],edges=edges),
                ocr=dict(physical_page=531,printed_page=530,pixels=size,source_lines=[125,130],
                         handwritten_full_transcription=False,equation_examples=examples),
                new_tutorials=0)


if __name__ == "__main__":
    result = check()
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
    print(len(result["graph"]["edges"]),result["ocr"]["pixels"],result["ocr"]["equation_examples"])
