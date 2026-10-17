"""Check declared material arithmetic before writing the Lab107 processor.

This is a finite consistency audit of the author's expectations. It does not
execute a decoder, a sampler implementation, or the declared rejection cases.
"""
from pathlib import Path
from fractions import Fraction as F
import ast
import hashlib
import json

ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'labs/107-video-time-evidence'


def main():
    src=json.loads((LAB/'timeline-inputs-v1.json').read_text(encoding='utf-8'))
    exp=json.loads((LAB/'timeline-expected-v1.json').read_text(encoding='utf-8'))
    inp={x['id']:x for x in src['cases']}
    ans={x['id']:x['expected'] for x in exp['cases']}
    checks=[]

    def check(name,condition):
        if not condition: raise AssertionError(name)
        checks.append(name)

    check('23 unique input/expected identities',len(inp)==len(ans)==23 and inp.keys()==ans.keys())
    check('22 unique rejection declarations only',len({x['id'] for x in src['rejection_cases']})==22)
    check('No actual experiment results',src['actual_results'] is None and exp['actual_results'] is None)
    a=src['source'];tb=F(*a['time_base']);origin=int(a['origin_tick']);frames=a['frames']
    times={x['frame_id']:(int(x['pts_tick'])-origin)*tb for x in frames}
    byid={x['frame_id']:x for x in frames}
    end=(int(a['end_tick'])-origin)*tb
    check('Seven exact source times',list(times.values())==list(map(F,ans['T01']['times'])))
    spans=[(times[x['frame_id']],times[x['frame_id']]+int(x['duration_tick'])*tb) for x in frames]
    check('Contiguous declared durations and end',all(spans[i][1]==spans[i+1][0] for i in range(6)) and spans[-1][1]==end==F(13,25))
    check('Four content identities, seven source frames',len({x['content_id'] for x in frames})==4 and len(byid)==7)
    for name in ['T02','T03']:
        e=ans[name];k=inp[name]['count'];q=list(map(F,e['queries']))
        check(name+' midpoint equations',all(q[j]==(2*j+1)*end/(2*k) for j in range(k)))
        # Verify the manually named selections by an inequality against every
        # source timestamp, without a nearest-frame selection implementation.
        check(name+' closest-time inequalities',all(
            (abs(times[f]-t),times[f])<=(abs(other-t),other)
            for t,f in zip(q,e['frames']) for other in times.values()))
        check(name+' signed errors',[times[f]-t for t,f in zip(q,e['frames'])]==list(map(F,e['signed_errors'])))
        check(name+' distinct frame/content counts',len(set(e['frames']))==e['unique_frames'] and
              len({byid[f]['content_id'] for f in e['frames']})==e['unique_contents'])
        observed=any(byid[f]['state']['lamp_on'] for f in e['frames'])
        check(name+' observation differs from truth',e['lamp_evidence']==('observed' if observed else 'unobserved'))
    check('T04 tolerance excludes only fourth slot',[i for i,x in enumerate(ans['T03']['signed_errors']) if abs(F(x))>F(1,20)]==[3]
          and ans['T04']['frames']==['F1','F2','F3',None,'F4','F4','F6','F6'])
    check('T05/T23 tie earlier and exact tolerance accepted',F(2,25)-times['F1']==times['F2']-F(2,25)==F(1,25)
          and ans['T05']['frames']==ans['T23']['frames']==['F1'])
    check('T06/T07 offline future vs causal past',times['F4']-F(1,4)==F(7,100) and
          times['F3']-F(1,4)==F(-9,100) and F(7,100)<=F(2,25)<F(9,100))
    check('T09 half-open boundaries',ans['T09']['frames']==[None]+list(times)+[None]
          and F(inp['T09']['queries'][-1])==end)
    check('T10 declared gap contains query',times['F3']+F(40,1000)<=F(11,50)<times['F4'])
    check('T11 unknown last duration not filled from segment end',inp['T11']['source_edits'][0]['value'] is None
          and times['F6']<=F(1,2)<end and ans['T11']['statuses']==['unknown_duration'])
    check('T12 repeated slots not new source observations',ans['T12']['frames']==['F6']*3 and
          all(abs(times['F6']-F(t))<abs(times['F5']-F(t)) for t in inp['T12']['queries']))
    packets=src['packet_table']['packets']
    check('T13 packet order and legal timestamp inequality',all(int(p['pts_tick'])>=int(p['dts_tick']) for p in packets)
          and [p['id'] for p in sorted(packets,key=lambda p:int(p['pts_tick']))]==ans['T13']['presentation_ids'])
    check('T14 both frame-rate shortcuts differ',F(3,25)-times['F3']==F(-1,25)
          and 3/F(175,13)-times['F3']==F(11,175))
    check('T15 common audio origin',F(45600+8160,48000)-1==F(3,25) and F(8160,48000)-F(3,25)==F(1,20))
    check('T16 explicit clip origin invertible',[times[f]-F(1,10) for f in ans['T16']['frames']]==list(map(F,ans['T16']['reset_pts']))
          and list(map(F,ans['T16']['inverse_source_times']))==[times[f] for f in ans['T16']['frames']])
    clipped=[tuple(map(F,p)) for p in ans['T17']['clipped_intervals']]
    check('T17 positive overlaps and preserved clip span',sum(b-a for a,b in clipped)==F(1,4)
          and all(b>a for a,b in clipped) and clipped[0][0]==F(1,10) and clipped[-1][1]==F(7,20))
    check('T17 reset keeps offsets',[tuple(v-F(1,10) for v in p) for p in clipped]==
          [tuple(map(F,p)) for p in ans['T17']['reset_intervals']])
    check('T18 IoU 2/5 and unknown not zero',(F(4,25)-F(3,25))/(F(1,5)-F(1,10))==F(2,5)
          and ans['T18']['iou']==['2/5','0',None])
    check('T19 clock scale versus one offset',F(1001,1000)*100-F(1,20)==F(2001,20)
          and F(1001,1000)*100-100==F(1,10))
    check('T20 subtract ticks before lossy conversion',F(9007199254740993-9007199254740992,1000)==F(ans['T20']['relative_seconds']))
    check('T21 empty request is undefined ratio',ans['T21']['query_count']==0 and ans['T21']['success_fraction'] is None)
    check('T22 absent source is not fabricated',inp['T22']['source_edits'][0]['value']==[] and ans['T22']['statuses']==['no_frame'])
    ast.parse((LAB/'author_timeline_materials_v1.py').read_text(encoding='utf-8'))
    files=[]
    for p in [LAB/'TIMELINE_SPEC_V1.md',LAB/'timeline-inputs-v1.json',LAB/'timeline-expected-v1.json',LAB/'author_timeline_materials_v1.py']:
        b=p.read_bytes();files.append({'path':p.relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()})
    out=ROOT/'research/video-timeline-material-check-v1.json'
    if out.exists(): raise SystemExit('Existing material-check receipt refused.')
    r={'scope':'Finite declaration arithmetic before processor; no runtime rejection or media/model test',
       'passed':True,'checks':checks,'case_count':23,'rejection_declarations':22,'rejection_cases_executed':False,
       'processor_executed':False,'media_executed':False,'files':files}
    out.write_bytes((json.dumps(r,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
    print(json.dumps({'passed':True,'material_checks':len(checks),'processor_executed':False}))


if __name__=='__main__': main()
