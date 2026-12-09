"""Compare full paragraph text within an isolated session; store only an excerpt and geometry."""
from importlib import import_module
from pathlib import Path
import sys
from part17_reader_zip import HERE,read,write,digest

address=import_module("reading-address")
if __name__=="__main__":
    assert __debug__
    result=address.run(sys.argv[1],"after",script=Path(__file__).with_suffix(".js"))
    old=read(HERE/"reading-address-after.json")
    assert old["commit"]==result["commit"] and old["pages"]==result["pages"]
    assert len(result["cases"])==14
    for r,b in zip(result["cases"],old["cases"],strict=True):
        assert all(r[k]==b[k] for k in ("width","slug","suffix"))
        assert r["excerpt"]==b["before"]["excerpt"] and r["heading"]==b["stored"][0]["heading"]
        assert [c["entry"] for c in r["checks"]]==["recent","direct"]
        assert all(c["sameText"] and c["delta"]<=2 for c in r["checks"])
    result["driver"]=digest(Path(__file__))
    result["original"]=digest(HERE/"reading-address-after.json")
    result["max_delta"]=max(c["delta"] for r in result["cases"] for c in r["checks"])
    write(Path(__file__).with_suffix(".json"),result)
    print(len(result["cases"]),result["max_delta"])
