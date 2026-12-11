"""Repeat the two earlier numerical experiments in their original Python environments."""
from importlib import import_module
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from part17_reader_zip import ROOT,HERE,digest,read,write

if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    key=sys.argv[1]
    if key=="lab72":
        fn=import_module("lab72-cross-runtime")
        saved=HERE/"lab72-cross-runtime-20261211.json"
        with TemporaryDirectory() as tmp:
            got=fn.run(Path(tmp)/"check")
        assert got==read(saved)
        scope=dict(rank_cases=len(got["cases"]),parameters=54,files=len(got["local_file_sha256"]))
    elif key=="picotron":
        sys.path.insert(0,str(ROOT/"research/reading"))
        fn=import_module("picotron-buckets-20261211")
        saved=Path(fn.__file__).with_suffix(".json")
        got=fn.run()
        assert got==read(saved)
        scope=dict(configurations=len(got["rows"]),parameters=12)
    else:
        raise ValueError(key)
    evidence=dict(source=digest(Path(fn.__file__)),record=digest(saved),equal=True,scope=scope,
                  torch=got["torch"],python=got["python"])
    write(HERE/("rank-shares-"+key+".json"),evidence)
    print(evidence)
