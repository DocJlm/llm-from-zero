"""Execute both reader snippets and test first-occurrence order on additional inputs."""
import ast
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

from part17_reader_zip import ROOT


def check():
    page=ROOT/"docs/zh-cn/course/02-computer-python/functions-and-dictionaries.md"
    body=page.read_text("utf8").split("{#ordered-record-ids}",1)[1].split("## 不想抄第二遍",1)[0]
    first,second=re.findall(r"```python\n(.*?)\n```",body,re.S)
    runs=[]
    first_line='ids = ["r003", "r001", "r003"]'
    assert first.startswith(first_line+"\n")
    with TemporaryDirectory() as folder:
        script=Path(folder)/"case.py"
        for seed in ("1","41","123"):
            env=dict(os.environ,PYTHONHASHSEED=seed)
            for ids in (["r003","r001","r003"],["r002","r003","r001","r002"],[]):
                source=first if ids==["r003","r001","r003"] else first.replace(first_line,"ids = "+repr(ids),1)
                script.write_text(source,encoding="utf8")
                stdout=subprocess.check_output([sys.executable,"-B","-S","-X","utf8",str(script)],env=env,text=True)
                short,order,counts=stdout.splitlines()
                wanted=list(dict.fromkeys(ids))
                assert ast.literal_eval(short)==ids[:2] and ast.literal_eval(order)==wanted
                assert list(map(int,counts.split()))==[len(ids),len(wanted)]
                runs.append(dict(hash_seed=seed,inputs=ids,slice=ids[:2],order=wanted,printed_counts=counts))
        script.write_text(second,encoding="utf8")
        output=subprocess.check_output([sys.executable,"-B","-S","-X","utf8",str(script)],text=True).splitlines()
        shared,separate=map(ast.literal_eval,output)
        assert shared==[["r003"],["r003"]] and separate==[["r003"],[]]
    return dict(python=sys.version.split()[0],runs=runs,replicated=shared,separate=separate,
                scope="正文两段 Python；第一段另对空输入及不同顺序的四个编号复算。")


if __name__=="__main__":
    assert __debug__
    print(json.dumps(check(),ensure_ascii=False,indent=2))
