"""Hold back the flow example chunk during a return from the reading list."""
from importlib import import_module
from pathlib import Path
import sys
from part17_reader_zip import write

address=import_module("reading-address")
if __name__=="__main__":
    assert __debug__
    run=address.run(sys.argv[1],"after",script=Path(__file__).with_suffix('.js'))
    a,b,c=(run[k] for k in ("initial","held","final"))
    print(a,b,c,run["requests"])
    assert run["requests"] and (a["labs"],b["labs"],c["labs"])==(6,0,6)
    assert a["ordinal"]==b["ordinal"]==c["ordinal"] and a["excerpt"]==b["excerpt"]==c["excerpt"]
    assert b["index"]!=a["index"]==c["index"] and b["previousIndexText"]!=a["excerpt"]
    assert abs(a["top"]-c["top"])<=2 and c["previousIndexText"]==a["excerpt"]
    write(Path(__file__).with_suffix(".json"),run)
