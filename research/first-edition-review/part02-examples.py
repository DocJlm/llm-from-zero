"""Run selected published Python fences in the same new project, including cross-chapter imports."""
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
DOCS=HERE.parents[1]/'docs/zh-cn/course/02-computer-python'
results=[]
pages={}


def blocks(name):
    p=DOCS/(name+'.md')
    raw=p.read_bytes()
    pages[name]=sha256(raw).hexdigest()
    return re.findall(r'^`{3}([^\n]*)\n(.*?)\n`{3}\s*$',raw.decode().replace('\r\n','\n'),re.S|re.M)


def write(folder, name, block):
    language,code=block
    assert language=='python'
    path=folder/name
    path.write_bytes((code+'\n').encode())
    return path


def run(path, args=(), status=0, expected=None):
    proc=subprocess.run([sys.executable,'-B','-X','utf8',str(path),*args],cwd=path.parent.parent,
                        stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    stdout=proc.stdout.decode('utf8').replace('\r\n','\n').rstrip('\n')
    stderr=proc.stderr.decode('utf8').replace('\r\n','\n')
    assert proc.returncode==status,(path.name,stderr)
    if expected is not None:assert stdout==expected,(path.name,stdout,expected)
    results.append(dict(script=path.name,args=list(args),exit=status,stdout=stdout,
                        stderr_tail=stderr.splitlines()[-1] if stderr else ''))
    return stdout

with TemporaryDirectory() as tmp:
    folder=Path(tmp)/'含空格的 学习目录'
    folder.mkdir()
    functions=blocks('functions-and-dictionaries')
    texts=blocks('text-files-and-json')
    objects=blocks('classes-and-objects')
    cli=blocks('command-line-and-config')
    nb=blocks('notebooks-and-scripts')
    reader=runpy.run_path(str(HERE/'part02-workflow.py'))
    helper=reader['practice_tools_source']([code for language,code in functions if language=='python'])
    write(folder,'practice_tools.py',('python',helper))
    write(folder,'practice_io.py',texts[9])
    write(folder,'practice_book.py',objects[7])
    [driver] = [block for block in functions if block[0]=='python' and 'print("总体答对比例：", result["accuracy"])' in block[1]]
    [expected] = [code for language,code in functions if language=='text' and code.startswith('记录数：')]
    plot=write(folder,'use_practice_tools.py',driver)
    run(plot,expected=expected)
    run(write(folder,'text_demo.py',texts[0]),expected=texts[1][1])
    run(write(folder,'utf8_demo.py',texts[2]),expected='2\n6\n小林')
    run(write(folder,'read_notes.py',texts[3]),expected=texts[1][1])
    records=json.loads(next(code for lang,code in texts if lang=='json'))
    data=folder/'data'
    (data/'practice.json').write_bytes((json.dumps(records,ensure_ascii=False)+'\n').encode())
    run(write(folder,'practice_files.py',texts[10]),expected=texts[13][1])
    assert json.loads((data/'practice-copy.json').read_bytes())==records
    assert [json.loads(l) for l in (data/'practice-copy.jsonl').read_bytes().splitlines()]==records
    run(write(folder,'use_books.py',objects[8]),expected=objects[9][1])
    run(write(folder,'snapshot_check.py',objects[10]),expected="8\n['复习循环']\n0 1")
    run(write(folder,'restore.py',objects[11]),expected='小林 1\n0.8')
    output=run(write(folder,'rejected.py',objects[12]))
    assert output.count('已拒绝：')==3 and output.endswith('剩余条数： 1')
    parser=write(folder,'options_demo.py',cli[1])
    run(parser,('--learner','小林 同学','--target-rate','0.9'),expected='准备查看： 小林 同学\n达标比例： 0.9')
    for args in [('--target-rate','hello'),('--target-rate','1.2'),('--show-config','true')]:
        run(parser,args,status=2)
    cells=[nb[i][1] for i in (1,2,3,4,5,6,6)]
    run(write(folder,'notebook_order.py',('python','\n'.join(cells))),
        expected='题数： 10 答对： 8\n答对比例： 0.8\n新的答对数： 9\n先前算出的比例： 0.8\n重新计算的比例： 0.9\n访问次数： 1\n访问次数： 2')
report=dict(scope='Five reader chapters; literal code listings replayed via Python files in a temporary directory. Notebook statements run in their stated order, not through a notebook server.',
            source_sha256=pages,python=sys.version.split()[0],records=results)
if __name__ == '__main__':
    (HERE/'part02-examples.json').write_bytes((json.dumps(report,indent=2,ensure_ascii=False)+'\n').encode())
    print(len(pages),len(results))
