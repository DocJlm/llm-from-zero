"""Finite independent geometry/pixel/time and refusal checks, not semantic evaluation."""
from pathlib import Path
from fractions import Fraction as F
import argparse,copy,json,shutil,struct,sys,time,wave
from PIL import Image
from evidence_v1 import Bundle,EvidenceError,sha,inspect_bytes,local_file
from build_bundle_v1 import LAB,ROOT,new_output

def candidate(catalog,view,selector):
    v=next(v for v in catalog['views'] if v['view_id']==view)
    return {'view_id':view,'expected_source_sha256':v['source_sha256'],'selector':selector}

def fixtures(catalog):
    def image(view,box,units='pixel'):return candidate(catalog,view,{'kind':'image','units':units,'box':box})
    def audio(view,interval,units='second'):return candidate(catalog,view,{'kind':'audio','units':units,'interval':interval})
    cases=[]
    def add(name,c,expected):cases.append({'id':name,'candidate':c,'expected':expected})
    for p in ['page-01','page-02']:
        add(p+'-context',image(p+'-context',[140,50,260,150]),{'source_box_fraction':['240','440','480','640'],'source_pixel_cover':[240,440,480,640]})
        add(p+'-per1000',image(p+'-context',[350,200,650,500],'per1000'),{'source_box_fraction':['240','444','480','600'],'source_pixel_cover':[240,444,480,600]})
        add(p+'-fraction',image(p+'-context',[351,201,651,501],'per1000'),{'source_box_fraction':['1204/5','11113/25','2404/5','15013/25'],'source_pixel_cover':[240,444,481,601]})
        add(p+'-number',image(p+'-number',[0,0,110,70]),{'source_box_fraction':['300','480','355','515'],'source_pixel_cover':[300,480,355,515]})
    for p in ['audio-01','audio-02']:
        add(p+'-decimal',audio(p+'-clip',['0.1','0.2']),{'source_sample_frames':[9600,11200],'view_sample_frames':[1600,3200]})
        add(p+'-subsample',audio(p+'-clip',['0.00001','0.00007']),{'source_sample_frames':[8001,8002],'view_sample_frames':[1,2]})
        add(p+'-samples',audio(p+'-clip',[0,16000],'sample_frame'),{'source_sample_frames':[8000,24000]})
    wrong_column=image('page-01-full',[480,440,720,640])
    add('wrong-column-still-unreviewed',wrong_column,{'source_pixel_cover':[480,440,720,640],'semantic_support':'unreviewed'})
    for name,box,code in [
        ('padding',[0,50,30,80],'padding_selected'),('outside',[-1,0,20,20],'invalid_image_box'),
        ('reversed',[100,100,80,120],'invalid_image_box'),('boolean',[True,1,20,20],'invalid_image_box'),
        ('float',[20.0,20,30,30],'invalid_image_box')]:add(name,image('page-01-context',box),{'error':code})
    for name,interval,code in [
        ('audio-empty',['0.1','0.1'],'invalid_time'),('audio-outside',['0','1.1'],'invalid_time'),
        ('audio-nan',['NaN','1'],'invalid_time'),('audio-exponent',['1e-2','1'],'invalid_time'),
        ('audio-no-sample',['0.00001','0.00002'],'empty_sample_selection'),('audio-float',[0.1,0.2],'invalid_time')]:
        add(name,audio('audio-01-clip',interval),{'error':code})
    base=image('page-01-full',[0,0,10,10])
    c=copy.deepcopy(base);c['view_id']='absent';add('unknown-view',c,{'error':'unknown_view'})
    c=copy.deepcopy(base);c['expected_source_sha256']='0'*64;add('wrong-source',c,{'error':'source_binding'})
    c=copy.deepcopy(base);c['allowed_assets']=['page-01'];add('candidate-authority',c,{'error':'invalid_fields'})
    c=copy.deepcopy(base);c['selector']['URL']='file:///outside';add('candidate-URL',c,{'error':'invalid_fields'})
    return cases

