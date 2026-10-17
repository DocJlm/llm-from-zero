"""Verify D protocol arithmetic and graph bindings; stdlib only, no processes/models."""
from pathlib import Path
from datetime import datetime,timezone
from fractions import Fraction as F
from collections import Counter
import argparse,hashlib,json,math,platform,shutil,traceback

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
FREEZE=ROOT/'research/latent-image-d-design-freeze-v1.json'


def read(p):return json.loads(p.read_bytes())


def ident(p):
    b=p.read_bytes();name=p.relative_to(ROOT).as_posix() if p.is_relative_to(ROOT) else p.as_posix()
    return dict(path=name,bytes=len(b),sha256=hashlib.sha256(b).hexdigest())


def dump(p,obj):
    with p.open('x',encoding='utf-8') as f:json.dump(obj,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')


def topological(graph):
    graph={k:set(v) for k,v in graph.items()};order=[]
    assert all(v<=graph.keys() for v in graph.values())
    while graph:
        ready=sorted(k for k,v in graph.items() if not v)
        if not ready:break
        order.extend(ready)
        for k in ready:del graph[k]
        for deps in graph.values():deps.difference_update(ready)
    return order,graph


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--out',required=True);args=parser.parse_args()
    out=Path(args.out).resolve()
    if out.exists():parser.error('output exists; use a fresh directory')
    freeze=read(FREEZE)
    for r in freeze['files']:
        if ident(ROOT/r['path'])!=r:parser.error('frozen source changed: '+r['path'])
    out.mkdir(parents=True);checks=[]
    report=dict(started_at=datetime.now(timezone.utc).isoformat(),environment=dict(python=platform.python_version(),stdlib_only=True),
        source_freeze=ident(FREEZE),checks=checks,passed=False,model_runs=0,optimizer_steps=0,
        process_groups_started=0,CUDA_calls=0,network_access=False,prior_labs_rerun=False)
    def check(name,value,**evidence):
        checks.append(dict(name=name,passed=bool(value),**evidence))
        if not value:raise AssertionError(name)
    try:
        p=read(HERE/'d-profiles-v1.json');plan=read(HERE/'d-plan-v1.json');bindings=read(HERE/'d-bindings-v1.json')
        profiles=p['training'];by_profile={r['id']:r for r in profiles};jobs=plan['jobs'];by_job={j['id']:j for j in jobs}
        b=read(HERE/'b-plan-v1.json');c=read(HERE/'c-plan-v1.json');by_b={j['id']:j for j in b['jobs']}
        check('53 profiles preserve specified precision/device coverage',len(by_profile)==53 and
            sum(r['precision']=='fp32' for r in profiles)==35 and sum(r['precision']=='bf16' for r in profiles)==9 and
            sum(r['precision']=='fp16' for r in profiles)==9 and len(p['environments'])==9 and len(p['inference'])==20)
        check('every profile retains global batch24',all(r['world']*r['microbatch']*r['accumulation']==24 for r in profiles))
        groups=Counter(j['group'] for j in jobs)
        check('all250 jobs and B/C states remain unstarted',len(by_job)==250 and groups==dict(D01=9,D02=35,D03=53,D04=18,D05=53,D06=48,D07=20,D08=9,D09=3,D10=2) and
            all(j['status']=='not_started' and j['actual_results'] is None for j in jobs+b['jobs']+c['jobs']),groups=dict(groups))
        order,remaining=topological({j['id']:j['depends_on'] for j in jobs})
        check('internal250-job graph is acyclic',not remaining and len(order)==250)
        graph={**{'B/'+j['id']:{'B/'+d for d in j['depends_on']} for j in b['jobs']},
               **{'C/'+j['id']:{'C/'+d for d in j['depends_on']} for j in c['jobs']},
               **{'D/'+j['id']:{'D/'+d for d in j['depends_on']} for j in jobs}}
        for j in jobs:
            graph['D/'+j['id']].update(x.replace('Lab109-B/','B/').replace('Lab109-C/','C/') for x in j['external_prerequisites'])
        for alias in bindings['aliases']:
            canonical='B/'+alias['canonical_B_job'];dj='D/'+alias['d_job']
            graph[canonical].update('D/'+dep for dep in by_job[alias['d_job']]['depends_on'])
            graph[dj].add(canonical)
        gate=bindings['external_gates'][0]
        for env,g in gate['per_execution_profile'].items():
            graph['GATE/C-'+env]={'D/'+x for x in g['required_D_reports']}|{'C/'+x for x in g['required_C_reports']}
        for j in c['jobs']:
            if j.get('external_gate')==gate['id']:graph['C/'+j['id']].add('GATE/C-gpu1')
        merged_order,remaining=topological(graph)
        check('B/C/D aliases and C gate have no cross-table dependency cycle',not remaining and len(merged_order)==452,nodes=len(graph))
        partition={}
        for r in profiles:
            key=r['env'];w,m,a=r['world'],r['microbatch'],r['accumulation']
            if key in partition:continue
            rows=[dict(accum=i,rank=rank,slots=list(range((i*w+rank)*m,(i*w+rank+1)*m))) for i in range(a) for rank in range(w)]
            flat=[s for row in rows for s in row['slots']]
            assert sorted(flat)==list(range(24)) and len(set(flat))==24
            assert all(row['rank']==(s//m)%w and row['accum']==s//(w*m) for row in rows for s in row['slots'])
            partition[key]=dict(world=w,micro=m,accum=a,rows=rows)
        check('five topologies give every global occurrence exactly one owner',len(partition)==5,topologies=list(partition))
        repeated_ids=[i%3 for i in range(24)]
        check('data replacement duplicates do not imply ownership duplicates',len(set(repeated_ids))==3 and len(repeated_ids)==24,
            authored_source_ids=repeated_ids,unique_occurrences=24)
        aliases=bindings['aliases'];full=[j for j in jobs if j['group']=='D06']
        for a in aliases:
            src=by_b[a['canonical_B_job']];dj=by_job[a['d_job']]
            assert src['seed']==a['seed']==dj['seed'] and src['optimizer_updates']==a['updates']==dj['full_updates']
            assert src['batch']==a['global_batch']==24 and a['run_once']
        check('21 full-training aliases resolve to matching existing B jobs',len(aliases)==21 and len({x['canonical_B_job'] for x in aliases})==21,
            canonical_jobs=[a['canonical_B_job'] for a in aliases])
        full_updates=sum(j['full_updates'] for j in full);alias_updates=sum(a['updates'] for a in aliases)
        check('full budgets count shared work once',full_updates==222000 and alias_updates==99000 and full_updates-alias_updates==123000,
            registered=full_updates,already_registered_in_B=alias_updates,additional=full_updates-alias_updates,
            presentations=sum(j['presentations'] for j in full))
        check('new complete-run quality slots are explicit',sum(j['extra_reconstruction_slots'] for j in full)==12672 and
            sum(j['extra_generation_slots'] for j in full)==43008,new_reconstruction=12672,new_generation=43008)
        diagnostic=sum(j.get('diagnostic_updates',0) for j in jobs)
        check('diagnostic budgets separate dual-optimizer phases',diagnostic==35*4+53*40+18*4+53*180+3*88+2*224==12584,
            single_optimizer_updates=12320,dual_optimizer_updates=264,total=diagnostic)
        infjobs=[j for j in jobs if j['group']=='D07']
        inf_totals={k:sum(j[k] for j in infjobs) for k in ['measurement_slots','branch_example_evals','forward_API_calls','warmup_API_calls']}
        check('inference repeats and warmup are separate from quality samples',inf_totals==dict(measurement_slots=148224,
            branch_example_evals=18951168,forward_API_calls=304512,warmup_API_calls=1200),totals=inf_totals)
        inference_owners={}
        for r in p['inference']:
            w=r['world'];n=r['slots'];m=r['batch'];batches=[list(range(i,min(i+m,n))) for i in range(0,n,m)]
            assignments=[dict(batch_id=i,rank=i%w,slots=batch) for i,batch in enumerate(batches)]
            assert len(batches)==r['canonical_batches'] and sorted(s for row in assignments for s in row['slots'])==list(range(n))
            inference_owners[r['id']]=assignments
        check('diagnostic inference preserves canonical batch membership',len(inference_owners)==20)
        full_class_batches=[list(range(cls*50+j,min(cls*50+j+4,(cls+1)*50))) for cls in range(1000) for j in range(0,50,4)]
        full_counts={}
        for w in [1,2,4]:
            counts=[0]*w;batch_counts=[0]*w;tails=[0]*w
            for i,batch in enumerate(full_class_batches):
                counts[i%w]+=len(batch);batch_counts[i%w]+=1;tails[i%w]+=len(batch)==2
            full_counts[str(w)]=dict(slots=counts,batches=batch_counts,tail_batches=tails)
            assert counts==[50000//w]*w and batch_counts==[13000//w]*w and tails==[1000//w]*w
        check('full C per-class tail batches survive every replica count',len(full_class_batches)==13000 and
            sorted(s for batch in full_class_batches for s in batch)==list(range(50000)),ownership=full_counts)
        sample_batch=14
        same_seed=int.from_bytes(hashlib.sha256(f'Lab109-C-device-v1|11|{sample_batch}'.encode()).digest()[:8],'big')%(2**63)
        check('C device seed identity follows batch rather than owner rank',sample_batch%2!=sample_batch%4 and same_seed>=0,
            batch_id=sample_batch,owner_world2=sample_batch%2,owner_world4=sample_batch%4,device_seed=same_seed,
            boundary='hash mapping only, no device RNG calls')
        mu=list(map(F,[0,2,4,6,8,10]));var=list(map(F,[1,1,4,4,9,9]));n=F(6)
        mean=sum(mu)/n;second=sum(x*x+v for x,v in zip(mu,var))/n;variance=second-mean*mean
        shards=[]
        for sl in [slice(0,2),slice(2,6)]:
            xs,vs=mu[sl],var[sl];count=len(xs);m=sum(xs)/count;s=sum(x*x+v for x,v in zip(xs,vs))/count
            shards.append(dict(n=count,mean=m,second=s,variance=s-m*m))
        merged_m=sum(F(s['n'])*s['mean'] for s in shards)/6
        merged_s=sum(F(s['n'])*s['second'] for s in shards)/6
        wrong=sum(s['variance'] for s in shards)/2
        check('posterior cache moments merge with counts and between-shard means',mean==5 and second==F(124,3) and variance==F(49,3)
            and merged_s-merged_m*merged_m==variance and wrong==F(27,4),mean=str(mean),second=str(second),variance=str(variance),wrong_average_variance=str(wrong))
        theta=F(1,2);phi=F(1,4);weight=F(1,20)
        ggrad=2*(theta-1)-weight*phi;new_theta=theta-F(1,5)*ggrad
        assert phi<1 and phi*new_theta>-1 and phi*theta>-1
        new_phi=phi-F(1,10)*F(1,2)*(-1+new_theta);stale_phi=phi-F(1,10)*F(1,2)*(-1+theta)
        check('dual-optimizer fake recomputation changes the second update',new_theta==F(281,400) and new_phi==F(2119,8000) and stale_phi==F(11,40),
            theta_after_G=str(new_theta),phi_with_new_fake=str(new_phi),phi_with_stale_fake=str(stale_phi),boundary='authored scalar hinge arithmetic, not neural training')
        cycle_rows=[];g=d_count=0
        for cycle in range(1,25):
            g+=1
            if cycle>4:d_count+=1
            cycle_rows.append(dict(committed_cycle=cycle,G_steps=g,D_steps=d_count,phase='committed'))
        incomplete=dict(committed_cycle=8,G_steps=8,D_steps=3,phase='after_G_before_D')
        def valid_boundary(r):return r['phase']=='committed' and r['G_steps']==r['committed_cycle'] and r['D_steps']==max(0,r['committed_cycle']-4)
        check('dual clocks reject a half-cycle checkpoint',cycle_rows[-1]['G_steps']==24 and cycle_rows[-1]['D_steps']==20 and
            all(valid_boundary(r) for r in cycle_rows) and not valid_boundary(incomplete),at_cycle7=cycle_rows[6],rejected=incomplete,last=cycle_rows[-1])
        disc=read(HERE/'d-discriminator-layout-v1.json')
        hand=(3*32*16+32)+(32*64*16+64+128)+(64*64*16+64+128)+(64*1*16+1)
        side=32;sides=[]
        for stride in [2,2,1,1]:side=(side+2-4)//stride+1;sides.append(side)
        check('new discriminator shape and parameter arithmetic agree',sum(math.prod(v['shape']) for v in disc['variables'])==hand==101281 and sides==[16,8,7,6],
            parameters=hand,spatial_path=sides,model_constructed=False)
        memories={}
        for r in profiles:
            if r['task'] in memories:continue
            P=r['parameters'];memories[r['task']]=dict(parameters=P,dense_training_state_bytes=(20 if r['ema'] else 16)*P,
                parameter_bytes=4*P,ideal_ring_send_world2=4*P,ideal_ring_send_world4=6*P,
                measured_peak_memory=None,actual_network_bytes=None)
        check('state and ring accounting does not pretend to measure memory',len(memories)==7 and memories['VQ-first']['dense_training_state_bytes']==7189616 and
            memories['PIX-diff']['dense_training_state_bytes']==5350460 and all(r['measured_peak_memory'] is None for r in memories.values()),resources=memories)
        required_arrays=39321600000+9830400000+2457600000+409600000
        required_free=(11*required_arrays+9)//10+2**30
        check('C large-output reserve includes latent and feature storage',required_arrays==52019200000 and required_free==58294861824 and
            all(g['required_output_free_bytes']==required_free for g in gate['per_execution_profile'].values()),array_budget=required_arrays,free_space_requirement=required_free,actual_free_space=None)
        check('C gate definition is closed while execution remains false',gate['definition_resolved'] and not gate['runtime_satisfied'] and
            bindings['definition_resolved'] and not bindings['runtime_satisfied'] and all(not g['all_reports_passed'] for g in gate['per_execution_profile'].values()))
        env=bindings['target_environment_clarification']
        check('new B and C feature environment target is compatible-series metadata only',env['python_series']=='3.12' and env['actual_patch'] is None and
            env['historical_C_model_target_unchanged'] and env['old_observed_reports_unchanged'])
        dump(out/'training-partitions.json',partition)
        dump(out/'inference-partitions.json',dict(diagnostic=inference_owners,full_C_counts=full_counts))
        dump(out/'merged-job-order.json',dict(order=merged_order,default_C_gate_profile='gpu1',runtime_satisfied=False))
        dump(out/'resource-and-counterexamples.json',dict(resources=memories,required_C_free_space=required_free,
            cache=dict(mean=str(mean),second=str(second),variance=str(variance),wrong_variance=str(wrong)),
            dual=dict(theta=str(new_theta),new_phi=str(new_phi),stale_phi=str(stale_phi),cycles=cycle_rows)))
        for name in ['D_SPEC_V1.md','ENVIRONMENT_ADDENDUM_V1.md','d-profiles-v1.json','d-plan-v1.json','d-bindings-v1.json','d-discriminator-layout-v1.json','d_verify_design.py']:
            shutil.copyfile(HERE/name,out/('source-'+name))
        shutil.copyfile(FREEZE,out/('source-'+FREEZE.name))
        report.update(passed=True,check_count=len(checks),jobs_not_started=250,runtime_satisfied=False,
            artifacts=[ident(f) for f in sorted(out.iterdir()) if f.is_file()])
    except Exception:
        report['failure']=traceback.format_exc();raise
    finally:
        report['finished_at']=datetime.now(timezone.utc).isoformat();report['check_count']=len(checks);dump(out/'report.json',report)
    print(json.dumps(dict(passed=True,checks=len(checks),jobs_not_started=250,model_runs=0,output=str(out))))


if __name__=='__main__':main()
