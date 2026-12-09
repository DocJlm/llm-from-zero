"""Repeat the existing five-article reflow test without overwriting earlier measurements."""
from importlib import import_module
from pathlib import Path
import sys
from part17_reader_zip import ROOT,HERE,digest,read,write

reader=import_module("reading-position")


if __name__=="__main__":
    assert __debug__
    build=read(HERE/"reading-address-build.json")
    old=read(HERE/"reading-position-after.json")
    assert build["exit"]==0 and old["script"]==digest(reader.JS)
    run=reader.run(sys.argv[1],"address")
    rows=run["checks"]
    for first,now in zip(old["checks"],rows,strict=True):
        assert first["slug"]==now["slug"] and first["index"]==now["index"]
        assert first["before"]["excerpt"]==now["before"]["excerpt"]
        assert first["before"]["width"]==now["before"]["width"]
        assert first["after"]["width"]==now["after"]["width"]
        assert now["before"]["visible"] and now["before"]["heading"]==now["before"]["at"]
        assert now["ok"] and now["delta"]<=2,now
    result=dict(commit=build["commit"],script=digest(reader.JS),runner=digest(Path(reader.__file__)),
                max_delta=max(r["delta"] for r in rows),**run)
    write(Path(__file__).with_suffix(".json"),result)
    print(len(rows),result["max_delta"],run["shots"])
