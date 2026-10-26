"""Check saved arithmetic independently; rehashing a wrong result is insufficient."""
from pathlib import Path
from fractions import Fraction
import argparse,hashlib,json,math
from cases import inputs,SOURCE_FILES

IMAGE=['10000000000000','11000000000000','11100000000000','11111000000000','11111000000000',
       '11100110000000','11100110000000','11100111100000','11100111100000','11100111110000',
       '11100111111000','11100111111100','11100111111111','11100111111111']
VIDEO=['10000000000000','11000000000000','11100000000000','11110000000000','11111111000000',
       '11111111000000','11111111000000','11111111000000','11111111100000','11111111110000',
       '11111111111111','11111111111111','11111111111111','11111111111111']

def equal(actual,expected,label):
    if actual!=expected:raise ValueError('复核不一致：'+label)

def verify(folder):
    root=Path(__file__).resolve().parent
    manifest=json.loads((folder/'manifest.json').read_bytes());raw=(folder/'results.json').read_bytes();report=json.loads(raw)
    equal(manifest['schema'],'seed-vision-run-v1','manifest schema');equal(manifest['report_file'],'results.json','report path')
    equal(manifest['report_sha256'],hashlib.sha256(raw).hexdigest(),'report SHA')
    equal(manifest['sources'],{n:hashlib.sha256((root/n).read_bytes()).hexdigest() for n in SOURCE_FILES},'source identity')
    equal(report['schema'],'seed-vision-results-v1','result schema')
    fixture=json.loads((root/'fixtures.json').read_bytes());spec=inputs(fixture);equal(report['scope'],fixture['scope'],'scope')
    for category in spec:
        equal([{k:v for k,v in x.items() if k!='result'} for x in report[category]],spec[category],category+' identities/order')
    for row in report['budgets']:
        p=row['params'];n=p['fps']*p['seconds'];cost=p['frameTokens']+p['overhead'];cap=p['budget']//cost;kept=min(n,cap)
        times=[p['phaseMs']+i*(1000//p['fps']) for i in range(min(p['fps'],kept))]
        end=p['eventStartMs']+p['eventDurationMs'];samples=[{'timeMs':t,'hit':p['eventStartMs']<=t<end} for t in times]
        expected={'perFrame':cost,'requestedFrames':n,'maximumFrames':cap,'keptFrames':kept,'tokensNeeded':n*cost,
          'tokensUsed':kept*cost,'allPlannedFramesFit':kept==n,'lastKeptTimeMs':p['phaseMs']+(kept-1)*1000//p['fps'] if kept else None,
          'eventStartMs':p['eventStartMs'],'eventEndMs':end,'firstSecond':samples,'hitTimesMs':[x['timeMs'] for x in samples if x['hit']]}
        equal(row['result'],expected,'budget '+row['id'])
    for row in report['masks']:
        template=IMAGE if row['mode']=='image' else VIDEO
        expected=[[int(c) if row['same_document'] else 0 for c in line] for line in template]
        equal(row['result'],expected,'mask '+row['id'])
    for row in report['schedules']:
        p=row['params'];r=row['result'];n=p['points'];s=p['shift'];lo=p['lowerPercent'];guided=0
        equal(len(r['rows']),n,'time count')
        for i,point in enumerate(r['rows']):
            a=s*(n-1-i);b=n-1+(s-1)*(n-1-i);g=math.gcd(a,b)
            active=i<n-1 and 100*a>lo*b;guided+=active
            expected={'index':i,'numerator':a//g,'denominator':b//g,'t':float(Fraction(a,b)),'update':i<n-1,'guided':active}
            equal(point,expected,'time point '+row['id']+'/'+str(i))
        equal({k:v for k,v in r.items() if k!='rows'},dict(p,updates=n-1,guidedUpdates=guided,
          textConditionForwards=n-1+guided,twoConditionForwards=n-1+2*guided),'schedule totals '+row['id'])
    equal({k:manifest['execution'][k] for k in ['kind','model_calls','training_updates','GPU_runs']},
          {'kind':'finite_original_math','model_calls':0,'training_updates':0,'GPU_runs':0},'execution scope')
    return {'status':'passed','budget_cases':len(report['budgets']),'mask_cells':len(report['masks'])*196,
            'schedule_cases':len(report['schedules']),'time_points':sum(len(r['result']['rows']) for r in report['schedules']),
            'model_calls':0}

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('directory');args=parser.parse_args()
    print(json.dumps(verify(Path(args.directory).resolve()),ensure_ascii=False))
