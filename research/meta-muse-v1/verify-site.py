"""Check production navigation, activities and the reader download against the CPU evidence."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from reader import HERE, LAB, PUBLIC, ROOT, verify

CLI = sys.argv[1]
DIST = Path(sys.argv[2])
SCRATCH = ROOT / '.references/meta-muse-pages'
SCRATCH.mkdir(parents=True, exist_ok=True)


def browser(code, label):
    run = subprocess.run(['node', CLI, '-s=muse180', 'run-code', code], cwd=ROOT,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    log = run.stdout.decode('utf8', errors='replace').replace('\r\n', '\n')
    (SCRATCH / (label+'.log')).write_bytes(log.encode())
    if run.returncode or '### Error' in log or '### Result\n' not in log:
        raise RuntimeError(log[:2200])
    result, _ = json.JSONDecoder().raw_decode(log.split('### Result\n', 1)[1].lstrip())
    (HERE / (label+'.json')).write_bytes((json.dumps(result, indent=2, ensure_ascii=False)+'\n').encode())
    return result


options = dict(pages=['models/meta-muse','papers/muse-spark-evaluation','labs/card-ballots'],
               widget='.ballot-lab', clipping='.ballot-lab,.ballot-options,.ballot-pick,.ballot-rates',
               scratch='.references/meta-muse-pages', downloadLabel='下载展牌答签 CPU 实验包',
               firstCourse='course/11-reinforcement/test-time-compute', secondCourse='course/14-evaluation-reliability/scoring-text-and-code',
               labCourse='course/14-evaluation-reliability/scoring-text-and-code',
               terms=['谁在思考，谁在交卷','读数之前先找分母','展牌答签实验'])
protocol = (ROOT / 'research/pixtral-pages-v1/browser.js').read_text('utf8')
web = browser('async page => ('+protocol+')(page,'+json.dumps(options)+')', 'browser')
assert not web['errors'] and len(web['layouts']) == 24 and len(web['links']) == 6
assert len(web['searches']) == len(web['bookmarks']) == 3 and web['download'] == PUBLIC.name
states = browser((HERE / 'controls.js').read_text('utf8'), 'controls')
from itertools import combinations
from collections import Counter
cards=json.loads((LAB/'cards.json').read_bytes())
evidence={(r['k'],r['rule']):r for r in json.loads((HERE/'ballot-results.json').read_bytes())}
remaining={(k,rule,i) for k,rule in evidence for i in range(len(cards))}
draws=0
for state in states:
    k,rule,index=state['k'],state['rule'],state['card']
    remaining.remove((k,rule,index))
    card=cards[index]
    summary=evidence[k,rule]
    row=summary['cards'][index]
    gold=card['printed_label']
    labels=card['ordered_labels']
    display=lambda x: '空' if x is None else x
    assert state['open'] and state['record']=='牌面是'+gold+'。五个登记槽依次为'+'、'.join(map(display,labels))+'。'
    assert state['totals']==f"共 {row['subsets']} 种抽法，{row['covered']} 种含正确签，{row['final_correct']} 种交对，{row['all_missing']} 种全空。"
    methods=[('single','均匀抽一张签答对'),('any_correct','抽到的签至少有一张对'),('selected','按规则交出的答案对')]
    assert state['rates']==[[label,row[key],summary['macro'][key]] for key,label in methods]
    for ids,shown,text in zip(combinations(range(len(labels)),k),state['groups'],state['draws'],strict=True):
        assert shown=='、'.join(str(i+1) for i in ids)
        chosen=[labels[i] for i in ids]
        present=[x for x in chosen if x is not None]
        if present and rule=='vote':
            counts=Counter(present)
            final=next(x for x in present if counts[x]==max(counts.values()))
        else:
            final=present[0] if present else None
        expected='抽到'+'、'.join(map(display,chosen))+'，'+('含有正确签' if gold in chosen else '没有正确签')+'。交卷为'+display(final)+'，得 '+str(int(final==gold))+' 分。'
        assert text==expected,(state['card'],ids,text,expected)
        draws+=1
assert not remaining and len(states)==60 and draws==372
archive = SCRATCH/'browser.zip'
assert archive.read_bytes() == (DIST/'labs/card-ballots'/PUBLIC.name).read_bytes() == PUBLIC.read_bytes()
assert verify(archive) == json.loads((HERE/'reader.json').read_bytes())['sha256']
shots = {}
visual = HERE/'visual'
visual.mkdir(exist_ok=True)
for filename in web['screenshots']:
    dest = visual/Path(filename).name
    shutil.copyfile(ROOT/filename, dest)
    shots[dest.name] = sha256(dest.read_bytes()).hexdigest()
assert len(shots) == 6
result = dict(layouts=24, searches=3, bookmarks=3, links=6, exercises=9, interactive_states=draws, card_rule_sizes=len(states), rate_cells=6*len(states),
              zip_sha256=sha256(archive.read_bytes()).hexdigest(), screenshots=shots)
(HERE/'acceptance.json').write_bytes((json.dumps(result, indent=2)+'\n').encode())
print(result)
