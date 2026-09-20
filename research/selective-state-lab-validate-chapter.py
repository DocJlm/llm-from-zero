"""Run this chapter's two standard-library examples and recompute answer arithmetic."""
import ast
import contextlib
import hashlib
import io
import json
import math
import re
import subprocess
from fractions import Fraction as F
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHAPTER = ROOT/'research/reading/selective-state-drafts/selective-state-spaces.md'


def main():
    raw = CHAPTER.read_text(encoding='utf-8')
    snippets = re.findall(r'```python\s*\n(.*?)```',raw,re.S)
    assert len(snippets)==2
    outputs=[]
    for i,code in enumerate(snippets):
        parsed=ast.parse(code)
        for node in ast.walk(parsed):
            if isinstance(node,ast.Import):
                assert all(z.name=='math' for z in node.names)
            if isinstance(node,ast.ImportFrom):
                raise AssertionError('Unexpected import in example')
        capture=io.StringIO()
        with contextlib.redirect_stdout(capture):
            exec(compile(parsed,f'chapter-example-{i+1}','exec'),{})
        outputs.append(capture.getvalue().strip())
    # Exercise 1 and the three scalar block-boundary values.
    h=[F(0),F(0)]
    for x in [2,-1,5]:
        h=[h[0]/2+x,h[1]/4+2*x]
    assert h==[F(5),F(39,4)] and 3*h[0]-h[1]==F(21,4)
    assert F(21,4)+F(13,32)==F(181,32)
    state=F(1); block_trace=[]
    for a,x in zip([F(1,2),F(1,4),F(3,4)],[2,-1,3]):
        state=a*state+x;block_trace.append(str(state))
    assert block_trace==['5/2','-3/8','87/32']
    # Exercise 2, explicitly regenerate B from each changed input.
    def selective(xs):
        s=0;result=[]
        for x in xs:
            B=x;s=s/2+B*x;result.append(s)
        return result
    assert [x+y for x,y in zip(selective([1,1]),selective([1,-1]))]==[2,3]
    assert selective([2,0])==[4,2]
    # Exercise 3.
    A=-2;delta=math.log(2)/2
    assert math.isclose(math.exp(delta*A)+math.expm1(delta*A)/A*2,1)
    assert math.isclose(math.exp(delta*A)+delta*2,.5+math.log(2))
    # Exercises 4/5/6.
    assert .5*2+2*(-1)==-1 and .5*4+2*(-1)==0
    a=F(3,10);derivative=2*(2*a-1);new_a=a-F(1,10)*derivative
    assert derivative==F(-4,5) and new_a==F(19,50)
    assert F(1,2)*(2*new_a-1)**2==F(18,625)
    assert 2*4*3*5*4==480
    assert len(re.findall(r'<details><summary>查看解答</summary>',raw))==6
    assert raw.count('<details>')==raw.count('</details>')==6
    math_check=json.loads(subprocess.run(['node',str(ROOT/'research/selective-state-lab-validate-math.mjs')],
                         check=True,capture_output=True,text=True,encoding='utf-8').stdout)
    result={'chapter_sha256':hashlib.sha256(CHAPTER.read_bytes()).hexdigest(),
            'python_blocks_executed':len(snippets),'python_stdout':outputs,
            'six_exercise_arithmetic_passed':True,'additional_block_trace':block_trace,
            'katex':math_check,'scope':'Author static/arithmetic review, not website/mobile acceptance.'}
    output=CHAPTER.parent/'chapter-validation.json'
    output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()
