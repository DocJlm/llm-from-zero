"""Pack and verify an offline replay for the adapter handoff experiment."""
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json
import subprocess
import sys

from part16_reader_archive import pack
from part17_reader_zip import ROOT,HERE,read,write,digest

NAME="adapter-reload"
LAB=Path("labs/117-replication-target")
SRC=LAB/NAME
ARCHIVE=ROOT/"docs/public/labs"/NAME/(NAME+".zip")
MANIFEST=HERE/(NAME+"-bundle.json")
PROOF=HERE/(NAME+"-guard.json")
INTRO="""保存与读回　Lab115 至 Lab117
先打开 labs/117-replication-target/adapter-reload/README.md。
从能看见 labs 的目录运行以下命令，只需要 Python 3.12 或更新版本的标准库。
python -B -X utf8 labs/117-replication-target/adapter-reload/replay.py
默认示例的 matches 为 false，表示成功重现了预定检查中的不一致。
此包不含上游代码、模型权重或训练环境。可选的另行采集命令及来源在说明末尾。
"""


def verify(archive):
    expected=read(MANIFEST)
    assert digest(archive)==expected["sha256"]==digest(ARCHIVE)
    with TemporaryDirectory() as tmp:
        target=Path(tmp).resolve()/"新目录 含空格"
        with ZipFile(archive) as z:
            assert len(expected["members"])==len(z.namelist()) and z.testzip() is None
            for key,hashcode in expected["members"].items():
                assert target in (target/NAME/key).resolve().parents
                assert sha256(z.read(NAME+"/"+key)).hexdigest()==hashcode
                assert key=="START.txt" or digest(ROOT/key)==hashcode
            z.extractall(target)
        work=target/NAME
        def invoke(*args,ok=True):
            p=subprocess.run([sys.executable,"-B","-X","utf8",*args],cwd=work,capture_output=True)
            if ok:
                assert p.returncode==0,p.stderr[-260:]
                return json.loads(p.stdout)
            assert p.returncode and (b"AssertionError" in p.stderr or b"Enable assertions" in p.stderr)
        script=SRC/"replay.py"
        cases=[([],False,15),(["--mode","train"],True,10),(["--disable-merge"],True,10),
               (["--path","adapter"],True,10),(["--path","wrong"],False,13),(["--path","dense"],True,10),
               (["--fixture","zero"],True,5),(["--fixture","challenge","--transposed","--float32"],False,None)]
        examples=[]
        for args,ok,last in cases:
            output=invoke(script,*args)
            selected=output["selected"]
            assert selected["matches"] is ok
            if last is not None:
                assert selected["initial"][-1]==[last]
            else:
                assert selected["passes"]==[[True,True,False]]*5
            assert output["all_counts"]["observations"]==960
            examples.append(dict(args=args,passes=ok,last=selected["initial"][-1]))
        invoke("-O",script,ok=False)
        changes=[SRC/"plan.json",SRC/"results.json",SRC/"collect.py",LAB/"probe-null-direction.json"]
        for name in changes:
            file=work/name
            raw=file.read_bytes()
            file.write_bytes(raw+b" ")
            invoke(script,ok=False)
            file.write_bytes(raw)
        altered=read(work/SRC/"results.json")
        altered["groups"][3]["runs"]["full"]["observations"][0]["output"][3][0]=10
        write(work/"modified.json",altered)
        invoke(script,"--report","modified.json",ok=False)
        assert invoke(script)["selected"]["initial"][-1]==[15]
        return dict(archive=digest(archive),members=len(expected["members"]),examples=examples,
                    rejected=[p.name for p in changes]+["-O","edited observation"],checker=digest(Path(__file__)))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    files=[ROOT/p for p in (Path("LICENSE.md"),Path("THIRD_PARTY_NOTICES.md"),LAB/"probe-null-direction.json")]
    files += [ROOT/SRC/p for p in ("README.md","plan.json","collect.py","replay.py","results.json","results.sha256")]
    pack(NAME,ARCHIVE,files,INTRO,MANIFEST)
    (ARCHIVE.parent/"SHA256SUMS.txt").write_bytes((digest(ARCHIVE)+"  "+ARCHIVE.name+"\n").encode())
    proof=verify(ARCHIVE)
    write(PROOF,proof)
    print(len(proof["examples"]),len(proof["rejected"]))
