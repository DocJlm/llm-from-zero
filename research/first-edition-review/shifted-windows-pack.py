"""Exercise only contents of the fifth-part download; use a separate interpreter for the upstream files."""
from hashlib import sha256
from importlib import import_module
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from part17_reader_zip import HERE, ROOT, read, write, digest

existing=import_module("parts05-06-replay")


def check(upstream_python):
    record=read(HERE/"parts05-06-bundles.json")[0]
    zip_path=ROOT/record["path"]
    assert digest(zip_path)==record["sha256"]
    with TemporaryDirectory(prefix="fifth-book-") as tmp, ZipFile(zip_path) as z:
        folder=Path(tmp)/"第五编 解压"
        assert z.testzip() is None
        assert sorted(z.namelist())==sorted("text-language/"+p for p in record["members"])
        for name,h in record["members"].items():
            raw=z.read("text-language/"+name)
            assert sha256(raw).hexdigest()==h
            p=folder/name
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes(raw)
        labs,reports=existing.verify_labs(folder)
        assert [l["checks"] for l in labs]==[20,22,23]
        listings=existing.verify_listings(folder,5)
        original=existing.check_text(folder,reports)
        probe=folder/"labs/20-text-tokenization/roundtrip.py"
        def call(python,flags):
            return json.loads(subprocess.check_output([python,"-B","-X","utf8",*flags],cwd=tmp,timeout=120))
        default=call(sys.executable,["-S",str(probe)])
        assert default["upstream_source"]=="recorded_reference"
        actual=default["cases"]
        assert len(actual)==12 and all(r["lab_exact"] and r["utf8_hex"]==r["lab_decoded"].encode().hex(" ") for r in actual)
        rows={r["case"]:r for r in actual}
        assert rows["accent"]["lab_ids"]==[195,169] and rows["combining"]["lab_ids"]==[101,204,129]
        assert rows["accent"]["upstream"]==rows["combining"]["upstream"]
        assert rows["wide"]["upstream"]==rows["ascii"]["upstream"]
        assert rows["sentence"]["upstream"]==rows["spaced"]["upstream"]
        assert rows["control"]["upstream"]==dict(ids=[149,1],keep=" <|unk|>",skip=" ")
        assert rows["eos"]["upstream"]["skip"]==rows["empty"]["upstream"]["skip"]==""
        reference=read(probe.with_name("roundtrip-reference.json"))
        for src in reference["sources"]:
            path=ROOT/".references/datawhalechina/diy-llm"/src["path"]
            # The training interpreter can have its own packages; do not inject it into the tokenizer interpreter.
            env=dict(os.environ)
            env.pop("PYTHONPATH",None)
            out=subprocess.check_output([upstream_python,"-B","-X","utf8",str(probe),"--tokenizer",str(path)],
                                        cwd=tmp,env=env,timeout=120)
            checked=json.loads(out)
            assert checked["upstream_source"]=="checked_local_file" and checked["cases"]==actual
        bad=subprocess.run([sys.executable,"-B","-S",str(probe),"--tokenizer",str(probe)],capture_output=True,cwd=tmp)
        assert bad.returncode==2 and b"SHA-256" in bad.stderr
        shifted=import_module("shifted-blocks").check(folder/"labs/21-language-objectives")
        assert shifted==read(HERE/"shifted-blocks.json")
        return dict(archive_sha256=digest(zip_path),bytes=zip_path.stat().st_size,members=len(record["members"]),
                    labs=labs,listings=listings,prior_text_checks=original,roundtrips=actual,exact_source_files=reference["sources"],
                    rejected_wrong_file=True,grid_cases=shifted["grid_cases"],documents=shifted["documents"],
                    window_examples=[{k:r["result"][k] for k in ("width","keep_tail","lookback","counted_targets","incomplete_context_targets")}
                                     for r in shifted["examples"]])


if __name__=="__main__":
    data=check(sys.argv[1])
    write(HERE/"shifted-windows-pack.json",data)
    print(data["members"],data["bytes"],data["grid_cases"],len(data["roundtrips"]))
