from pathlib import Path
import collections, hashlib, json, subprocess, sys, tempfile
R=Path(__file__).resolve().parents[2]; D=Path(__file__).parent; L=R/'labs/157-warehouse-route'
sys.path.insert(0,str(L))
from route_io import content_hash, digest, read_jsonl, write_json, write_jsonl, unique_tasks
from route_data import SIZES, DIAGNOSTIC
from finite_routes import family_key, flawed_reward, exact_reward
from independent_score import grade, score

def independent_optimum(t):
    # Independent decomposition: shortest start->pickup1 avoids pickup2;
    # pickup1->pickup2 and pickup2->goal may revisit any previously visited vertex.
    def distance(start, end, banned=None):
        dist={start:0}; queue=collections.deque([start])
        while queue:
            current=queue.popleft()
            if current==end:return dist[current]
            for a,b in t['edges']:
                if a==current and b!=banned and b not in dist:
                    dist[b]=dist[current]+1;queue.append(b)
        raise AssertionError('unreachable')
    return 1+distance(t['start'],t['waypoints'][0],t['waypoints'][1])+distance(*t['waypoints'])+distance(t['waypoints'][1],t['goal'])

data=L/'data-v1'; manifest=json.loads((data/'manifest.json').read_text(encoding='utf8'))
for f in manifest['files']:assert hashlib.sha256((data/f['path']).read_bytes()).hexdigest()==f['sha256']
seen=set(); bysplit={}; summaries={}; flawed_total=0
for split,count in SIZES.items():
    tasks=read_jsonl(data/'full'/split/'inputs.jsonl'); truth=read_jsonl(data/'full'/split/'truth.jsonl')
    unique_tasks(tasks);assert len(tasks)==len(truth)==count
    for t,x in zip(tasks,truth):
        assert t['id']==x['id'] and x['input_hash']==content_hash(t)
        key=family_key(t);assert key==x['family_hash'] and key not in seen;seen.add(key)
        assert grade(t,x['reference_actions'])['success'] and exact_reward(t,x['reference_actions'])==1
        assert len(x['reference_actions'])==x['shortest_actions']==independent_optimum(t)
        # A trivial goal-only output earns the deliberately flawed reward on every task.
        attack=[t['goal'],'STOP']
        assert flawed_reward(t,attack)==1 and not grade(t,attack)['success'];flawed_total+=1
    bysplit[split]={t['id']:(t,x) for t,x in zip(tasks,truth)}
    dt=read_jsonl(data/'diagnostic'/split/'inputs.jsonl');dx=read_jsonl(data/'diagnostic'/split/'truth.jsonl')
    assert len(dt)==len(dx)==DIAGNOSTIC[split]
    for t,x in zip(dt,dx):assert bysplit[split][t['id']]==(t,x) and t['max_actions']<=12
    out=L/'baselines-v1'/split
    subprocess.run([sys.executable,'-B','-X','utf8',str(L/'route_cli.py'),'baseline','--inputs',str(data/'full'/split/'inputs.jsonl'),'--out',str(out)],check=True,cwd=R)
    rows=read_jsonl(out/'planner-responses.jsonl');result=score(tasks,rows)
    assert result['submission_valid'] and result['successes']==count
    write_json(out/'strict-score.json',result)
    vals=read_jsonl(out/'uniform-values.jsonl')
    summaries[split]={'tasks':count,'exact_planner_successes':count,'uniform_expected_success_rate':sum(v['uniform_success'] for v in vals)/count,
                      'uniform_min':min(v['uniform_success'] for v in vals),'uniform_max':max(v['uniform_success'] for v in vals)}

write_json(D/'data-audit.json',{'full_tasks':sum(SIZES.values()),'diagnostic_subset_tasks':sum(DIAGNOSTIC.values()),
    'unique_colored_graph_families':len(seen),'reference_strict_pass':len(seen),'independent_optimal_lengths_pass':len(seen),
    'goal_only_flawed_reward_positive_strict_zero':flawed_total,'summary':summaries,
    'model_forward_calls':0,'note':'Exact search and dynamic programming are analytical baselines, not trained-model scores.'})
print(json.dumps(summaries,ensure_ascii=False))
