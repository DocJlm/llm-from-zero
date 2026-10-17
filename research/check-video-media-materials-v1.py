"""Independent coordinate/sample checks before any media codec execution."""
from pathlib import Path
from fractions import Fraction as F
from collections import Counter
import hashlib
import json
import struct

ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'labs/107-video-time-evidence'


def ident(p):
    b=p.read_bytes();return {'path':p.relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}


def main():
    p=LAB/'media-plan-v1.json';plan=json.loads(p.read_text(encoding='utf-8'))
    checks=[]
    def check(name,ok):
        if not ok:raise AssertionError(name)
        checks.append(name)
    check('seven declared routes with no results',len(plan['cases'])==7 and plan['actual_results'] is None)
    check('unique IDs and prior dependencies',len({c['id'] for c in plan['cases']})==7 and
          all(set(c['depends'])<={x['id'] for x in plan['cases'][:i]} for i,c in enumerate(plan['cases'])))
    for item in plan['material_files']:check('material identity '+item['path'],ident(ROOT/item['path'])==item)
    expected_colors={(242,244,247):5560,(70,78,90):264,(42,112,220):216,(240,248,255):40}
    for name,card_x,lit in [('left-dark',8,False),('slot-dark',40,False),('slot-light',40,True),('right-dark',72,False)]:
        data=(LAB/'materials-v1/states'/f'{name}.rgb').read_bytes()
        check(name+' exact shape',len(data)==96*64*3)
        # Direct predicates with highest paint priority first, independent of
        # the material generator's in-place rectangle-row writes.
        for y in range(64):
            for x in range(96):
                if card_x+3<=x<card_x+13 and (36<=y<38 or 42<=y<44): color=(240,248,255)
                elif card_x<=x<card_x+16 and 32<=y<48: color=(42,112,220)
                elif 44<=x<52 and 10<=y<18: color=(44,196,112) if lit else (42,54,64)
                elif 42<=x<54 and 8<=y<20: color=(70,78,90)
                elif 38<=x<58 and 28<=y<50: color=(242,244,247)
                elif 36<=x<60 and 26<=y<52: color=(70,78,90)
                else:color=(242,244,247)
                i=(y*96+x)*3
                if tuple(data[i:i+3])!=color:raise AssertionError((name,x,y,color))
        checks.append(name+' all6144 coordinate colors')
        counts=Counter(tuple(data[i:i+3]) for i in range(0,len(data),3))
        wanted={**expected_colors,((44,196,112) if lit else (42,54,64)):64}
        check(name+' independent area color counts',dict(counts)==wanted)
    for filename,seq in [('cfr-13.rgb',plan['cfr_frame_ids']),('vfr-8.rgb',plan['vfr_frame_ids'])]:
        data=(LAB/'materials-v1'/filename).read_bytes()
        check(filename+' complete frame count',len(data)==len(seq)*18432)
        for i,frame_id in enumerate(seq):
            wanted=(LAB/'materials-v1/states'/(plan['frame_state_map'][frame_id]+'.rgb')).read_bytes()
            check(filename+f' frame{i} identity',data[i*18432:(i+1)*18432]==wanted)
    pcm=(LAB/'materials-v1/signal-48000-mono.s16le').read_bytes()
    check('PCM byte count',len(pcm)==26880*2)
    samples=[v[0] for v in struct.iter_unpack('<h',pcm)]
    for i,sample in enumerate(samples):
        wanted=(8192 if (i-8160)%48<24 else -8192) if 8160<=i<9120 else 0
        if sample!=wanted:raise AssertionError(('pcm',i,sample,wanted))
    checks.append('all26880 exact PCM samples')
    check('signal support and zero DC',sum(x!=0 for x in samples)==960 and sum(samples)==0)
    cases={c['id']:c for c in plan['cases']}
    check('B01/B03 CFR endpoints',all(cases[c]['expected']['video_times']==[str(F(i,25)) for i in range(13)] for c in ['B01','B03']))
    check('B02 eighth marker retained',cases['B02']['expected']['frames']==8 and cases['B02']['expected']['frame_ids'][-1]=='E0'
          and F(cases['B02']['expected']['video_times'][-1])==F(38,25))
    check('B03 lossy bounds declared',cases['B03']['expected']['max_abs_error']==32 and cases['B03']['expected']['max_frame_mse']==36)
    check('B04 aligned shared clock',F(19,20)+F(8160,48000)==1+F(3,25)==F(28,25))
    check('B05 independent reset drift',F(8160,48000)-F(3,25)==F(1,20))
    check('B06 sample boundaries',int((F(11,10)-F(19,20))*48000)==7200 and int((F(27,20)-F(19,20))*48000)==19200)
    check('B06 retained frame indices',[i for i in range(13) if F(11,10)<=1+F(i,25)<F(27,20)]==list(range(3,9)))
    check('B06 reset coordinates',[str(1+F(i,25)-F(11,10)) for i in range(3,9)]==cases['B06']['expected']['video_times'])
    check('B06 signal offset',(8160-7200)==960 and F(960,48000)==F(1,50))
    check('B07 precise full-frame filter',[i for i in range(13) if F(9,50)<=F(i,25)<F(7,25)]==[5,6])
    for case in plan['cases']:
        argv=case['argv'];check(case['id']+' structured argv',type(argv) is list and all(type(x) is str for x in argv))
        if case['kind']=='encode':check(case['id']+' no overwrite/interactivity', '-n' in argv and '-nostdin' in argv and '-y' not in argv)
    out=ROOT/'research/video-media-material-check-v1.json'
    if out.exists():raise SystemExit('Existing check receipt refused.')
    report={'scope':'Authored raw pixel/PCM and plan arithmetic checks only; no codec/probe/media playback',
            'passed':True,'checks':checks,'pixel_coordinates_checked':4*96*64,'PCM_samples_checked':26880,
            'plan':ident(p),'material_files':plan['material_files'],'codec_executed':False}
    out.write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
    print(json.dumps({'passed':True,'material_checks':len(checks),'pixel_coordinates':4*96*64,'samples':26880,'codec_executed':False}))


if __name__=='__main__':main()
