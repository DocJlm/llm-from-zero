"""Independent arithmetic for four examples whose printed answers depend on implementation choices."""
import ast
from fractions import Fraction
import json
from math import fsum, isclose
from pathlib import Path

HERE = Path(__file__).resolve().parent
pages = {p['number']:p for p in json.loads((HERE/'part03-listings.json').read_bytes())['pages']}


def output(number, block):
    return pages[number]['runs'][str(block)]['stdout']


def linear():
    xs, ys = [1,2,4,5], [3,5,8,11]
    w = b = 0.0
    records = []
    printed = output(309,1).splitlines()
    for step in range(601):
        residuals = [w*x+b-y for x,y in zip(xs,ys)]
        if step in (0,1,10,100,600):
            train = fsum(v*v for v in residuals)/len(xs)
            valid = ((3*w+b-6)**2 + (6*w+b-12)**2)/2
            row = [step, *[round(v,6) for v in (w,b,train,valid)]]
            assert row == list(map(float,printed[len(records)].split()))
            records.append(row)
        if step == 600:
            break
        w -= 0.05 * fsum(2*r*x for r,x in zip(residuals,xs))/len(xs)
        b -= 0.05 * fsum(2*r for r in residuals)/len(xs)
    return records


def metrics():
    vp, vy = [90,80,70,60,55,45,40,30,20,10], [1,1,0,1,0,1,1,0,0,0]
    ep, ey = [85,65,50,35,25,5], [1,0,1,0,1,0]
    def counts(prob, actual, cutoff):
        predicted = {i for i,p in enumerate(prob) if p>=cutoff}
        positive = {i for i,a in enumerate(actual) if a}
        tp = len(positive & predicted)
        return dict(tp=tp, fp=len(predicted-positive), fn=len(positive-predicted),
                    tn=len(prob)-len(positive|predicted), f1=Fraction(2*tp,len(positive)+len(predicted)))
    scores = {t:counts(vp,vy,t)['f1'] for t in [30,50,70]}
    winner = max(scores,key=lambda t:(scores[t],t))
    result = counts(ep,ey,winner)
    rows = output(313,5).splitlines()
    assert float(rows[0].split()[-1]) == winner/100
    result_display = dict(result,f1=float(result['f1']))
    assert ast.literal_eval(rows[1].split('：',1)[1].strip()) == result_display
    return dict(validation_f1={k:str(v) for k,v in scores.items()},threshold=winner/100,
                test=dict(result,f1=str(result['f1'])))


def early_stopping():
    # Scalar gradients with no NumPy; keep two separate minima as the lesson specifies.
    def features(x,degree): return [((x-6)/5)**k for k in range(1,degree+1)]
    def predict(x,w,b): return b + fsum(a*v for a,v in zip(features(x,len(w)),w))
    train = list(zip([1,3,5,7,9,11],[4.5,5,11.5,10.5,17,17.5]))
    valid = list(zip([2,4,6,8,10],[5,8,11,14,17]))
    candidates = []
    for degree, lam in [(5,0),(5,0.01),(1,0),(5,1)]:
        w,b = [0.0]*degree,0.0
        best = reference = float('inf')
        bad = 0
        for step in range(3001):
            loss = fsum((predict(x,w,b)-y)**2 for x,y in valid)/len(valid)
            if loss < best:
                best = loss
                saved = (step, list(w), b)
            if loss < reference-1e-5:
                reference, bad = loss, 0
            else:
                bad += 1
            if bad == 80 or step == 3000: break
            residuals = [predict(x,w,b)-y for x,y in train]
            grad = [2*fsum(r*features(x,degree)[k] for r,(x,y) in zip(residuals,train))/len(train)+lam*wk
                    for k,wk in enumerate(w)]
            w = [wk-.05*g for wk,g in zip(w,grad)]
            b -= .05*2*fsum(residuals)/len(train)
        candidates.append(dict(degree=degree,lam=lam,best_step=saved[0],stop_step=step,valid=best,
                               weights=saved[1],bias=saved[2]))
    text = (HERE.parents[1]/'docs/zh-cn/course/03-math-ml/regularization-and-early-stopping.md').read_text('utf8')
    for c in candidates:
        displayed = f"| {c['degree']} | {c['lam']} | {c['best_step']} | {c['stop_step']} | {c['valid']:.6f} |"
        assert displayed in text,displayed
    selected = min(candidates,key=lambda c:c['valid'])
    test_y = [5.3,7.8,11.1,13.7,17.2]
    mse = fsum((predict(x,selected['weights'],selected['bias'])-y)**2 for (x,_),y in zip(valid,test_y))/len(test_y)
    assert f'{mse:.6f}' in text and isclose(float(output(314,2).splitlines()[-1].split()[-1]),mse,abs_tol=5e-7)
    return dict(candidates=candidates,test_mse=mse)


if __name__ == '__main__':
    joint = Fraction(9,20)
    conditional = [joint/Fraction(12,20),joint/Fraction(11,20)]
    rows = output(304,0).splitlines()[-2:]
    assert [float(r.split()[-1]) for r in rows] == [float(v) for v in conditional]
    results = dict(conditionals=list(map(str,conditional)),linear=linear(),thresholds=metrics(),stopping=early_stopping())
    (HERE/'part03-crosschecks.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(results['conditionals'],results['thresholds'],results['stopping']['test_mse'])
