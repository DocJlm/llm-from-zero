"""Use the verified first homework verbatim in an isolated interpreter and inspect its environment exports."""
import ast
from hashlib import sha1,sha256
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

import yaml

ROOT=Path(__file__).resolve().parents[2]
MANIFEST=ROOT/"research/manifests/datawhalechina--learn-python-the-smart-way-v2.json"
PREFIX="homework/chapter_0-Install/"


def check():
    m=json.loads(MANIFEST.read_bytes())
    files={f["path"]:f for f in m["files"]}
    evidence={}
    def read(name):
        path=PREFIX+name
        b=(ROOT/".references"/m["repository"]/path).read_bytes()
        assert len(b)==files[path]["bytes"] and sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()==files[path]["blob_sha"]
        enc="utf-16" if b.startswith(b"\xff\xfe") else "utf-8-sig"
        text=b.decode(enc)
        evidence[path]=dict(blob=files[path]["blob_sha"],bytes=len(b),sha256=sha256(b).hexdigest(),
                            encoding="UTF-16LE BOM" if enc=="utf-16" else "UTF-8",lines=len(text.splitlines()))
        return text
    homework=read("hw0_info.md")
    code,=re.findall(r"```python\s*\n(.*?)\n```",homework,re.S)
    assert ast.dump(ast.parse(code))==ast.dump(ast.parse("import this"))
    env=yaml.safe_load(read("p2s.yaml"))
    packages=env["dependencies"]
    pins=dict(line.split("==",1) for line in read("requirements.txt").splitlines())
    selected={name:next(row for row in packages if row.startswith(name+"=")) for name in ("python","pywin32","pywinpty","vc")}
    assert len(packages)==136 and len(pins)==101 and pins["pywin32"]=="302"
    with TemporaryDirectory() as folder:
        task=Path(folder)/"hw0.py"
        task.write_text(code,encoding="utf8")
        result=subprocess.run([sys.executable,"-I","-S","-B",str(task)],cwd=folder,text=True,
                              capture_output=True,check=True)
    lines=result.stdout.splitlines()
    assert lines[0]=="The Zen of Python, by Tim Peters" and len(lines)==21 and not result.stderr
    return dict(repository=m["repository"],commit=m["commit"],files=evidence,conda_packages=len(packages),
                conda_channels=len(env["channels"]),pip_pins=len(pins),selected_conda=selected,
                python=sys.version.split()[0],isolated=True,site_enabled=False,
                printed_lines=len(lines),output_sha256=sha256(("\n".join(lines)+"\n").encode()).hexdigest(),
                scope="原九行作业的唯一 import 代码；未安装导出的环境、提交翻译或在其他系统重跑。")


if __name__=="__main__":
    assert __debug__
    print(json.dumps(check(),ensure_ascii=False,indent=2))
