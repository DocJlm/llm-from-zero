"""Finite C design/statistics/NPZ checks, without TensorFlow graphs or any model weights.

Selected original ADM methods/classes are extracted from the fixed, locally read source.
Source and MIT notice: C_SOURCES_V1.md and licenses/guided-diffusion-MIT.txt.
No whole evaluator import or download function is executed.
"""
from pathlib import Path
from datetime import datetime,timezone
from collections import Counter
from abc import ABC,abstractmethod
from contextlib import contextmanager
from typing import Optional,Iterable,Tuple
import ast,hashlib,io,json,math,platform,shutil,traceback,warnings,zipfile
import numpy as np
from scipy import linalg
import scipy

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
OUT=HERE/'results/c-design-first-v1'

def ident(p):
    b=p.read_bytes();return {'path':p.relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def verify(row):assert ident(ROOT/row['path'])=={k:row[k] for k in ('path','bytes','sha256')},row['path']

def main():
    assert not OUT.exists(), 'Preserve first-run evidence'
    OUT.mkdir(parents=True)
    report={'started_at':datetime.now(timezone.utc).isoformat(),'scope':'design and synthetic statistics/NPZ helper checks only',
      'environment':{'python':platform.python_version(),'numpy':np.__version__,'scipy':scipy.__version__},
      'sources':[],'checks':[],'artifacts':[],'passed':False,
      'model_instances':0,'model_weight_loads':0,'training_updates':0,'TensorFlow_imported':False,
      'feature_extractions':0,'real_image_metrics':None,'gpu_used':False,'old_A_or_B_checks_rerun':False}
    for name in ['C_SPEC_V1.md','C_SOURCES_V1.md','c-sources-v1.json','c-plan-v1.json','c-contract-v1.json','c_design.py','c_verify_design_v1.py']:
        p=HERE/name;report['sources'].append(ident(p));shutil.copyfile(p,OUT/('source-'+name))
    def save():
        (OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    def record(name,result):
        report['checks'].append({'name':name,'passed':True,'result':result});save()
        print(json.dumps({'check':name,'passed':True}),flush=True)
    try:
        plan=read(HERE/'c-plan-v1.json');contract=read(HERE/'c-contract-v1.json');sources=read(HERE/'c-sources-v1.json')
        for row in contract['bindings']+[plan['spec'],plan['sources']]:verify(row)
        assert sources['weight_dataset_feature_body_downloads']==0 and sources['actual_model_results'] is None
        for r in sources['software_licenses']:
            verify(r['source']);verify(r['copy']);assert (ROOT/r['source']['path']).read_bytes()==(ROOT/r['copy']['path']).read_bytes()
        for model in sources['VAE']:
            for weight in model['weights']:assert weight['downloaded'] is False and weight['downloaded_body_sha256'] is None
        record('frozen_C_sources_and_licenses',{'source_catalog_bound':True,'weight_reference_and_graph_bodies_read':0,'licenses':3})

        jobs=plan['jobs'];byid={j['id']:j for j in jobs};assert len(byid)==len(jobs)==54
        visited=set();pending=set()
        def visit(key):
            assert key not in pending
            if key in visited:return
            pending.add(key)
            for dep in byid[key]['depends_on']:assert dep in byid;visit(dep)
            pending.remove(key);visited.add(key)
        for key in byid:visit(key)
        assert all(j['status']=='not_started' and j['actual_results'] is None for j in jobs)
        assert not contract['runtime_satisfied'] and not plan['runtime_gate_satisfied']
        assert all(not g['definition_complete'] and not g['runtime_satisfied'] for g in contract['cross_D_gates'])
        def ancestors(key):
            result=set()
            for dep in byid[key]['depends_on']:result.add(dep);result.update(ancestors(dep))
            return result
        assert 'G03' not in ancestors('G02') and 'G08' not in ancestors('H-full-256-seed0')
        assert 'G07' not in ancestors('G04') and 'G08' not in ancestors('G04')
        kinds=Counter(j['kind'] for j in jobs);assert dict(kinds)==plan['job_counts_by_kind']
        record('DAG_and_independent_resolution_gates',{'jobs':54,'kinds':dict(kinds),'all_not_started':True,'D_definitions_pending':True})

        # Independently count the declared protocol matrix, including decoder reuse and both resume paths.
        h_full_calls=4*(50000//8)*250;h_full_branches=4*50000*250*2
        p_full_calls=4*(50000//8)*250;p_full_branches=50000*250*(2+1+2+2)
        diagnostic_steps=[250,250,250,250,50,250,250,1000,250]
        diagnostic_branches=[2,1,2,2,2,2,2,2,2]
        d_calls=2*4*sum(diagnostic_steps)
        d_branches=2*32*sum(s*b for s,b in zip(diagnostic_steps,diagnostic_branches))
        calls=h_full_calls+p_full_calls+2*250+d_calls+2*2*250
        branches=h_full_branches+p_full_branches+2*8*250*2+d_branches+2*16*250*2
        total=plan['totals']
        assert calls==total['network_api_calls']==12523900
        assert branches==total['branch_sample_evaluations']==187866400
        assert 400000+16+18*32+32==total['denoised_slots']==400624
        assert 450000+16+20*32+32==total['decoded_slots']==450688
        assert 450000+16+22*32+32==total['output_slots']==450752
        assert 400000*256*256*3+50000*512*512*3==total['full_rgb_uint8_raw_bytes']==117964800000
        assert 22*32*2==total['planned_human_records']==1408
        metrics=[j for j in jobs if j['kind']=='metric'];assert len(metrics)==9
        assert all(j['sample_images']==50000 and j['reference_images'] is None for j in metrics)
        for j in jobs:
            if j['kind'] in ('decode','requantize'):assert j['denoised_slots']==j['network_api_calls']==0 and j['reuse'] in byid
        record('independent_operation_and_output_accounting',{'network_calls':calls,'branch_samples':branches,
            'denoised':total['denoised_slots'],'decoded':total['decoded_slots'],'outputs':total['output_slots'],
            'full_metric_sample_images':450000,'raw_full_uint8_bytes':117964800000,'human_records':1408})

        p={p['id']:p for p in plan['protocols']}
        assert len(p)==11
        assert p['P00']['respacing']==p['P05']['respacing']=='250'
        assert p['P00']['updater']=='ddpm' and p['P05']['updater']=='ddim'
        assert p['P06']['respacing']=='ddim250' and p['P06']['updater']=='ddim'
        assert [p[k]['guided_epsilon_channels'] for k in ['P00','P01','P02','P03']]==[3,0,4,4]
        assert p['P02']['cfg_scale']==1.5 and p['P03']['cfg_scale']==1.375
        assert contract['sample_archive']['forbidden_keys']==['mu','sigma','mu_s','sigma_s']
        assert contract['paired_noise']['model_or_CFG_in_seed'] is False
        record('one_factor_protocols_and_unknown_reference_schema',{'P_protocols':11,'P05_changes_updater_only':True,
          'P06_changes_retained_grid':True,'full_reference_count_not_invented':True,'sampling_helpers_executed':False})

        evaluator=ROOT/'.references/multimodal-dit/c-sources-v1/guided-diffusion/evaluations/evaluator.py'
        acquisition=read(ROOT/'research/manifests/multimodal-dit-c-sources-v1.json')
        expected=next(r for r in acquisition['files'] if r['path']==evaluator.relative_to(ROOT).as_posix());verify(expected)
        tree=ast.parse(evaluator.read_text('utf-8'))
        names={'FIDStatistics','NpzArrayReader','BatchIterator','StreamingNpzArrayReader','MemoryNpzArrayReader',
               'open_npz_array','_read_bytes','_open_npy_file'}
        nodes=[n for n in tree.body if isinstance(n,(ast.ClassDef,ast.FunctionDef)) and n.name in names]
        assert len(nodes)==len(names)
        cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Evaluator')
        methods=[n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name in {'read_statistics','compute_statistics'}]
        assert len(methods)==2
        shell=ast.ClassDef(name='StatisticsMethodsOnly',bases=[],keywords=[],body=methods,decorator_list=[],type_params=[])
        module=ast.fix_missing_locations(ast.Module(body=nodes+[shell],type_ignores=[]))
        ns={'np':np,'linalg':linalg,'warnings':warnings,'ABC':ABC,'abstractmethod':abstractmethod,
            'contextmanager':contextmanager,'Optional':Optional,'Iterable':Iterable,'Tuple':Tuple,'io':io,'zipfile':zipfile}
        exec(compile(module,str(evaluator),'exec'),ns)
        report['extracted_source']=ident(evaluator)
        report['extracted_units']=sorted(names)+['Evaluator.read_statistics','Evaluator.compute_statistics']
        FID=ns['FIDStatistics']
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter('always')
            a=FID(np.array([0.,0.]),np.diag([1.,4.]));b=FID(np.array([1.,2.]),np.diag([4.,9.]))
            score=float(a.frechet_distance(b));self_score=float(a.frechet_distance(a))
            assert abs(score-7)<1e-12 and abs(self_score)<1e-12
            rejected=False
            try:FID(np.zeros(2),np.diag([-1.,1.])).frechet_distance(FID(np.zeros(2),np.eye(2)))
            except ValueError:rejected=True
            assert rejected
        record('original_FID_statistics_on_synthetic_two_dimensions',{'expected_FID':7,'actual_FID':score,
          'self_FID':self_score,'invalid_complex_covariance_rejected':rejected,
          'warnings':[str(w.message) for w in caught],'not_a_model_quality_measurement':True})

        pixels=np.arange(4*3*5*3,dtype=np.uint8).reshape(4,3,5,3)
        np.savez(OUT/'fixture-c-order.npz',arr_0=pixels)
        np.savez(OUT/'fixture-fortran.npz',arr_0=np.asfortranarray(pixels))
        readers=[]
        for name in ['fixture-c-order.npz','fixture-fortran.npz']:
            with ns['open_npz_array'](str(OUT/name),'arr_0') as reader:
                readers.append(type(reader).__name__);batches=list(reader.read_batches(3))
                assert [len(x) for x in batches]==[3,1]
                assert np.array_equal(np.concatenate(batches),pixels) and reader.remaining()==0
        assert readers==['StreamingNpzArrayReader','MemoryNpzArrayReader']
        (OUT/'fixture-truncated.npz').write_bytes((OUT/'fixture-c-order.npz').read_bytes()[:32])
        rejected=False
        try:
            with ns['open_npz_array'](str(OUT/'fixture-truncated.npz'),'arr_0') as reader:reader.read_batch(3)
        except zipfile.BadZipFile:rejected=True
        assert rejected
        st=ns['StatisticsMethodsOnly']();features=np.array([[0.,1.],[1.,2.],[2.,0.],[3.,3.]])
        fake_mu=np.array([30.,40.]);fake_sigma=np.eye(2)
        np.savez(OUT/'fixture-injected-statistics.npz',arr_0=pixels,mu=fake_mu,sigma=fake_sigma,mu_s=fake_mu,sigma_s=fake_sigma)
        raw=st.read_statistics(str(OUT/'fixture-c-order.npz'),(features,features))
        injected=st.read_statistics(str(OUT/'fixture-injected-statistics.npz'),(features,features))
        assert np.array_equal(raw[0].mu,features.mean(0)) and np.array_equal(injected[0].mu,fake_mu)
        assert not np.array_equal(raw[0].mu,injected[0].mu)
        record('original_NPZ_streaming_fallback_and_cached_statistics_precedence',{'readers':readers,
            'batch_lengths':[3,1],'truncated_archive_rejected':True,'original_reader_trusts_supplied_mu':True,
            'contract_forbids_these_keys_in_generated_sample_archive':True,'image_source':'original finite integer fixture'})

        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter('always');has_alias=hasattr(np,'bool')
        alias_uses=sum(isinstance(n,ast.Attribute) and isinstance(n.value,ast.Name) and n.value.id=='np' and n.attr=='bool' for n in ast.walk(tree))
        assert alias_uses==2
        assert contract['environment_targets']['evaluation']['numpy']=='1.23.5'
        record('legacy_alias_is_a_runtime_gate_not_silently_patched',{'original_np_bool_uses':alias_uses,
            'current_numpy':np.__version__,'current_has_alias':has_alias,'warnings':[str(w.message) for w in caught],
            'planned_evaluation_environment_executed':False,'TensorFlow_loaded':False})

        labels=read(ROOT/'research/manifests/multimodal-dit-c-labels-v1.json')
        mismatch=[r for r in labels['selected'] if not r['synset_matches']]
        assert [r['class_id'] for r in mismatch]==[360,417]
        assert labels['publisher_MD5_verified'] and labels['remaining_992_human_read'] is False
        selected=sources['selected_demo_classes'];assert selected==labels['selected']
        assert [r['class_id'] for r in selected]==contract['class_ids']
        record('adopted_eight_class_mapping_preserves_ids_and_records_two_conflicts',{'conflicting_ids':[360,417],
            'adopted_synsets':[r['adopted_synset'] for r in mismatch],'old_source_modified':False})
        report['artifacts']=[ident(p) for p in sorted(OUT.iterdir()) if p.is_file() and p.name!='report.json']
        report['passed']=True;report['finished_at']=datetime.now(timezone.utc).isoformat();save()
        print(json.dumps({'passed':True,'checks':len(report['checks']),'report':ident(OUT/'report.json')}),flush=True)
    except Exception as exc:
        report['error']={'type':type(exc).__name__,'message':str(exc),'traceback':traceback.format_exc()};save();raise

if __name__=='__main__':main()
