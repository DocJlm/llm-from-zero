"""New bundle, isolated Lab114 workspace, native CPU ASR, and exact citations. No history changes."""
from pathlib import Path
from hashlib import sha256
from tempfile import mkdtemp
import json
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
LAB=ROOT/'labs/114-multimodal-evidence'
BASE=LAB/'results/material-b-bundle-v1'
OLD='0ed362a05cffc429233db2ab72a0c29463fbb8b043d252cfb1c644ab5dc38920'
TASK='trial-denominators'
sys.path.insert(0,str(LAB))
from import_bundle_v1 import make_bundle,write_bundle
from legacy_bridge_v1 import Runtime,obj,AppError
from evidence_v1 import EvidenceError,canonical
from workspace_asr_v1 import ASRWorkspace
from asr_cli_v1 import execute
from whisper_adapter_v1 import DEFAULTS


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def prepare_folder(work,root,choices):
    old=read(BASE/'catalog.json')
    assert sha(BASE/'catalog.json')==OLD
    originals={r['asset_id']:r for r in old['assets']}
    incoming=[]
    for key,row in originals.items():
        if key in choices:
            name,entry=choices[key]
            file=work/entry['folder']/(name+'.wav')
            h=entry['sha256']
            assert h!=row['identity']['sha256']
            provenance='Original course script. Synthetic Piper zh_CN chaowen medium (OHF-Voice CC0, Hi-Fi TTS reader 92 Cori Samuel, NVIDIA CC BY 4.0), 16 kHz PCM. Independent candidate.'
        else:
            assert key in ('B1','B2','B3','B4')
            file=BASE/row['path']
            h=row['identity']['sha256']
            provenance=row['provenance']
        assert sha(file)==h
        incoming.append(dict(asset_id=key,kind=row['kind'],raw=file.read_bytes(),
                             expected_sha256=h,provenance=provenance))
    views=[]
    for row in old['views']:
        view=row['view_id']
        if view.endswith('-full'):
            selector=dict(kind='full')
        elif view=='B1-number':
            selector=dict(kind='image',units='pixel',box=row['transform']['crop'])
        else:
            assert view=='B5-first-second'
            selector=dict(kind='audio',units='sample_frame',interval=[0,16000])
        views.append(dict(source_id=row['source_id'],view_id=view,selector=selector))
    catalog,files=make_bundle(incoming,views)
    bad=0
    for i in (4,5):
        prompt=list(incoming)
        prompt[i]=dict(prompt[i],expected_sha256=old['assets'][i]['identity']['sha256'])
        try:
            make_bundle(prompt,views)
        except EvidenceError as exc:
            assert exc.code=='import_source_digest'
            bad+=1
        else:
            raise AssertionError('A candidate passed under the old hash')
    assert bad==2
    for original,new in zip(old['views'],catalog['views'],strict=True):
        assert original['view_id']==new['view_id']
        if original['source_id'] in choices:
            assert original['source_sha256']!=new['source_sha256']
            if new['view_id']=='B5-first-second':
                assert new['transform']==original['transform']
            else:
                assert new['transform']['end_frame']==choices[new['source_id']][1]['samples']
        else:
            assert original==new
    write_bundle(root/'bundle',catalog,files)
    identity=sha(root/'bundle/catalog.json')
    assert identity!=OLD
    return identity,dict(views=len(views),assets=len(incoming),unchanged_image_views=5,old_digest_rejections=bad)


