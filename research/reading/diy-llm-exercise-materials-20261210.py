"""Check the fixed assignment inputs, their configuration arithmetic and the submission script branch."""
import ast
from hashlib import sha1, sha256
import json
from pathlib import Path
import re
import shutil
import subprocess
import tomllib

ROOT = Path(__file__).resolve().parents[2]
manifest = json.loads((ROOT / "research/manifests/datawhalechina--diy-llm.json").read_bytes())
FILES = {r["path"]:r for r in manifest["files"]}
BASE = ROOT / ".references/datawhalechina/diy-llm"
SYSTEMS = "coursework/assignment2-systems/"
DATA = "coursework/assignment4-data/"
BASICS = DATA + "cs336-basics/"
BASH = Path("C:/Program Files/Git/bin/bash.exe")
if not BASH.is_file():
    BASH = shutil.which("bash")


def source(path, evidence):
    data = (BASE / path).read_bytes()
    entry = FILES[path]
    assert len(data)==entry["bytes"] and sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()==entry["blob_sha"]
    evidence[path] = dict(blob=entry["blob_sha"],sha256=sha256(data).hexdigest(),bytes=len(data))
    return data.decode("utf-8-sig")


def check():
    evidence={}
    projects={}
    for path in (SYSTEMS+"pyproject.toml", DATA+"pyproject.toml", BASICS+"pyproject.toml"):
        spec=tomllib.loads(source(path,evidence))
        projects[path]=dict(name=spec["project"]["name"],python=spec["project"]["requires-python"],
                            torch=[d for d in spec["project"]["dependencies"] if d.startswith("torch")])
        if path==SYSTEMS+"pyproject.toml":
            direct=[re.split(r"[<>=; ]", d)[0] for d in spec["project"]["dependencies"]]
        if path==DATA+"pyproject.toml":
            assert spec["tool"]["uv"]["sources"]["cs336-basics"]=={"path":"./cs336-basics","editable":True}
    export=source(SYSTEMS+"requirements.txt",evidence).splitlines()
    pins={v[1].lower():v[2] for line in export if (v:=re.match(r"^([\w.-]+)==([^\s;]+)",line))}
    missing=sorted(set(direct)-pins.keys())
    assert missing==["pytest","torchvision"] and "-e ." in export

    config=source(BASICS+"configs/config.yaml",evidence)
    experiment=source(BASICS+"configs/experiment/your_data.yaml",evidence)
    assert all(f"- {group}: base_{group}" in config for group in ("paths","model","training"))
    assert all(k+":" in experiment for k in ("train_bin","valid_bin","model_output","wandb_entity","wandb_project"))
    code=source(BASICS+"cs336_basics/train_config.py",evidence)
    tree=ast.parse(code)
    configs={c.name:c for c in tree.body if isinstance(c,ast.ClassDef)}
    def field(cls, name):
        return next(ast.literal_eval(v.value) for v in configs[cls].body if isinstance(v,ast.AnnAssign) and v.target.id==name)
    for group,cls in (("paths","PathsConfig"),("model","ModelConfig"),("training","TrainingConfig")):
        assert f'group="{group}", name="base_{group}", node={cls}' in code
    context=field("ModelConfig","context_length")
    batch=field("TrainingConfig","train_batch_size")
    steps=field("TrainingConfig","train_steps")
    accum=field("TrainingConfig","gradient_accumulation_steps")
    width=field("ModelConfig","d_model")
    heads=field("ModelConfig","num_heads")
    assert (context,batch,steps,accum,width,heads)==(128,128,100000,1,384,6)
    data=source(BASICS+"cs336_basics/data.py",evidence)
    assert "dataset[i : i + context_length]" in data and "dataset[i + 1 : i + 1 + context_length]" in data

    controls=[]
    for folder in (SYSTEMS,DATA):
        script=source(folder+"test_and_make_submission.sh",evidence).splitlines()
        attempt=next(v for v in script if v.startswith("uv run pytest "))
        assert attempt.endswith(" || true")
        following=script[script.index(attempt)+1]
        assert following=='echo "Done running tests"' and 'set -euo pipefail' in script
        for status in (0,1,5,127):
            # Only these two original lines execute. The test runner supplies a controlled return code.
            prefix=f'set -euo pipefail\nuv() {{ return {status}; }}\n'
            result=subprocess.run([BASH,"--noprofile","--norc","-c",prefix+attempt+"\n"+following],
                                  capture_output=True,text=True,check=True)
            assert result.stdout.strip()=="Done running tests"
            controls.append(dict(folder=folder,runner_status=status,continued=True,exit=result.returncode))
    assets=source(DATA+"get_assets.sh",evidence)
    assert assets.count('handle_file "')==2 and 'wget "$url" -O "$ASSETS_DIR/$filename"' in assets
    return dict(commit=manifest["commit"],project_declarations=projects,requirements_export=dict(
                lines=len(export),pins=len(pins),editable_project=True,no_separate_pin=missing),
                config=dict(context=context,batch=batch,optimizer_steps_if_completed=steps,accumulation=accum,
                head_width=width//heads,one_full_batch_positions=batch*context,
                one_process_positions_if_all_steps_completed=batch*context*accum*steps),
                shell_controls=controls,files=evidence,
                scope="固定源码和配置算术、受控退出码。没有运行上游测试、打包、下载分类器、训练或测量硬件性能。")


if __name__=="__main__":
    assert __debug__
    print(json.dumps(check(),ensure_ascii=False,indent=2))
