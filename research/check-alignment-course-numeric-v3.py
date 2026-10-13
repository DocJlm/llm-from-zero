"""Check authored chapter claims against saved traces and independent small arithmetic."""
from pathlib import Path
from datetime import datetime, timezone
from decimal import Decimal, localcontext
from fractions import Fraction
import ast
import contextlib
import hashlib
import io
import json
import math
import re
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'labs/99-image-text-alignment'
CANDIDATE=ROOT/'research/reading/multimodal-alignment-course-candidate.md'
OUTPUT=ROOT/'research/alignment-course-candidate-numeric-v3.json'


def read(path):return json.loads(path.read_text(encoding='utf-8'))
def identity(path):
    raw=path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def verify(record,base):
    actual=identity(base/record['path'])
    assert (actual['bytes'],actual['sha256'])==(record['bytes'],record['sha256']),record['path']


def main():
    if OUTPUT.exists():raise RuntimeError('preserve prior evidence')
    text=CANDIDATE.read_text(encoding='utf-8')
    checks=[]
    sources=[]
    def claim(anchor):
        if anchor not in text:raise AssertionError('missing text anchor: '+anchor)
    def check(name,condition,detail):
        item=dict(name=name,passed=bool(condition),detail=detail)
        checks.append(item)
        if not condition:raise AssertionError(name)
    def near(name,actual,expected,atol=1e-12):
        a,b=np.asarray(actual,dtype=float),np.asarray(expected,dtype=float)
        delta=float(np.max(np.abs(a-b))) if a.shape==b.shape else None
        check(name,a.shape==b.shape and delta<=atol,dict(actual=a.tolist(),expected=b.tolist(),atol=atol,max_absolute_error=delta))
    run=LAB/'results/development-v1'
    manifest={r['path']:r for r in read(run/'manifest.json')['files']}
    cases={}
    for cid in ['C01','C02','C03','C04','C05','C06','C07','C08','C11','M01','M02','M03','M04','S01','S06','S07','R01','R02']:
        name=f'cases/{cid}/trace.json'
        verify(manifest[name],run)
        path=run/name
        cases[cid]=read(path)
        sources.append(identity(path))
    full=lambda cid:cases[cid]['full']
    report=dict(status='running',candidate=identity(CANDIDATE),checks=checks,saved_trace_sources=sources,
                previous_failed_report=identity(ROOT/'research/alignment-course-candidate-numeric-v1.json'),
                second_failed_report=identity(ROOT/'research/alignment-course-candidate-numeric-v2.json'),
                second_failure_cause='Checker switched to C02 but retained permuted exercise positive counts; expected values now match the C02 diagonal relation. Chapter unchanged after v2.',
                previous_candidate_snapshot=identity(ROOT/'research/reading/multimodal-alignment-course-candidate-v1-before-block-correction.md'),
                correction='C02 uses2x2; saved C03 uses2x1. Exercise6 specifies a separate paper2x2 grouping; no existing inputs/results changed.')
    try:
        claim('24/(5\\times5)=0.96')
        near('raw dot, norms and normalized cosine',[3*4+4*3,math.hypot(3,4),math.hypot(4,3),24/25],[24,5,5,.96])
        near('positive scale preserves and negative scale flips',[240/(50*5),-24/25],[.96,-.96])
        claim('等于阈值可进入计算')
        check('threshold route really completed',cases['C11']['status']=='complete',{'case':'C11'})
        claim('0.287682')
        near('C01 exact probability',full('C01')['row_probability'],[[.75,.25],[.25,.75]])
        near('C01 closed-form loss',full('C01')['loss'],math.log(4/3))
        claim('0.269145492246916')
        near('C02 printed full loss',full('C02')['loss'],.269145492246916,1e-15)
        for label,start,key in [('row','0.681364','row_probability'),('column','0.866813','column_probability')]:
            matches=re.findall(r'\\begin\{bmatrix\}(.*?)\\end\{bmatrix\}',text,re.S)
            matrix=next(m for m in matches if m.strip().startswith(start))
            values=[[float(v.strip()) for v in row.split('&')] for row in matrix.strip().split('\\\\')]
            near('C02 six-decimal rendered '+label+' matrix',values,full('C02')[key],5.01e-7)
        row=full('C02')['objective_detail']['row_losses']
        col=full('C02')['objective_detail']['column_losses']
        near('C02 displayed per-anchor losses',row+col,[.383658805,.339177884,.057398570,.142931628,.548774437,.142931628],5.01e-10)
        near('C02 two displayed means',[sum(row)/3,sum(col)/3],[.260078420,.278212565],5.01e-10)
        near('stable first-row loss',math.log1p(math.exp(-.8)+math.exp(-4)),row[0])
        near('C03 non-diagonal ID relation',full('C03')['positive'],[[0,1,0],[0,0,1],[1,0,0]],0)
        near('C03 unchanged loss',full('C03')['loss'],full('C02')['loss'])
        near('C04 scaled vector loss',full('C04')['loss'],full('C02')['loss'])
        near('C05 common bias1000 invariance',full('C05')['loss'],full('C02')['loss'])
        claim('极小尾项在有限精度运算中已被舍入')
        check('C06 saved zero is described as finite precision',full('C06')['loss']==0,{'saved_loss':full('C06')['loss'],'mathematical_exact_zero_claimed':False})
        near('C01 logit gradient',full('C01')['gradient']['logits'],[[-.125,.125],[.125,-.125]])
        near('C01 scale and log-scale chain',[full('C01')['gradient']['scale'],full('C01')['gradient']['log_scale']],[-.25,-math.log(3)/4])
        near('C01 raw and unit image gradient',[full('C01')['gradient']['image_raw'][0],full('C01')['gradient']['image_unit'][0]],[[0,math.log(3)/8],[-math.log(3)/8,math.log(3)/8]])
        claim('(0.352,-0.264)')
        r=np.array([3.,4.]);g=np.array([2.,-1.]);unit=r/5
        dr=(g-unit*(unit@g))/5
        near('normalization backward arithmetic',dr,[.352,-.264])
        near('normalization radial derivative zero',r@dr,0)
        near('omitted radial term fails',[*(g/5),r@(g/5)],[.4,-.2,.4])
        h=1e-6
        objective=lambda x:float(g@(x/np.linalg.norm(x)))
        fd=[]
        for k in range(2):
            step=np.zeros(2);step[k]=h
            fd.append((objective(r+step)-objective(r-step))/(2*h))
        near('independent finite-difference of normalized scalar',dr,fd,1e-9)
        near('R01 two-candidate probabilities',full('R01')['row_probability'][0],[3/4,1/4])
        near('R02 duplicate probabilities',full('R02')['row_probability'][0],[3/7,1/7,3/7])
        near('duplicate leaves old logit/sigmoid',[full('R02')['logits'][0][:2],full('R02')['sigmoid_probability'][0][:2]],
             [full('R01')['logits'][0],full('R01')['sigmoid_probability'][0]])
        near('C07 printed duplicate-description loss',full('C07')['loss'],.910038,5.01e-7)
        with localcontext() as ctx:
            ctx.prec=60
            d=Decimal
            mass=-d('.9').ln();mean=-(d('.8').ln()+d('.1').ln())/2;balanced=-d('.45').ln()
        for anchor in ['0.105360516','1.262864322','0.798507696']:claim(anchor)
        near('Decimal60 multiple-positive worked losses',[float(mass),float(mean),float(balanced)],[.105360516,1.262864322,.798507696],5.01e-10)
        p=[Fraction(4,5),Fraction(1,10),Fraction(1,10)]
        qm=[Fraction(8,9),Fraction(1,9),Fraction(0)]
        qu=[Fraction(1,2),Fraction(1,2),Fraction(0)]
        check('mass exact fractional gradient',[p[i]-qm[i] for i in range(3)]==[Fraction(-4,45),Fraction(-1,90),Fraction(1,10)],{'gradient':['-4/45','-1/90','1/10']})
        near('mean exact row gradient',[float(p[i]-qu[i]) for i in range(3)],[.3,-.4,.1])
        near('M01/M02 saved objective difference',[full('M01')['loss'],full('M02')['loss']],[.271961,.760044],5.01e-7)
        check('all-positive objectives differ',full('M03')['loss']==0 and full('M04')['loss']>0,{'mass':full('M03')['loss'],'mean':full('M04')['loss']})
        near('S01 logit and sigmoid',[full('S01')['logits'],full('S01')['sigmoid_probability']],[[[math.log(3),-math.log(3)],[-math.log(3),math.log(3)]],[[.75,.25],[.25,.75]]])
        near('S01 four pair losses and N denominator',full('S01')['objective_detail']['pair_losses'],[[math.log(4/3)]*2]*2)
        near('S01 sum/N loss',full('S01')['loss'],2*math.log(4/3))
        near('S01 gradient equals this C01 gradient only',full('S01')['gradient']['logits'],full('C01')['gradient']['logits'])
        near('S06 zero-bias N3 loss and gradient',[full('S06')['loss'],full('S06')['gradient']['bias']],[3*math.log(2),.5])
        near('S07 optimal constant bias and loss',[cases['S07']['parameters']['bias'],full('S07')['loss'],full('S07')['gradient']['bias']],[-math.log(2),math.log(3)+2*math.log(1.5),0])
        check('N1 CLIP degeneracy is saved',full('C08')['loss']==0,{'case':'C08'})
        claim('4,294,967,296')
        check('matrix byte accounting',[32768**2*4,1024**2*4]==[4*2**30,4*2**20],{'full_bytes':32768**2*4,'block_bytes':1024**2*4,'scope':'one float32 matrix only'})
        blocks=cases['C02']['blocked']['blocks']
        near('four tail block pair counts',[b['pairs'] for b in blocks],[4,2,2,1],0)
        near('saved C02 diagonal block positive counts',[b['positives'] for b in blocks],[2,0,0,1],0)
        near('all pairs covered once',cases['C03']['blocked']['coverage'],np.ones((3,3)),0)
        near('C03 actual different block shape',cases['C03']['parameters']['block_shape'],[2,1],0)
        near('C03 actual six-block counts',[b['pairs'] for b in cases['C03']['blocked']['blocks']],[2,2,2,1,1,1],0)
        image_ids,text_ids=full('C03')['image_ids'],full('C03')['text_ids']
        pair_lists=[]
        # Exercise6 is a new paper-only 2x2 grouping of the saved ID relation.
        for row_start,col_start in [(0,0),(0,2),(2,0),(2,2)]:
            pair_lists.append([[i,t] for i in image_ids[row_start:row_start+2] for t in text_ids[col_start:col_start+2] if {'i0':'t0','i1':'t1','i2':'t2'}[i]==t])
        check('printed tail-block positive ID assignment',pair_lists==[[['i0','t0']],[['i1','t1']],[['i2','t2']],[]],{'positive_pairs':pair_lists})
        near('uneven-rank DDP coefficients',[(2/3)/2,(2/3)/2],[1/3,1/3])
        check('rank-local mean would reweight',Fraction(1,2)*Fraction(1,2)!=Fraction(1,2)*Fraction(1,1),{'bad_row_coefficients':['1/4','1/2'],'correct':['1/3','1/3'],'not_distributed_execution':True})
        check('crop geometry',[int(384*224/256),(336-224)//2,56*256/224,24<64]==[336,56,64,True],{'resized':[336,224],'crop_x':56,'source_crop_start':64,'source_shape_left':24})
        data=read(LAB/'real-model-inputs/dataset.json')
        check('real input counts and caption positive multiplicity',len(data['images'])==12 and len(data['captions'])==6 and all(sum(v['caption_id']==t['caption_id'] for v in data['positive_pairs'])==2 for t in data['captions']),{'images':12,'captions':6,'positive_images_per_caption':2})
        code_blocks=re.findall(r'^```python\s*\n(.*?)^```',text,re.M|re.S)
        assert len(code_blocks)==1
        ast.parse(code_blocks[0])
        namespace={}
        stdout=io.StringIO()
        with contextlib.redirect_stdout(stdout):exec(compile(code_blocks[0],str(CANDIDATE),'exec'),namespace)
        near('actual authored NumPy snippet matches saved C03',namespace['loss'],full('C03')['loss'],1e-14)
        near('snippet ID matrix matches trace',namespace['positive'],full('C03')['positive'],0)
        actual_report=read(run/'report.json')
        check('full-run scope numbers match original report',actual_report['selected']==65 and actual_report['passed']==65 and actual_report['actual_status_counts']=={'complete':33,'rejected':32,'error':0},actual_report['actual_status_counts'])
        freeze=read(LAB/'input-freeze.json')
        for item in freeze['files']:verify(item,ROOT)
        check('math inputs unchanged',len(freeze['files'])==49,{'files':49,'freeze':identity(LAB/'input-freeze.json')})
        report.update(status='passed',code_stdout=stdout.getvalue(),environment=dict(python=sys.version,numpy=np.__version__),
                      scope='chapter claims and one original NumPy snippet; saved Lab99 traces verified, no model or GPU rerun')
    except Exception as exc:
        report.update(status='failed',error=type(exc).__name__,message=str(exc))
    report.update(created_utc=datetime.now(timezone.utc).isoformat(),checks_count=len(checks),source=identity(Path(__file__)))
    with OUTPUT.open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(report,stream,ensure_ascii=False,allow_nan=False,indent=2);stream.write('\n')
    print(json.dumps({k:report.get(k) for k in ['status','checks_count','code_stdout','error','message']},ensure_ascii=False))
    return 0 if report['status']=='passed' else 1


if __name__=='__main__':raise SystemExit(main())
