"""New-material import/geometry checks and a real same-database source workflow."""
from pathlib import Path
import argparse,base64,copy,io,json,shutil,subprocess,sys,traceback,wave
from PIL import Image
from build_bundle_v1 import LAB,ROOT,new_output
from evidence_v1 import sha,canonical,inspect_bytes
from import_bundle_v1 import make_bundle,write_bundle,import_request
from packet_v4 import full_selector
from workspace_asr_v1 import ASRWorkspace
from legacy_bridge_v1 import Runtime,obj

def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))
def run(output):
    out=new_output(output);checks=[];mat=LAB/'material-b-v1';req=read(mat/'import-request.json')
    sources=['MATERIAL_B_CONTRACT_V1.md','import_bundle_v1.py','make_material_b_v1.py','make_material_b_speech_v1.ps1','probe_import_v1.py']
    (out/'source').mkdir()
    for name in sources:shutil.copyfile(LAB/name,out/'source'/name)
    def good(name,value,details=None):
        checks.append({'id':name,'passed':bool(value),'details':details});assert value,name
    def reject(name,fn,code):
        try:fn()
        except Exception as exc:good(name,getattr(exc,'code',None)==code,{'code':getattr(exc,'code',None)});return
        good(name,False)
    inputs=[{k:v for k,v in a.items() if k!='path'}|{'raw':(mat/a['path']).read_bytes()} for a in req['assets']]
    originals={a['asset_id']:a['raw'] for a in inputs};hashes={p.name:sha(p.read_bytes()) for p in mat.iterdir() if p.is_file()}
    passed=False
    try:
        catalog,files=make_bundle(inputs,req['views']);receipt=write_bundle(out/'bundle',catalog,files)
        good('six_sources_eight_views',receipt['assets']==6 and receipt['views']==8)
        good('source_bytes_exact',all(files[a['path']]==originals[a['asset_id']] for a in catalog['assets']))
        good('catalog_matches_initial_import',receipt['catalog_sha256']==read(LAB/'results/material-b-bundle-v1/build.json')['catalog_sha256'])
        crop=next(v for v in catalog['views'] if v['view_id']=='B1-number');l,t,r,b=crop['transform']['crop']
        with Image.open(io.BytesIO(originals['B1'])) as original,Image.open(io.BytesIO(files[crop['path']])) as small:
            good('crop_pixels_independent_index_oracle',small.size==(r-l,b-t) and all(small.getpixel((x,y))==original.getpixel((l+x,t+y)) for y in range(b-t) for x in range(r-l)))
        clip=next(v for v in catalog['views'] if v['view_id']=='B5-first-second')
        _,source_pcm=inspect_bytes(originals['B5'],'audio');_,view_pcm=inspect_bytes(files[clip['path']],'audio')
        good('audio_sample_bytes_exact',view_pcm==source_pcm[:32000] and clip['identity']['decoded']['frames']==16000)
        for aid in ['B5','B6']:
            meta=inspect_bytes(originals[aid],'audio')[0]['decoded'];good(aid+'_tts_format_duration',meta['rate_hz']==16000 and meta['frames']<=480000,{'frames':meta['frames'],'seconds':meta['frames']/16000,'origin':'SAPI TTS; no listening credit'})
        for name,mutate,code in [
            ('duplicate_asset',lambda a:a.append(copy.deepcopy(a[0])),'duplicate_asset'),
            ('path_like_id',lambda a:a[0].update(asset_id='../escape'),'invalid_id'),
            ('bad_digest',lambda a:a[0].update(expected_sha256='0'*64),'import_source_digest'),
            ('missing_provenance',lambda a:a[0].update(provenance=' '),'invalid_provenance'),
            ('over_asset_count',lambda a:a.extend([copy.deepcopy(a[0])]*11),'import_asset_count')]:
            bad=copy.deepcopy(inputs);mutate(bad);reject(name,lambda a=bad:make_bundle(a,req['views']),code)
        for name,mutate,code in [
            ('duplicate_view',lambda v:v.append(copy.deepcopy(v[0])),'duplicate_view'),
            ('unknown_source',lambda v:v[0].update(source_id='unknown'),'unknown_source'),
            ('crop_outside_image',lambda v:v[0].update(selector={'kind':'image','units':'pixel','box':[0,0,1201,1600]}),'invalid_image_crop'),
            ('boolean_crop_coordinate',lambda v:v[0].update(selector={'kind':'image','units':'pixel','box':[False,0,20,20]}),'invalid_image_crop'),
            ('empty_audio_interval',lambda v:v[4].update(selector={'kind':'audio','units':'sample_frame','interval':[10,10]}),'invalid_audio_crop'),
            ('over_view_count',lambda v:v.extend([copy.deepcopy(v[0])]*57),'import_view_count')]:
            bad=copy.deepcopy(req['views']);mutate(bad);reject(name,lambda v=bad:make_bundle(inputs,v),code)
        rgba=io.BytesIO();Image.new('RGBA',(8,8)).save(rgba,format='PNG');bad=copy.deepcopy(inputs);bad[0].update(raw=rgba.getvalue(),expected_sha256=sha(rgba.getvalue()))
        reject('RGBA_not_silently_converted',lambda:make_bundle(bad,req['views']),'unsupported_image')
        large=copy.deepcopy(inputs);large[0]['raw']=b'x'*(20*1024*1024+1)
        reject('per_file_limit_before_decode',lambda:make_bundle(large,req['views']),'import_file_too_large')
        reject('output_path_guard',lambda:write_bundle(out/'escape-test',catalog,{'../escape.png':b'x'}),'invalid_output_path')
        marker=out/'existing';marker.mkdir();(marker/'keep.txt').write_bytes(b'original')
        reject('existing_output_not_overwritten',lambda:write_bundle(marker,catalog,files),'output_exists');good('existing_marker_preserved',(marker/'keep.txt').read_bytes()==b'original')
        bad_request=copy.deepcopy(req);bad_request['assets'][0]['path']='https://example.com/x.png'
        reject('URL_not_local_file',lambda:import_request(bad_request,mat,out/'url-test'),'invalid_import_path')
        good('failed_validation_created_no_output',not (out/'escape-test').exists() and not (out/'url-test').exists())
        w=out/'workspace'
        with Runtime(w,initialize=True) as old:old.create_task(obj('task_create',task_id='denominator-task',title='用新资料解释分母',operation_id='new-task'))
        with ASRWorkspace(w,writable=True,enable=True) as app:
            app.adopt_bundle(out/'bundle',receipt['catalog_sha256'],0,'adopt-new-material')
            plan={'question':'第一版中，六除以九和六除以十二分别是什么意思？','route':'image','items':[{'slot_id':'I1','view_id':'B1-full','use':'image','derivation_id':None}],
                  'budget':{'max_items':8,'max_image_bytes':1048576,'max_text_utf8':8192,'max_wire_bytes':1048576}}
            prepared=app.prepare('denominator-task',receipt['catalog_sha256'],plan,[],'prepare-new-material')['result'];aid=prepared['attempt_id'];packet=app.model_input(aid)
            raw=canonical({'packet_sha256':packet['packet_sha256'],'answer_type':'answer','claims':[{'text':'六除以九是在已有回答的问题中计算；六除以十二把没有回答的问题保留在分母中。','citations':[{'slot_id':'I1','kind':'image_region','selector':{'kind':'image','units':'pixel','box':[70,580,1120,1080]}}]}],'follow_up':None})
            app.submit_candidate(aid,raw,'authored-new-material');app.save_note(aid,'denominator-note',0,'分母的两种含义','作者控制回答，尚未人工审核','save-new-material')
            saved=app.read_note('denominator-note');media=app.read_media(receipt['catalog_sha256'],'B5-full')
        good('new_material_flow_saved_unreviewed',saved['note']['revision']==1 and saved['note']['review_snapshot']=={'overall':'unreviewed'})
        good('new_audio_back_from_database',media['bytes']==originals['B5'])
        good('provenance_and_answer_key_not_in_prompt',all(k not in canonical(packet['model_input']).decode() for k in ['author-reference','provenance','adopted_from','Microsoft Huihui','speech-scripts']))
        child=subprocess.run([str(ROOT/'.venv-resolution/Scripts/python.exe'),'-X','utf8',str(LAB/'model_cli_v3.py'),'preflight','--workspace',str(w),'--attempt',aid,'--model-dir',str(ROOT/'.references/multimodal-resolution/qwen2-vl-code-v1/model'),'--output',str(out/'qwen-preflight')],cwd=ROOT,capture_output=True,timeout=90)
        (out/'qwen.stdout').write_bytes(child.stdout);(out/'qwen.stderr').write_bytes(child.stderr)
        good('actual_processor_new_chinese_page',child.returncode==0,{'exit_code':child.returncode,'result':json.loads(child.stdout)})
        # Actual CLI import uses a fresh output and its own request-relative source paths.
        child=subprocess.run([sys.executable,'-X','utf8',str(LAB/'import_bundle_v1.py'),'--request',str(mat/'import-request.json'),'--output',str(out/'cli-bundle')],cwd=ROOT,capture_output=True,timeout=30)
        (out/'import.stdout').write_bytes(child.stdout);(out/'import.stderr').write_bytes(child.stderr)
        good('actual_import_cli',child.returncode==0 and json.loads(child.stdout)['result']['catalog_sha256']==receipt['catalog_sha256'])
        good('all_original_material_files_unchanged',hashes=={p.name:sha(p.read_bytes()) for p in mat.iterdir() if p.is_file()})
        passed=True
    except BaseException as exc:
        (out/'failure.txt').write_text(traceback.format_exc(),encoding='utf-8');checks.append({'id':'fatal','passed':False,'error':repr(exc)})
    (out/'report.json').write_text(json.dumps({'passed':passed,'checks':checks,'VLM_generate_runs':0,'ASR_runs':0,'auditory_review':False,'scope':'new original media import and actual source flow; authored answer and no speech score'},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'passed':passed,'checks':len(checks),'output':str(out)}));return 0 if passed else 1

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);args=p.parse_args();raise SystemExit(run(args.output))