def run(work):
    assert not work.is_relative_to(ROOT)
    root=Path(mkdtemp(prefix='lab114-',dir=work))
    print('Workspace',root.name,flush=True)
    new=read(HERE/'comparison.json')['selected']
    choices={key:(name,new[name]) for key,name in [('B5','speech-main'),('B6','speech-correction')]}
    digest,counts=prepare_folder(work,root,choices)
    study=root/'study'
    with Runtime(study,initialize=True) as private:
        private.status()
    with ASRWorkspace(study,writable=True,enable=True) as app:
        app.status()
    with Runtime(study,writable=True) as private:
        private.create_task(obj('task_create',task_id=TASK,title='讲解与更正的独立复查',operation_id='fresh-task'))
    with ASRWorkspace(study,writable=True) as app:
        app.adopt_bundle(folder=str(root/'bundle'),catalog_sha256=digest,expected_state_revision=0,operation_id='adopt-new')
    results={}
    for key,(label,clip) in choices.items():
        request=dict(task_id=TASK,bundle_id=digest,view_id=key+'-full',settings=dict(DEFAULTS),
                     operation_id='fresh-asr-'+key)
        args=[study,request,ROOT/'.references/multimodal-audio/whisper/code',ROOT/'.references/part16-audio/tiny.pt']
        first=execute(*args)
        assert first['action']=='executed_once' and first['receipt']['result']['state']=='transcript_ready',first
        run_id=first['receipt']['result']['run_id']
        second=execute(*args)
        assert second['action']=='existing_operation_no_execution'
        assert second['receipt']['result']['run_id']==run_id
        with ASRWorkspace(study,writable=True) as app:
            status=app.read_asr(run_id)
            assert status['visibility']=='current'
            derived=status['derivation']
            assert derived['source_selector']==dict(kind='audio',units='sample_frame',interval=[0,clip['samples']])
            assert status['result']['report']['preflight']['source_identity']['sha256']==clip['sha256']
            prior=work/clip['folder']/'asr'/(label+'.json')
            assert read(prior)['text']==derived['text']
            assert sha(prior)==status['result']['raw_sha256']==derived['asr_response_sha256']
            plan=dict(question='这份转写实际写了哪些字？',route='derived_text',
                      items=[dict(slot_id='T1',view_id=key+'-full',use='text',derivation_id=derived['derivation_id'])],
                      budget=dict(max_items=8,max_image_bytes=1048576,max_text_utf8=8192,max_wire_bytes=65536))

            def prepare(suffix,record):
                return app.prepare(task_id=TASK,bundle_id=digest,plan=plan,derivations=[record],
                                   operation_id='attempt-'+key+'-'+suffix)['result']['attempt_id']

            try:
                prepare('tamper',dict(derived,text=derived['text']+'。'))
            except (AppError,EvidenceError) as exc:
                assert exc.code=='asr_derivation_changed',exc.code
                invalid=exc.code
            else:
                raise AssertionError('Accepted edited ASR output')
            words,other={'B5':('又處於90','6除以90億'),'B6':('六改為七','6改為期')}[key]
            previous=read(HERE.parent/'part16-lab114-speech'/(key+'-response.json'))['text']
            assert words in derived['text'] and other not in derived['text']
            assert other in previous
            for tag,quote in [('original',other),('current',words)]:
                attempt=prepare(tag,derived)
                packet=app.read_attempt(attempt)['packet']
                answer=dict(packet_sha256=packet['packet_sha256'],answer_type='answer',follow_up=None,
                            claims=[dict(text='检查转写里是否出现这串字。',citations=[
                                dict(slot_id='T1',kind='derived_quote',quote=quote)])])
                app.submit_candidate(attempt_id=attempt,raw=canonical(answer),operation_id=tag+'-answer-'+key)
                candidate=app.read_attempt(attempt)['candidate']
                verdict=candidate['check']
                if tag=='original':
                    assert verdict['code']=='quote_not_found'
                    old_rejected=verdict['code']
                else:
                    assert verdict['mechanical_status']=='passed' and len(verdict['citations'])==1
                    citation=verdict['citations'][0]['result']
                    a=derived['text'].index(quote)
                    assert citation['matches_codepoints']==[[a,a+len(quote)]]
                    assert citation['source_location']['source_sample_frames']==[0,clip['samples']]
                    assert citation['time_scope'].startswith('parent_window')
            results[key]=dict(source=clip['sha256'],asr=sha(prior),repeated=second['action'],field_edit=invalid,
                              past_quote=other,past_quote_result=old_rejected,quote=words,
                              bounds=citation['matches_codepoints'],parent=[0,clip['samples']],
                              time_scope=citation['time_scope'],check=verdict['mechanical_status'])
            print(key,words,citation['matches_codepoints'],flush=True)
    with ASRWorkspace(study,writable=True) as app:
        app.set_access(allowed_assets=['B1','B2','B3','B4','B5'],expected_state_revision=1,operation_id='hide-correction')
        assert app.read_asr(run_id)==dict(run_id=run_id,visibility='redacted')
    files=['import_bundle_v1.py','legacy_bridge_v1.py','workspace_asr_v1.py','asr_cli_v1.py','whisper_adapter_v1.py']
    report=dict(program=sha(Path(__file__)),selection=sha(HERE/'comparison.json'),
                scripts={f:sha(LAB/f) for f in files},old=OLD,new=digest,**counts,results=results,
                hidden_correction='redacted',model_inferences=2,answers='local manual checks',
                human_listen_in_this_run=False,published=False)
    assert sha(BASE/'catalog.json')==OLD
    (HERE/'workspace.json').write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=2:
        raise SystemExit('Expected one private directory')
    run(Path(sys.argv[1]).resolve(strict=True))
