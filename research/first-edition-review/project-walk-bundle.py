"""Bundle a fixed offline project workbook and verify it from a fresh directory."""
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from part17_reader_zip import ROOT,HERE,read,write,digest
from part16_reader_archive import pack

study=import_module("project-walk-extract")
PUBLIC=ROOT/"docs/public/labs/project-walk"
ARCHIVE=PUBLIC/"project-walk.zip"
MEMBERS=HERE/"project-walk-bundle.json"
PROOF=HERE/"project-walk-guard.json"
MANUAL=study.CODE/"README.md"
START="""四个综合项目的复算练习
解压以后从看到 labs 文件夹的位置打开终端。
先读 labs/124-research-reporting/project-walk/README.md。
使用普通模式的 Python 3.12 或较新版本，只需要标准库。
python -B -X utf8 labs/124-research-reporting/project-walk/walk.py --part review

将末尾 review 换成 steps、groups、coverage 可看其他三项作业。
每次均会核对保存的 1120 份 CPU 答卷，没有模型推理或训练。
hypothetical 为 true 的结果使用作者手写替换，不能计入模型实测。
"""


def verify(archive):
    record=read(MEMBERS)
    assert digest(archive)==digest(ARCHIVE)==record["sha256"]
    replay=read(study.RECORD)
    assert digest(study.SCRIPT)==replay["program"] and digest(study.DATA)==replay["view"]
    assert digest(Path(study.__file__))==replay["extractor"]
    with TemporaryDirectory() as folder:
        temp=Path(folder).resolve()
        with ZipFile(archive) as z:
            assert z.testzip() is None and len(z.namelist())==len(record["members"])
            for name,h in record["members"].items():
                assert temp in (temp/"project-walk"/name).resolve().parents
                assert sha256(z.read("project-walk/"+name)).hexdigest()==h
                assert name=="START.txt" or digest(ROOT/name)==h
            z.extractall(temp)
        root=temp/"project-walk"
        reader=study.SCRIPT.relative_to(ROOT)
        def run(*args,refuse=False):
            p=subprocess.run([sys.executable,"-I","-S","-B","-X","utf8",*args],capture_output=True,cwd=root)
            if refuse:
                assert p.returncode!=0 and (b"AssertionError" in p.stderr or b"Do not disable assertions" in p.stderr)
            else:
                assert p.returncode==0,p.stderr[-270:]
            return p.stdout
        results=replay["results"]
        assert json.loads(run(reader,"--part","all"))==results
        for name,data in results.items():
            assert json.loads(run(reader,"--part",name))==data
        assert json.loads(run(reader))==results["review"]
        sample=MANUAL.read_text("utf8").split("~~~python\n")[1].split("~~~")[0]
        assert b"eos {'outcome': 'format_error'" in run("-c",sample)
        run("-O",reader,refuse=True)
        declined=[]
        for file in [study.TASK,*(study.CODE/(k+".json") for k in ("attempts","checks","coverage"))]:
            path=root/file.relative_to(ROOT)
            raw=path.read_bytes()
            path.write_bytes(raw+b" ")
            run(reader,refuse=True)
            path.write_bytes(raw)
            declined.append(file.name)
        assert json.loads(run(reader,"--part","all"))==results
        return dict(archive=digest(archive),members=len(record["members"]),choices=list(results),declined=declined,
                    rejected_optimized=True,one_example=True,verifier=digest(Path(__file__)))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    study.extract()
    paths=[ROOT/"LICENSE.md",ROOT/"THIRD_PARTY_NOTICES.md",study.TASK,study.SCRIPT,MANUAL]
    paths.extend(study.CODE/(s+".json") for s in ("attempts","checks","coverage","sources"))
    pack("project-walk",ARCHIVE,paths,START,MEMBERS)
    (PUBLIC/"SHA256SUMS.txt").write_bytes((digest(ARCHIVE)+"  "+ARCHIVE.name+"\n").encode())
    checked=verify(ARCHIVE)
    write(PROOF,checked)
    print(checked)
