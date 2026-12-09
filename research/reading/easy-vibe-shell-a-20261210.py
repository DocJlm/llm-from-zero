"""Exercise the book's argument parsing using Windows native shells and Git Bash."""
from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib
import json
import os
import re
import shutil
import sys
import subprocess

ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/"docs/zh-cn/course/02-computer-python/command-line-and-config.md"
BASE=ROOT/".references/datawhalechina/easy-vibe"


def read_file(path,sha):
    raw=(BASE/path).read_bytes()
    assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==sha
    lines=raw.decode("utf8").splitlines()
    return dict(path=path,blob=sha,lines=len(lines),headings=[n for n,s in enumerate(lines,1) if s.startswith("## ")],
                widgets=re.findall(r"^<(\w+) */>",raw.decode("utf8"),re.M),
                controls=[i for i,s in enumerate(lines,1) if "SIGINT" in s or "SIGTSTP" in s])


def texts():
    man=json.loads((ROOT/"research/manifests/datawhalechina--easy-vibe.json").read_bytes())
    blobs={r["path"]:r["blob_sha"] for r in man["files"]}
    records=[json.loads(s) for s in Path(__file__).with_suffix(".jsonl").read_text("utf8").splitlines()]
    origin=json.loads((ROOT/"research/reading/easy-vibe-root-04.jsonl").read_text("utf-8-sig").splitlines()[6])
    assert origin["status"]=="full_text_read" and origin["commit"]==man["commit"]
    canon=read_file(origin["path"],blobs[origin["path"]])
    docs=[]
    for row in records:
        assert row["canonical_path"]==canon["path"] and row["canonical_blob_sha"]==canon["blob"]
        assert row["commit"]==man["commit"] and row["blob_sha"]==blobs[row["path"]]
        doc=read_file(row["path"],row["blob_sha"])
        assert doc["widgets"]==canon["widgets"] and len(doc["headings"])==12 and len(doc["controls"])==2
        docs.append(doc)
    return [canon,*docs]


def arguments():
    source=SOURCE.read_text("utf8")
    code=re.findall(r"^```python\n(.*?)^```",source,re.M|re.S)[0]
    assert 'parser.add_argument("--learner"' in code
    results=[]
    with TemporaryDirectory(prefix="带 空格 ") as tmp:
        work=Path(tmp)
        (work/"options_demo.py").write_text(code,"utf8")
        show_code=re.findall(r"^```python\n(.*?)^```",source,re.M|re.S)[1]
        assert "print(sys.argv[1:])" in show_code
        (work/"show_args.py").write_text(show_code,"utf8")
        env=dict(os.environ,PYTHONUTF8="1",PYTHONIOENCODING="utf8")
        env["PATH"]=str(Path(sys.executable).parent)+os.pathsep+env["PATH"]
        for shell in ["powershell.exe","pwsh.exe","bash.exe"]:
            bash=shell=="bash.exe"
            binary=Path(os.environ["ProgramFiles"])/"Git/bin/bash.exe" if bash else shutil.which(shell)
            assert binary,shell
            def run(command):
                opts=([binary,"--noprofile","--norc","-c",command] if bash else
                      [binary,"-NoProfile","-NonInteractive","-Command",
                       "[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)\n"+command+"\nexit $LASTEXITCODE"])
                return subprocess.run(opts,cwd=work,capture_output=True,text=True,encoding="utf8",env=env,timeout=60)
            ver=run("echo $BASH_VERSION" if bash else "$PSVersionTable.PSVersion.ToString()")
            assert ver.returncode==0,ver
            for quoted in [True,False]:
                params=' --learner "小林 同学"' if quoted else ' --learner 小林 同学'
                show=run("python -X utf8 show_args.py"+params)
                cmd="python -X utf8 options_demo.py"+params
                result=run(cmd)
                expect=["--learner","小林 同学"] if quoted else ["--learner","小林","同学"]
                assert show.returncode==0 and show.stdout.strip()==str(expect),show
                if quoted:
                    assert result.returncode==0 and "小林 同学" in result.stdout and not result.stderr,result
                else:
                    assert result.returncode==2 and "同学" in result.stderr and not result.stdout,result
                results.append(dict(shell=shell,version=ver.stdout.strip(),command=cmd,
                                    argv=show.stdout.strip(),exit=result.returncode,
                                    stdout=result.stdout,stderr=result.stderr))
    return dict(page=SOURCE.relative_to(ROOT).as_posix(),page_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
                code_sha256=hashlib.sha256(code.encode()).hexdigest(),python=sys.version.split()[0],cases=results)


if __name__=="__main__":
    assert __debug__
    report=dict(texts=texts(),arguments=arguments(),scope="只测试 Windows 上的三个 shell 和教材示例，未运行上游模拟器、删除示例、信号测试、macOS 或 Linux。")
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode())
    print([(c['shell'],c['version'],c['exit']) for c in report['arguments']['cases']])
