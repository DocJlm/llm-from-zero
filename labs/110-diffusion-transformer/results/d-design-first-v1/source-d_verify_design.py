"""Finite Lab110 D integer/rational/graph checks. No Torch, optimizer, process group or GPU."""
from pathlib import Path
from datetime import datetime,timezone
from fractions import Fraction as F
from collections import Counter
import hashlib,json,math,shutil,traceback

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
OUT=HERE/'results/d-design-first-v1'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def ident(p):
    b=p.read_bytes();return {'path':p.relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def dump(p,obj):p.write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
def verify(r):assert ident(ROOT/r['path'])=={k:r[k] for k in ('path','bytes','sha256')},r['path']
def ordering(graph):
    visited=set();active=[];ordered=[]
    def visit(k):
        if k in active:raise ValueError('cycle: '+' -> '.join(active[active.index(k):]+[k]))
        if k in visited:return
        assert k in graph,k;active.append(k)
        for d in graph[k]:visit(d)
        active.pop();visited.add(k);ordered.append(k)
    for k in graph:visit(k)
    return ordered
def ancestors(graph,key):
    out=set()
    def visit(k):
        for d in graph[k]:
            if d not in out:out.add(d);visit(d)
    visit(key);return out

def main():
    assert not OUT.exists(),'Preserve first-run evidence'
    OUT.mkdir(parents=True)
    report={'started_at':datetime.now(timezone.utc).isoformat(),'scope':'finite declared-input design checks only',
      'sources':[],'checks':[],'artifacts':[],'passed':False,'Torch_imported':False,'model_runs':0,
      'optimizer_steps':0,'process_groups':0,'CUDA_calls':0,'network_requests':0,'old_checks_rerun':False}
    for name in ['D_SPEC_V1.md','d-profiles-v1.json','d-plan-v1.json','d-bindings-v1.json','d-resources-v1.json','d_design.py','d_verify_design.py']:
        p=HERE/name;report['sources'].append(ident(p));shutil.copyfile(p,OUT/('source-'+name))
    def save():dump(OUT/'report.json',report)
    def record(name,result):
        report['checks'].append({'name':name,'passed':True,'result':result});save()
        print(json.dumps({'check':name,'passed':True}),flush=True)
    try:
        profiles=read(HERE/'d-profiles-v1.json');plan=read(HERE/'d-plan-v1.json')
        binding=read(HERE/'d-bindings-v1.json');resource=read(HERE/'d-resources-v1.json')
        b=read(HERE/'b-plan-v1.json');c=read(HERE/'c-plan-v1.json');layout=read(HERE/'b-layout-v1.json')
        for r in binding['sources']:verify(r)
        assert not binding['old_B_C_files_modified']
        assert all(j['status']=='not_started' and j['actual_results'] is None for j in b['jobs']+c['jobs']+plan['jobs'])
        assert all(g['definition_resolved'] and not g['runtime_satisfied'] for g in binding['C_gates'])
        assert binding['B_gate']['definition_resolved'] and not binding['B_gate']['runtime_satisfied']
        record('frozen_B_C_inputs_and_definition_only_runtime_state',{'B_jobs':419,'C_jobs':54,'D_jobs':660,'runtime_satisfied':False})

        env={e['id']:e for e in profiles['environments']};cfg={x['id']:x for x in profiles['training_configs']}
        assert len(env)==11 and len(cfg)==126
        assert Counter(x['precision'] for x in cfg.values())=={'fp32':96,'bf16':15,'fp16':15}
        partitions=[]
        for eid,e in env.items():
            if e['role']!='B_training':continue
            W,m,A=(e[k] for k in ['world_size','microbatch','accumulation']);assert W*m*A==24
            rows=[{'accumulation':a,'rank':r,'slots':list(range((a*W+r)*m,(a*W+r+1)*m))} for a in range(A) for r in range(W)]
            flattened=[i for row in rows for i in row['slots']];assert flattened==list(range(24))
            assert Counter(row['rank'] for row in rows)=={r:A for r in range(W)}
            partitions.append({'environment':eid,'W':W,'m':m,'A':A,'partitions':rows})
        dump(OUT/'training-partitions.json',partitions)
        record('all_training_profiles_cover_each_global_occurrence_once',{'environments':6,'configurations':126,'global_batch':24,'FP32':96,'AMP':30})

        selected=next(p for p in partitions if p['environment']=='B-gpu4')
        sums=[F(0) for _ in range(4)];counts=[0]*4
        for row in selected['partitions']:
            for i in row['slots']:
                if i<17:sums[row['rank']]+=i+1;counts[row['rank']]+=1
        correct=sum(F(4,17)*s for s in sums)/4
        wrong=sum(s/n for s,n in zip(sums,counts))/4
        assert counts==[6,5,3,3] and correct==9 and wrong==F(183,20)
        assert sum(range(1,25))/24==12.5
        record('masked_17_slot_denominator_counterexample',{'rank_valid_counts':counts,'rank_sums':[str(s) for s in sums],
            'correct_gradient_mean':str(correct),'wrong_mean_of_rank_means':str(wrong),'scalar_fixture_not_neural_gradient':True})

        graph={'source_contract':[]}
        for prefix,source in [('B:',b),('C:',c)]:
            for j in source['jobs']:graph[prefix+j['id']]=[prefix+d for d in j['depends_on']]
        for j in plan['jobs']:graph[j['id']]=list(j['depends_on'])
        for key,deps in binding['additional_dependencies_canonical_paths'].items():graph[key].extend(deps)
        order=ordering(graph);assert len(graph)==1134 and len(order)==1134
        assert len(set(order))==len(order)
        dump(OUT/'combined-job-order.json',{'virtual_roots':['source_contract'],'job_nodes':1133,'order':order})
        byid={j['id']:j for j in plan['jobs']}
        assert len(byid)==660 and dict(Counter(j['group'] for j in plan['jobs']))==plan['counts_by_group']
        assert 'C:metric-H-full-256-seed0' not in ancestors(graph,'D11-E10000-256')
        assert 'D10-H-256-gpu1' not in ancestors(graph,'C:G02')
        assert 'D08-canonical-101' not in ancestors(graph,'B:cache-101')
        assert 'B:train-fixed-D64-L4-P2-101' not in ancestors(graph,'D05-D64-L4-P2--B-cpu-full--fp32')
        record('merged_1133_job_graph_has_no_bootstrap_cycle',{'jobs':1133,'virtual_roots':1,'D_groups':plan['counts_by_group']})

        rejected=[]
        for key,dep in [('B:cache-101','D08-canonical-101'),('C:G02','D10-H-256-gpu1')]:
            altered={k:list(v) for k,v in graph.items()};altered[key].append(dep)
            try:ordering(altered)
            except ValueError as exc:rejected.append({'added_dependency':[key,dep],'error':str(exc)})
        assert len(rejected)==2
        cpu_graph={k:list(v) for k,v in graph.items()}
        for g in binding['C_bootstrap_environment_instances']['replace_for_selected_environment']:
            cpu_graph['C:'+g]=['D01-C-cpu1' if d=='D01-C-gpu1' else d for d in cpu_graph['C:'+g]]
        ordering(cpu_graph)
        a=ancestors(cpu_graph,'D10-P-256-cpu1')
        assert 'D01-C-cpu1' in a and not any(k.startswith('D01-C-gpu') for k in a)
        dump(OUT/'bootstrap-negative-cases.json',{'rejected':rejected,'CPU_P_ancestors':sorted(a),
            'scope':'CPU P resource subgraph only; H and G05 retain GPU requirements'})
        record('wrong_cycle_edges_rejected_and_CPU_P_bootstrap_independent',{'negative_edges':2,'CPU_P_requires_GPU':False,'actual_process_groups':0})

        baseline={j['id']:j for j in b['jobs'] if j['kind'] in ('first_stage_train','denoiser_train')}
        aliases=plan['aliases'];assert len(aliases)==66 and len({a['target'] for a in aliases})==66
        assert {a['target'][2:] for a in aliases}==set(baseline)
        for a in aliases:
            source=baseline[a['target'][2:]];assert a['updates']==source['updates']
            assert cfg[a['config']]['environment']=='B-cpu-full' and cfg[a['config']]['precision']=='fp32'
        fits=[j for j in plan['jobs'] if j['group']=='D06']
        assert len(fits)==62 and Counter(j['stage'] for j in fits)=={'first_stage':5,'denoiser':57}
        assert sum(j['updates'] for j in fits)==243000 and sum(a['updates'] for a in aliases)==338301
        assert sum(j['updates'] for j in fits if j['cohort']=='own_GPU_AE')==16000
        for j in fits:
            if j['cohort']=='own_GPU_AE':assert j['cache'].startswith('D08-e2e-cache-')
            elif j['representation']=='LAT':assert j['cache']=='B:cache-101'
        diagnostics=96*8+126*40+30*8+126*180+6*228
        assert diagnostics==30096==sum(j.get('optimizer_updates',0) for j in plan['jobs'])
        record('full_learning_aliases_and_diagnostic_clocks_separated',{'B_aliases':66,'B_updates':338301,
            'new_full_trainings':62,'new_full_updates':243000,'unique_full_updates':581301,'diagnostic_updates':diagnostics,
            'own_GPU_AE_denoisers':4,'no_alias_to_cpu_accum':True})

        # Synthetic phase-state transitions, not GradScaler execution.
        state={'batches_created':0,'attempts':0,'successful':0,'optimizer':0,'EMA':0,'scaler_updates':0}
        for outcomes in [['overflow','finite'],['finite']]:
            state['batches_created']+=1
            for outcome in outcomes:
                state['attempts']+=1;state['scaler_updates']+=1
                if outcome=='finite':state['successful']+=1;state['optimizer']+=1;state['EMA']+=1;break
        assert state=={'batches_created':2,'attempts':3,'successful':2,'optimizer':2,'EMA':2,'scaler_updates':3}
        def can_commit(rank_rows,W):
            return (set(rank_rows)==set(range(W)) and len({r['step'] for r in rank_rows.values()})==1
                    and all(r['hash_valid'] and r['whole_window'] and r['finite_after_step'] for r in rank_rows.values()))
        good={i:{'step':7,'hash_valid':True,'whole_window':True,'finite_after_step':True} for i in range(4)}
        assert can_commit(good,4)
        bad=[]
        for mutation in ['missing_rank','bad_hash','partial_window','different_step','nonfinite_after_step']:
            case={i:dict(v) for i,v in good.items()}
            if mutation=='missing_rank':case.pop(3)
            elif mutation=='bad_hash':case[2]['hash_valid']=False
            elif mutation=='partial_window':case[1]['whole_window']=False
            elif mutation=='different_step':case[0]['step']=8
            else:case[3]['finite_after_step']=False
            assert not can_commit(case,4);bad.append(mutation)
        record('synthetic_retry_clock_and_commit_counterexamples',{'state':state,'rejected_cases':bad,
            'GradScaler_executed':False,'real_recovery_tested':False})

        inference=[]
        for N,batch,label in [(1024,32,'B'),(32,8,'P_diag'),(50000,8,'P_full')]:
            canonical=[list(range(i,min(i+batch,N))) for i in range(0,N,batch)]
            digest=hashlib.sha256(json.dumps(canonical,separators=(',',':')).encode()).hexdigest()
            for W in (1,2,4):
                owned={r:[(k,ids) for k,ids in enumerate(canonical) if k%W==r] for r in range(W)}
                merged=sorted((k,ids) for rows in owned.values() for k,ids in rows)
                assert [ids for _,ids in merged]==canonical
                slots=[i for _,ids in merged for i in ids];assert slots==list(range(N))
                inference.append({'protocol':label,'N':N,'batch':batch,'W':W,'canonical_batch_sha256':digest,
                    'rank_batch_counts':{str(r):len(rows) for r,rows in owned.items()},
                    'rank_slot_counts':{str(r):sum(len(ids) for _,ids in rows) for r,rows in owned.items()}})
        dump(OUT/'canonical-inference-partitions.json',inference)
        record('whole_batch_partition_invariance_and_full_50000_coverage',{'cases':9,'B_slots':1024,'P_full_slots':50000,
            'same_batch_membership_and_order':True,'actual_Torch_noise_draws':0})

        historical=[]
        for W,expected in [(1,72),(2,80),(4,96)]:
            N=70;m=8;batch=W*m;actual=((N+batch-1)//batch)*batch
            rows={r:[] for r in range(W)}
            for total in range(0,actual,batch):
                for r in range(W):rows[r].extend(i*W+r+total for i in range(m))
            assert actual==expected and sorted(i for v in rows.values() for i in v)==list(range(actual))
            assert sorted(i for v in rows.values() for i in v if i<N)==list(range(70))
            historical.append({'W':W,'requested':70,'actual':actual,'extra':actual-70,'rank_indices':rows,
                               'example_global_seed_3_rank_seeds':[3*W+r for r in range(W)]})
        dump(OUT/'H-tail-partitions.json',historical)
        record('author_H_tail_cost_is_not_discarded',{'actual_counts':[72,80,96],'extra_counts':[2,10,26],
            'different_W_not_claimed_paired_noise':True})

        pairs=[([0,2],2),([10,12,14,16],4)]
        parts=[]
        for values,n in pairs:
            mean=F(sum(values),n);M2=sum((F(x)-mean)**2 for x in values);parts.append((n,mean,M2))
        n1,m1,s1=parts[0];n2,m2,s2=parts[1];n=n1+n2;mean=m1+(m2-m1)*F(n2,n)
        M2=s1+s2+(m2-m1)**2*F(n1*n2,n);variance=M2/n
        assert mean==9 and variance==F(107,3)
        bad_weighted=(s1+s2)/n;assert bad_weighted==F(11,3)
        record('cache_statistic_merge_keeps_between_partition_variance',{'mean':str(mean),'variance':str(variance),
            'wrong_weighted_within_variance':str(bad_weighted),'canonical_B_two_pass_stays_authoritative':True})

        expected_P={'AE':(layout['first_stage']['trainable_parameters'],0)}
        expected_P.update({m['id']:(sum(v['elements'] for v in m['layout']['variables'] if v['trainable']),
                                  sum(v['elements'] for v in m['layout']['variables'] if not v['trainable'])) for m in layout['models']})
        for row in resource['B_states']:
            P,fixed=expected_P[row['model']];ae=row['model']=='AE'
            runtime=4*P+4*P+4*P+4*P+(0 if ae else 4*P+8*fixed)
            assert row['training_state_tensor_lower_bytes']==runtime
            assert row['checkpoint_tensor_payload_lower_bytes']==runtime-4*P
            for W in (1,2,4):assert row['ring_sent_bytes_per_rank'][str(W)]==F(2*(W-1),W)*4*P
            assert row['actual_peak_bytes'] is None
        assert resource['C_DiT_inference_weight_tensor_lower_bytes']=={'256':2700518528,'512':2704057472}
        record('state_and_ring_tensor_arithmetic_not_peak_measurements',{'B_models':16,
            'C_DiT_weight_tensor_bytes':resource['C_DiT_inference_weight_tensor_lower_bytes'],
            'VAE_actual_parameter_count':None,'measured_peaks':None})

        # K=13 and M=17 below are explicitly synthetic dimensions, not the unread Inception/reference schemas.
        storage=[];K=13;M=17
        for row in resource['C_storage']:
            R=row['resolution'];N=50000;latent=N*4*(R//8)**2*4;pixels=N*R*R*3
            feature=N*(2048+K)*4;stats=8*(2048**2+2048+K*K+K);metadata=512*1024**2
            payload=2*latent+2*pixels+feature+stats+metadata
            poly=row['sample_and_metric_payload_plus_metadata_polynomial']
            assert payload==poly['constant']+poly['K']*K+poly['K_squared']*K*K
            assert row['redecode_and_metric_constant']==poly['constant']-2*latent
            reservation=(5*payload+3)//4+2*1024**3
            storage.append({'R':R,'fixture_K':K,'payload_plus_metadata':payload,'policy_reservation':reservation,
                'initial_noise_bytes':latent,'final_latent_bytes':latent,'actual_K':None})
        assert 4*10000*max(50000,M)==2000000000
        assert 4*1024*max(50000,M)==204800000
        dump(OUT/'resource-arithmetic.json',{'storage_fixture':storage,'PR_fixture_reference_count':M,
             'PR_original_distance_buffer':2000000000,'PR_candidate_distance_buffer':204800000,
             'actual_reference_count':None,'actual_spatial_dimension':None,'measured_resources':None})
        record('disk_keeps_initial_and_final_latents_and_both_pixel_copies',{'synthetic_dimensions_only':True,
            'storage':storage,'partition_copy_can_double_distance_buffer':True,'policy_is_not_proven_upper_bound':True})

        perf=[j for j in plan['jobs'] if j['group'] in ('D09','D10')]
        outputs=sum(j['images_per_repeat']*j['repetitions'] for j in perf)
        branches=sum(j['images_per_repeat']*j['repetitions']*j['steps']*j['branches'] for j in perf)
        calls=sum(j['images_per_repeat']//j['batch']*j['repetitions']*j['steps'] for j in perf)
        warm_calls=sum(j['world_size']*10*len(j['warmup_model_branches']) for j in perf)
        warm_samples=sum(j['world_size']*10*j['batch']*sum(j['warmup_model_branches']) for j in perf)
        dw_calls=sum(j['world_size']*10*j['warmup_decoder_variants'] for j in perf)
        dw_images=sum(j['world_size']*10*j['warmup_decoder_variants']*j['batch'] for j in perf)
        assert (outputs,branches,calls)==(186072,24459360,422790)
        assert (warm_calls,warm_samples,dw_calls,dw_images)==(2760,120400,1620,37920)
        evals=[j for j in plan['jobs'] if j['group']=='D07']
        assert Counter(j['kind'] for j in evals)=={'reconstruct':5,'denoising_diagnostic':57,'quality_sample':57}
        assert sum(j.get('sample_forwards',0) for j in evals)==933888
        assert sum(j['images'] for j in evals if j['kind']=='quality_sample')==58368
        record('quality_counts_profile_repeats_and_warmups_are_separate',{'quality_samples':58368,
            'profile_repeated_outputs':outputs,'profile_branch_samples':branches,'profile_API_calls':calls,
            'model_warmup_calls':warm_calls,'model_warmup_samples':warm_samples,'decoder_warmup_calls':dw_calls,'decoder_warmup_images':dw_images})

        assert not (HERE/'results/d-runs-v1').exists()
        report['artifacts']=[ident(p) for p in sorted(OUT.iterdir()) if p.is_file() and p.name!='report.json']
        report['passed']=True;report['finished_at']=datetime.now(timezone.utc).isoformat();save()
        print(json.dumps({'passed':True,'groups':len(report['checks']),'report':ident(OUT/'report.json')}),flush=True)
    except Exception as exc:
        report['error']={'type':type(exc).__name__,'message':str(exc),'traceback':traceback.format_exc()};save();raise

if __name__=='__main__':main()
