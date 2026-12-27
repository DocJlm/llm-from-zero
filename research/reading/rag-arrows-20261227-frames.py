"""Review embedded GIF frames in sequence. The local contact sheets are discarded after the review."""
from pathlib import Path
from importlib import import_module
from xml.etree.ElementTree import fromstring
import json
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"first-edition-review"))
from part17_reader_zip import digest, read, write

SELF = Path(__file__).resolve()
CLI = import_module("kimi-sparse")
SRC = import_module("datawhale-sites-20261227")


def review(work, cli):
    fig = read(work/"rag-figures.json")
    intro = fig["observed"]["2104"]
    doc = SRC.files()["all-in-rag"]
    ref, = [f for f in doc["files"] if f["path"]==intro["path"]]
    raw = SRC.load(doc, ref)
    assert SRC.sha(raw)==intro["sha256"]
    frames = [v.split(",",1)[1] for el in fromstring(raw).iter() for v in el.attrib.values()
              if v.startswith("data:image/gif;base64,")]
    probes = [v for v in intro["images"] if v["format"]=="GIF"]
    assert len(frames)==len(probes)==3
    cfg = dict(folder=work.as_posix(), figures=[[s,p["frames"],w,h] for s,p,(w,h) in
               zip(frames,probes,[(112,112),(126,84),(100,100)],strict=True)])
    template=SELF.with_suffix(".js")
    script=work/"review-frames.js"
    script.write_text(template.read_text("utf8").replace("__CONFIG__", json.dumps(cfg)), "utf8")
    values=CLI.exercise(str(cli),script)
    assert len(values["views"])==3
    for i,(result, ref) in enumerate(zip(values["views"],probes)):
        assert result["count"]==ref["frames"]
        result["capture"]=digest(work/f"frames-{i}.png")
    fig["frames"]=dict(program=digest(SELF),browser=digest(template),views=values["views"])
    write(work/"rag-views.json",fig)
    print(values["views"])


if __name__=="__main__":
    if not __debug__: raise RuntimeError("Enable assertions")
    review(*[Path(s).resolve(strict=True) for s in sys.argv[1:]])
