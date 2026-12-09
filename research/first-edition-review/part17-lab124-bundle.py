"""Build the claim exercise without upstream assets. Compare both entry points on actual inputs."""
from importlib import import_module
from pathlib import Path
import json
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from part17_reader_zip import ROOT,HERE,read,digest,write
from part16_reader_archive import pack

AUDIT=import_module("part17-lab124-audit")
LAB=AUDIT.LAB
DEST=ROOT/"docs/public/labs/claim-edits/claim-edits.zip"
DATA=ROOT/"docs/.vitepress/theme/data/claim-edits.json"
INDEX=HERE/"part17-lab124-bundle.json"
CHECK=HERE/"part17-lab124-audit.json"
START="""第 1710 节 · 只改句子，检查结果会变吗？

解压后进入能看见 labs 的目录。先读 labs/124-research-reporting/CLAIM_EDITS.md。
Python 3.10 或以上版本，只用标准库，以下两条命令依次运行，要求输出位置尚不存在。

python -B -X utf8 labs/124-research-reporting/compare_claims.py --out my-edits
python -B -X utf8 labs/124-research-reporting/check_claims.py --cases my-edits/fix_both/input.json --out my-check

包含原报告检查器与原题、九份计算来源、七份历史文档和作者讲评。本次另加整份题目预检和对照程序。不必下载其他包，报告引用的原项目训练环境不在本包里。旧版 PUBLIC-RESEARCH-v1.md 漏列 LoRA 适配器本身的 4A，完整常驻数组应计 4P+16A。本次未改旧记录。
本书原创内容与第三方边界见 LICENSE.md、THIRD_PARTY_NOTICES.md。报告说明参考 Model Cards https://arxiv.org/abs/1810.03993v2 和 Datasheets https://arxiv.org/abs/1803.09010v8 的指定段落，原文未随包分发。
"""


def run_archive(file):
    index=read(INDEX)
    assert digest(file)==index["sha256"]
    with TemporaryDirectory() as td,ZipFile(file) as z:
        dst=Path(td).resolve()
        assert sorted(z.namelist())==sorted("claim-edits/"+k for k in index["members"]) and z.testzip() is None
        for name,h in index["members"].items():
            path=(dst/name).resolve()
            assert path.is_relative_to(dst)
            path.parent.mkdir(exist_ok=True,parents=True)
            path.write_bytes(z.read("claim-edits/"+name))
            assert digest(path)==h
        lab=dst/LAB
        subprocess.run(AUDIT.PY+[LAB/"compare_claims.py","--out","my-edits"],cwd=dst,
                       capture_output=True,check=True,timeout=90)
        out=dst/"my-edits"
        cases=read(out/"comparison.json")
        assert cases==read(CHECK)["variations"]["examples"]==read(DATA)
        def call(src,target):
            return subprocess.run(AUDIT.PY+[LAB/"check_claims.py","--cases",src,"--out",target],
                                  cwd=dst,capture_output=True,timeout=30)
        for item in cases:
            key=item["example"]
            src=Path("my-edits")/key/"input.json"
            target=dst/("my-check" if key=="fix_both" else "checked-"+key)
            run=call(src,target)
            assert not run.returncode,run.stderr
            assert read(target/"report.json")==read(out/key/"result/report.json")
            assert digest(target/"claims-input.json")==item["cases_sha256"]
            assert digest(target/"check_claims.py")==digest(lab/"check_claims.py")
        raw=(lab/"claims-v1.json").read_bytes()
        before={f.name:digest(f) for f in (dst/"my-check").iterdir()}
        assert call(lab/"claims-v1.json","my-check").returncode==2
        assert before=={f.name:digest(f) for f in (dst/"my-check").iterdir()}
        bad={"duplicate_key":raw.replace(b"{",b'{"schema":2,',1)}
        for i,value in enumerate((b"Infinity",b"-Infinity",b"NaN",b"1e9999",b"-1e9999",b"1"*400)):
            bad["invalid_number_"+str(i)]=raw.replace(b"{",b'{"extra":[{"n":'+value+b'}],',1)
        for key,v in [("missing_list",None),("empty_text",""),("duplicate_id","C02"),("malformed_probe",["a"])]:
            doc=json.loads(raw)
            field={"missing_list":"probes","empty_text":"text","duplicate_id":"id","malformed_probe":"probes"}[key]
            doc["claims"][0][field]=v
            bad[key]=json.dumps(doc).encode()
        for key,payload in bad.items():
            path=dst/(key+".json")
            path.write_bytes(payload)
            target=dst/key
            proc=call(path,target)
            assert proc.returncode==2 and not target.exists() and b"Traceback" not in proc.stderr,key
        return dict(comparisons=len(cases),same_reports=13,preflight_rejections=len(bad),
                    existing_directory_unchanged=True,runner=digest(Path(__file__)),archive=digest(file))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    proof=read(CHECK)
    assert proof["audit"]==digest(Path(AUDIT.__file__))
    assert proof["variations"]["exercise"]==digest(ROOT/LAB/"compare_claims.py")
    assert digest(AUDIT.ARCHIVE)==AUDIT.EXPECTED
    write(DATA,proof["variations"]["examples"])
    files=[ROOT/"LICENSE.md",ROOT/"THIRD_PARTY_NOTICES.md"]
    files+=[ROOT/LAB/n for n in ("claims-v1.json","source-lock-v1.json","companion-lock-v1.json","reporting_v1.py",
                                "AUTHOR-REVIEW-V1.md","CLAIM_EDITS.md","compare_claims.py","check_claims.py")]
    for lock in ("source-lock-v1.json","companion-lock-v1.json"):
        for r in read(ROOT/LAB/lock)["files"]:
            f=ROOT/LAB/r["path"]
            assert digest(f)==r["sha256"]
            files.append(f)
    with ZipFile(AUDIT.ARCHIVE) as z:
        for f in files:
            if f.name not in ("compare_claims.py","check_claims.py","CLAIM_EDITS.md"):
                assert f.read_bytes()==z.read(f.relative_to(ROOT).as_posix())
    pack("claim-edits",DEST,files,START,INDEX)
    (DEST.parent/"SHA256SUMS.txt").write_bytes((digest(DEST)+"  "+DEST.name+"\n").encode())
    record=run_archive(DEST)
    print(record)
    write(HERE/"part17-lab124-preflight.json",record)
