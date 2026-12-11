"""Match the 101 fixed topic figures to inspected originals and local renders."""
from collections import Counter
from hashlib import sha1, sha256
from pathlib import Path
import json
from xml.etree import ElementTree

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CACHE = ROOT/".references"
PREFIX = "docs/public/topic_discussion/"
MANIFEST = ROOT/"research/manifests/datawhalechina--llm-algo-leetcode.json"
GALLERY = HERE/"algo-topic-gallery-20261211.md"
PREVIOUS = {
    "operator-backprop": ("figures", "edition-figures", "systems-figures"),
    "parallel-figures": ("figures", "edition-figures", "systems-figures"),
    "alignment": ("figures", "alignment-figures", "alignment"),
    "sft": ("inputs.images", "sft-figures", "sft"),
    "quant": ("images", "quant-figures", "quant"),
    "compiler": ("figures", "compiler-figures", "compiler")
}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def run():
    m = json.loads(MANIFEST.read_bytes())
    files = {f["path"]:f["blob_sha"] for f in m["files"] if f["path"].startswith(PREFIX) and f["path"].endswith(".svg")}
    assert len(files) == len(set(files.values())) == 101
    index = {}
    def register(r, folder, note, receipt=None):
        name = r["path"]
        assert name not in index and files[name] == r["blob"]
        local = folder/Path(name).name
        raw = local.read_bytes()
        assert sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest() == files[name]
        assert len(raw) == r["bytes"] and digest(local) == r["sha256"]
        image = local.with_suffix(".png")
        signature = r.get("render_sha256") or r["rendered_sha256"]
        assert digest(image) == signature
        width = int.from_bytes(image.read_bytes()[16:20],"big")
        height = int.from_bytes(image.read_bytes()[20:24],"big")
        assert [width,height] == r.get("rendered_size", r.get("preview"))
        entry = dict(blob=r["blob"],sha256=r["sha256"],preview_sha256=signature,dimensions=[width,height],
                     url=r["url"],notes=note.name,notes_sha256=digest(note))
        if receipt:
            entry.update(receipt=receipt.name,receipt_sha256=digest(receipt))
        else:
            labels = ["".join(t.itertext()) for t in ElementTree.fromstring(raw).iter() if t.tag.endswith("}text")]
            assert len(labels)==r["labels"] and sha256("\n".join(labels).encode()).hexdigest()==r["text_sha256"]
            found = [(i,s) for i,s in enumerate(note.read_text("utf8").splitlines(),1)
                     if s.startswith(("| "+local.stem+" | ", "- \x60"+local.stem+"\x60 "))]
            assert len(found)==1 and len(found[0][1])>len(local.stem)+20, name
            entry.update(note_line=found[0][0],text_sha256=r["text_sha256"],texts=len(labels),
                         beyond_canvas_zero_based=r["beyond"])
        index[name]=entry
    for prefix,(path,cache,article) in PREVIOUS.items():
        receipt=HERE/f"algo-{prefix}-20261211.json"
        rows=json.loads(receipt.read_bytes())
        for key in path.split("."):
            rows=rows[key]
        for r in rows:
            if r["path"].startswith(PREFIX):
                register(r,CACHE/f"algo-{cache}-20261211",HERE/f"algo-{article}-20261211.md",receipt)
    assert len(index)==45
    for group in ["models","profiling","memory","inference"]:
        folder=CACHE/"algo-topic-gallery-20261211"/group
        for r in json.loads((folder/"observed.json").read_bytes()):
            register(r,folder,GALLERY)
    assert set(index)==set(files)
    outside=sum(len(r.get("beyond_canvas_zero_based",[])) for r in index.values())
    assert outside==3
    return dict(commit=m["commit"],repository=m["repository"],manifest_sha256=digest(MANIFEST),
                prefix=PREFIX,svg=len(files),prior=45,current=56,canvas_overflows_in_current=outside,
                current_renderer_sha256=digest(HERE/"algo-topic-gallery-20261211.py"),
                groups=dict(sorted(Counter(Path(k).parent.name for k in files).items())),
                scope="Only SVG files below the pinned path. Original and preview byte identity. "
                      "56 new visual notes. ViewBox geometry cannot certify text legibility or correctness.",
                figures=dict(sorted(index.items())))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    report=run()
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(report,indent=2)+"\n").encode())
    print(report["groups"],report["svg"])
