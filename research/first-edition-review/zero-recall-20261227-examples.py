"""Run the three exact book examples and two variations of the Lab92 report without a model."""
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import platform
import re
import subprocess
import sys
from relocation_inputs import ROOT,save,checksum

lab=import_module("zero-recall-20261227")
HERE=Path(__file__).resolve()
LESSONS={
    "zero-or-missing":ROOT/"docs/zh-cn/course/02-computer-python/functions-and-dictionaries.md",
    "last-target":ROOT/"docs/zh-cn/course/05-text-language/next-token-objective.md",
    "read-recall-records":ROOT/"docs/zh-cn/course/15-applications/retrieval-answer-evaluation.md"
}


def texts(slug,n):
    body=LESSONS[slug].read_text("utf8")
    marker="{#"+slug+"}"
    assert body.count(marker)==1
    section=re.split(r"^#{1,4} ",body.split(marker)[1],flags=re.M)[0]
    examples=re.findall(r"^~~~python\n(.*?)\n~~~",section,re.M|re.S)
    assert len(examples)==n
    return examples


def run(root,program,expected=None):
    result=subprocess.run([sys.executable,"-I","-B","-X","utf8","-c",program],cwd=root,
                          capture_output=True,encoding="utf8",timeout=20)
    if expected:
        assert result.returncode==1 and result.stderr.splitlines()[-1].startswith(expected+":"),result.stderr
    else:
        assert result.returncode==0 and result.stderr=="",result.stderr
    return result.stdout.splitlines()


def short(root):
    a,b=texts('zero-or-missing',2)
    assert run(root,a)==['未填']
    assert run(root,a.replace('"correct": 0','"correct": "0"'))==['0']
    assert run(root,b)==['0','未填','未填','8']
    return dict(default='未填',explicit=['0','未填','未填','8'],textZero='0')


def tokens(root):
    a,b=texts('last-target',2)
    first='[(260, 258), (258, 65), (65, 256)]'
    second='[(260, 258), (258, 65)]'
    assert run(root,a)==[first,second]
    assert run(root,a+'\n'+b,'ValueError')==[first,second]
    assert run(root,a+'\n'+b.replace('zip(inputs,','zip(inputs[:2],'))==[first,second,second]
    # Reuse the assignment lines; for each possible short document inspect the full sequence of pairs.
    code=a.split('\n',1)[1].split('print(')[0]
    strict=b.removeprefix('print(').removesuffix(')')
    body=["from itertools import product","checked = 0","for n in range(9):",
          "    for doc in product([65,258],repeat=n):","        sequence=[260,*doc,256]"]
    body.extend("        "+line for line in code.splitlines())
    body.extend(["        pairs=list(zip(inputs,targets,strict=True))",
                 "        assert pairs==[(sequence[t],sequence[t+1]) for t in range(len(sequence)-1)]",
                 "        assert pairs[-1][1]==256 and pairs[0][0]==260",
                 "        assert list(zip(inputs,short_targets))==pairs[:-1]",
                 "        assert list(zip(inputs[:-1],short_targets,strict=True))==pairs[:-1]",
                 "        try:"+strict,
                 "        except ValueError:checked+=1","        else:raise AssertionError(doc)","print(checked)"])
    assert run(root,'\n'.join(body))==['511']
    return dict(full=first,shorter=second,strict='ValueError',equallyShort=second,
                alphabet=[65,258],lengths=[0,8],documents=511,emptyPair=[260,256])


def recall(root):
    lab.extract(root)
    fresh,details=lab.exercise(root)
    script,=texts('read-recall-records',1)
    results=[]
    for prefix in ('reference-v1','my-run'):
        for condition,expected in [('value is not None','3 5/9'),('value','2 5/6'),('text','3 5/9')]:
            local=script.replace('reference-v1',prefix).replace('if value is not None:',f'if {condition}:')
            result=run(root,local)
            assert result==["H01 0.6666666666666666 '2/3'","H02 1.0 '1'","H03 None None","H04 0.0 '0'",expected]
            results.append(dict(directory=prefix,condition=condition,lines=result))
    # Remove all other cases from the selected input, keeping the report itself intact.
    examples={}
    for ids,expected in [(['H03'],'0 None'),(['H04'],'1 0'),([], '0 None')]:
        variant=script.replace('["H01", "H02", "H03", "H04"]',repr(ids))
        assert variant!=script and run(root,variant)[-1]==expected
        examples[','.join(ids) or 'empty']=expected
    return dict(runs=results,emptyChecks=examples,replay=details,
                originalAggregation=lab.canonical(fresh['math_aggregation']))


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    with TemporaryDirectory(prefix='读例子 ',dir=Path(sys.argv[1]).resolve(strict=True)) as folder:
        root=Path(folder)
        result=dict(python=platform.python_version(),script=checksum(HERE),driver=checksum(Path(lab.__file__)),
                    inputs={k:checksum(v) for k,v in LESSONS.items()},
                    snippets={k:[sha256(s.encode()).hexdigest() for s in texts(k,1 if k=='read-recall-records' else 2)]
                              for k in LESSONS},
                    short=short(root),tokens=tokens(root),recall=recall(root))
    assert not root.exists()
    save(HERE.with_suffix('.json'),result)
    print(result['tokens'],result['recall']['emptyChecks'])
