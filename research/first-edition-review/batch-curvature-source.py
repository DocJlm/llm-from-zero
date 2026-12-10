"""Check the reader's gradient example against the training rows from the public Lab08 ZIP."""
import ast
from fractions import Fraction
import json
from math import isclose, sqrt
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from part17_reader_zip import HERE, ROOT, digest, read

PAGE=ROOT/"docs/zh-cn/course/03-math-ml/linear-regression-gradient-descent.md"
ZIP=ROOT/"docs/public/labs/math-ml/math-ml-v1.zip"


def literal(code, name):
    module=ast.parse(code)
    values=[s.value for s in module.body if isinstance(s,ast.Assign) and isinstance(s.targets[0],ast.Name)
            and s.targets[0].id==name]
    [value]=values
    return ast.literal_eval(value)


def check():
    assert digest(ZIP)==read(HERE/"math-reader-bundle.json")["sha256"]
    with ZipFile(ZIP) as z:
        src=z.read("math-ml-v1/labs/08-gradient-regression/gradient_regression.py").decode("utf8")
    training=[(r["question_count"],r["duration_minutes"]) for r in literal(src,"RECORDS") if r["split"]=="train"]
    text=PAGE.read_text("utf8").split("{#batch-curvature}",1)[1].split("\n## ",1)[0]
    [snippet]=re.findall(r"^`{3}python\n(.*?)\n`{3}$",text,re.M|re.S)
    assert literal(snippet,"records")==training
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/"batch_step.py"
        path.write_text(snippet,encoding="utf8")
        lines=subprocess.check_output([sys.executable,"-B","-S","-X","utf8",str(path)],text=True).splitlines()
    assert lines==["(-13.0, -8.0)","(-87.0, -19.0)","(-50.0, -13.5)","2.5 0.675","3.4875 1.0175"]

    x,y=zip(*training)
    n=len(x)
    mx,my=Fraction(sum(x),n),Fraction(sum(y),n)
    xx=sum((v-mx)**2 for v in x)
    xy=sum((v-mx)*(t-my) for v,t in training)
    w=xy/xx
    b=my-w*mx
    loss=sum((w*v+b-t)**2 for v,t in training)/n
    assert (xx,xy,w,b,loss)==(10,19,Fraction(19,10),Fraction(21,20),Fraction(13,80))
    h11=Fraction(2*sum(v*v for v in x),n)
    h12=2*mx
    h22=2
    determinant=h11*h22-h12*h12
    trace=h11+h22
    lo,hi=[(float(trace)+s*sqrt(trace**2-4*determinant))/2 for s in (-1,1)]
    assert [h11,h12,h22]==[23,6,2] and 0<lo<hi
    # Derive a step on the whitened input from the same observations.
    scale=sqrt(xx/n)
    z=[(v-mx)/scale for v in x]
    a=sum(v*t for v,t in zip(z,y))/n
    intercept=float(my)-a*float(mx)/scale
    assert isclose(a/scale,float(w)) and isclose(intercept,float(b))
    def grad(rows):
        return [Fraction(-2*sum(v*t for v,t in rows),len(rows)),Fraction(-2*sum(t for _,t in rows),len(rows))]
    one,three=grad(training[:1]),grad(training[1:])
    assert [(u+3*v)/4 for u,v in zip(one,three)]==grad(training)
    return dict(python=sys.version.split()[0],page=digest(PAGE),zip=digest(ZIP),training=training,
                reader_stdout=lines,hessian=[[int(h11),int(h12)],[int(h12),h22]],eigenvalues=[lo,hi],
                condition=hi/lo,upper_rate=2/hi,contraction_at_005=[1-.05*lo,1-.05*hi],
                steep_factor_at_01=1-.1*hi,standardized_back=[a/scale,intercept],
                closed_form=dict(slope=str(w),intercept=str(b),mse=str(loss)),
                uneven_batches=[[str(v) for v in row] for row in [one,three]])


if __name__=="__main__":
    assert __debug__
    print(json.dumps(check(),ensure_ascii=False,indent=2))