def run(bundle_path,output):
    source=Path(bundle_path).resolve();catalog=json.loads((source/'catalog.json').read_text(encoding='utf-8'))
    output=new_output(output);started=time.perf_counter()
    cases=fixtures(catalog)
    (output/'inputs.json').write_text(json.dumps(cases,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    for name in ['evidence_v1.py','build_bundle_v1.py','probe_locators_v1.py','CONTRACT_V1.md']:
        shutil.copyfile(LAB/name,output/name)
    digest=sha((source/'catalog.json').read_bytes());heads={a['asset_id']:a['identity']['sha256'] for a in catalog['assets']}
    checks=[]
    def save(name,ok,actual,expected=None):checks.append({'id':name,'passed':bool(ok),'actual':actual,'expected':expected})
    resolver=Bundle(source,digest,heads,heads)
    for case in cases:
        try:value=resolver.resolve(case['candidate'])
        except EvidenceError as exc:value={'error':exc.code}
        except Exception as exc:value={'unexpected_error':repr(exc)}
        ok=all(value.get(k)==v for k,v in case['expected'].items())
        if 'error' not in case['expected']:ok=ok and value.get('semantic_support')=='unreviewed'
        save(case['id'],ok,value,case['expected'])

    # Independent explicit pixel indexing: no crop/resize/paste calls in this oracle.
    for aid in ['page-01','page-02']:
        with Image.open(source/('assets/'+aid+'.png')) as im:
            pixels=im.load()
            for label,width,height in [('context',400,260),('number',110,70)]:
                expected=bytearray()
                for y in range(height):
                    for x in range(width):
                        if label=='context':
                            rgb=pixels[(x-20)*2+1,360+(y-10)*2+1] if 20<=x<380 and 10<=y<250 else (255,255,255)
                        else:rgb=pixels[300+x//2,480+y//2]
                        expected.extend(rgb)
                with Image.open(source/('views/'+aid+'-'+label+'.png')) as view:actual=view.tobytes()
                save(aid+'-'+label+'-all-pixels',actual==expected,{'bytes':len(actual),'sha256':sha(actual)},{'bytes':len(expected),'sha256':sha(expected)})
    for aid in ['audio-01','audio-02']:
        with wave.open(str(source/('assets/'+aid+'.wav')),'rb') as w:original=w.readframes(w.getnframes())
        with wave.open(str(source/('views/'+aid+'-clip.wav')),'rb') as w:
            clip=w.readframes(w.getnframes());rate=w.getframerate()
        save(aid+'-exact-PCM',clip==original[16000:48000] and rate==16000,{'bytes':len(clip),'rate':rate,'sha256':sha(clip)}, {'bytes':32000,'rate':16000,'sha256':sha(original[16000:48000])})

    c=cases[0]['candidate']
    def reject(name,fn,error):
        try:actual=fn();save(name,False,actual,{'error':error})
        except EvidenceError as exc:save(name,exc.code==error,{'error':exc.code},{'error':error})
        except Exception as exc:save(name,False,{'unexpected_error':repr(exc)},{'error':error})
    reject('revoked',lambda:Bundle(source,digest,[],heads).resolve(c),'source_forbidden')
    changed={**heads,'page-01':heads['page-02']}
    reject('stale-current',lambda:Bundle(source,digest,heads,changed).resolve(c),'source_stale')
    value=Bundle(source,digest,heads,changed).resolve(c,read_historical=True)
    save('readable-history',value['visibility']=='historical' and value['semantic_support']=='unreviewed',value)
    reject('revoked-history',lambda:Bundle(source,digest,[],changed).resolve(c,read_historical=True),'source_forbidden')
    reject('changed-catalog',lambda:Bundle(source,'0'*64,heads,heads),'catalog_changed')
    for path in ['../catalog.json','C:/Windows/win.ini','views/../../catalog.json']:
        reject('path-'+path,lambda p=path:local_file(source,p),'invalid_path')
    # Tamper only separately copied bundles; keep every failed input as evidence.
    for name,relative,mode,error,which in [
        ('source-byte','assets/page-01.png','append','source_changed',c),
        ('view-byte','views/page-01-context.png','append','view_changed',c),
        ('swapped-page','assets/page-01.png','swap','source_changed',c),
        ('wrong-rate','assets/audio-01.wav','rate','source_changed',cases[8]['candidate'])]:
        folder=output/'tampered'/name;shutil.copytree(source,folder)
        target=folder/relative
        data=target.read_bytes()
        if mode=='append':data+=b'X'
        elif mode=='swap':data=(folder/'assets/page-02.png').read_bytes()
        else:
            data=bytearray(data);data[24:28]=struct.pack('<I',8000);data[28:32]=struct.pack('<I',16000);data=bytes(data)
        target.write_bytes(data)
        reject(name,lambda f=folder,request=which:Bundle(f,digest,heads,heads).resolve(request),error)
    wav=(source/'assets/audio-01.wav').read_bytes()
    altered=bytearray(wav);altered[24:28]=struct.pack('<I',8000);altered[28:32]=struct.pack('<I',16000)
    a,_=inspect_bytes(wav,'audio');b,_=inspect_bytes(bytes(altered),'audio')
    save('PCM-is-not-clock-identity',a['decoded']['payload_sha256']==b['decoded']['payload_sha256'] and a['decoded_identity_sha256']!=b['decoded_identity_sha256'],{'original':a,'relabeled':b})
    reference={'claim':'P1的A1行VALUE是81','cited_box':[480,440,720,640],'author_reference':'unsupported: 81 belongs to DETAIL; VALUE is18',
               'mechanical_result':next(x['actual'] for x in checks if x['id']=='wrong-column-still-unreviewed'),'model_result':False}
    (output/'semantic-counterexample.json').write_text(json.dumps(reference,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    report={'passed':all(c['passed'] for c in checks),'checks':checks,'count':len(checks),'elapsed_seconds':time.perf_counter()-started,
            'scope':'finite author checks for media identity, pixels and locators; no general semantic verdict','model_runs':0,'optimizer_calls':0,'GPU_used':False,
            'auditory_review':False,'python':sys.version,'input_catalog_sha256':digest,'inputs_sha256':sha((output/'inputs.json').read_bytes())}
    (output/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    files=[{'path':p.relative_to(output).as_posix(),'bytes':len(p.read_bytes()),'sha256':sha(p.read_bytes())} for p in sorted(output.rglob('*')) if p.is_file()]
    (output/'manifest.json').write_text(json.dumps({'files':files},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    return {'passed':report['passed'],'checks':len(checks),'failed':[x['id'] for x in checks if not x['passed']],'output':output.relative_to(ROOT).as_posix()}

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--bundle',required=True);parser.add_argument('--output',required=True);args=parser.parse_args()
    result=run(args.bundle,args.output);print(json.dumps(result,ensure_ascii=False));raise SystemExit(0 if result['passed'] else 1)
