"""Run exactly the two added examples and exercise both copies of Lab120 offline."""
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json
import platform
import re
import subprocess
import sys

from part17_reader_zip import ROOT,HERE,digest,read,write

BEGIN = 'docs/zh-cn/course/02-computer-python/functions-and-dictionaries.md'
ADVANCED = 'docs/zh-cn/course/17-independent-research/linking-results-runs-and-resources.md'
LAB = 'labs/120-research-records/'
INPUT = 'author-resources-v1.json'
SOURCE = 'record_packet_v1.py'
DOWNLOADS = ['labs/120-research-records/research-records-v1.zip','labs/record-evidence/record-evidence.zip']
EXHAUSTIVE = r"""
from collections import Counter
from itertools import permutations
from pathlib import Path
import record_packet_v1 as packet
import json

table = packet.loads(Path('author-resources-v1.json').read_bytes())
rows = table['segments']
counts = Counter()
outcomes = {}
for seq in permutations(rows):
    current = dict(table, segments=list(seq))
    result = packet.resource_summary(current)
    assert result['per_device_class']['GPU-A'] == dict(known_device_seconds=480,
                                                       complete_for_observed_segments=False)
    assert result['total_complete'] is False
    assert result['observed_union']['seconds'] == 240
    assert result['sum_segment_observed_seconds'] == 350
    assert result['planned_segments'] == ['planned-allocation']
    assert result['unknown_end_segments'] == ['c-allocation']
    grouped = {}
    for r in seq:
        grouped.setdefault(r['device_class'],[]).append(r)
    assert len(grouped['GPU-A']) == 5
    expanded = dict(current,segments=[r for group in grouped.values() for r in group])
    assert packet.resource_summary(expanded)['per_device_class']==result['per_device_class']
    last = {r['device_class']:r for r in seq}
    key = last['GPU-A']['attempt']
    counts[key] += 1
    try:
        partial = packet.resource_summary(dict(current,segments=list(last.values())))
    except ValueError as exc:
        assert key=='C-next' and str(exc)=='unknown or self resume parent'
        now = dict(error=str(exc))
    else:
        assert key!='C-next'
        now = partial['per_device_class'].get('GPU-A')
        if key=='planned-extension':
            assert now is None
        else:
            assert now['known_device_seconds']==(240 if key=='A' else 60)
            assert now['complete_for_observed_segments']==(key!='C')
    assert outcomes.setdefault(key,now)==now

assert sum(counts.values())==5040 and set(counts.values())=={1008} and len(outcomes)==5
rejected=[]
for change, message in [
    ({'id':rows[1]['id']},'duplicate allocation segment'),
    ({'attempt':rows[1]['attempt']},'this teaching schema allows one segment per attempt')
]:
    altered=rows.copy()
    altered[2]=dict(rows[2],**change)
    try:
        packet.resource_summary(dict(table,segments=altered))
    except ValueError as exc:
        assert str(exc)==message
        rejected.append(str(exc))
    else:
        raise AssertionError(message)
print(json.dumps(dict(order_count=sum(counts.values()),counts=counts,outcomes=outcomes,
                      rejected=rejected,lower_bound=480),sort_keys=True))
"""


def blocks(name, anchor):
    text=(ROOT/name).read_text(encoding='utf8')
    assert text.count('{#'+anchor+'}')==1
    part=text.split('{#'+anchor+'}')[1].split('\n## ',1)[0]
    return re.findall(r'^' + chr(96)*3 + r'python\n(.*?)^' + chr(96)*3,part,re.S|re.M)


def call(where,args):
    return subprocess.run([sys.executable,'-B','-E','-S','-X','utf8',*args],
                          cwd=where,capture_output=True,timeout=90)


def demonstration(where,name,program,expected,fail=False):
    (where/name).write_text(program,encoding='utf8')
    result=call(where,[name])
    lines=result.stdout.decode().splitlines()
    assert lines==expected,(lines,expected)
    if fail:
        assert result.returncode!=0 and result.stderr.decode().strip().endswith('ValueError: unknown or self resume parent')
    else:
        assert result.returncode==0 and not result.stderr, result.stderr[-450:]
    return dict(exit=result.returncode,stdout=lines,sha256=digest(where/name))


def first(root):
    head,second=blocks(BEGIN,'group-attempts')
    start,tail=head.split('by_name = {}')
    other=start.splitlines(keepends=True)
    assert 'r001' in other[1] and 'r002' in other[2]
    other[1],other[2]=other[2],other[1]
    swapped=''.join(other)
    programs=[
        (head,['10']),(swapped+'by_name = {}'+tail,['8']),
        (start+second,['r001 8','r002 10']),(swapped+second,['r002 10','r001 8']),
        (start+second.replace('    by_name[name].append','        by_name[name].append'),['r001 8'])]
    return [demonstration(root,'functions_demo.py',source,answer) for source,answer in programs]


def lab(root,filename):
    archive=ROOT/'docs/public'/filename
    lines=(ROOT/'docs/public/labs/archive-checksums.txt').read_text(encoding='utf8').splitlines()
    h,=[line.split()[0] for line in lines if line.endswith('  '+filename)]
    assert digest(archive)==h
    with ZipFile(archive) as z:
        for info in z.infolist():
            if info.is_dir():
                continue
            p=(root/info.filename).resolve()
            assert p.is_relative_to(root)
            p.parent.mkdir(exist_ok=True,parents=True)
            with p.open('xb') as stream:
                stream.write(z.read(info))
        count=len(z.infolist())
    where,=[p.parent for p in root.rglob(INPUT) if p.parent.name=='120-research-records']
    for name in [INPUT,SOURCE]:
        assert digest(where/name)==digest(ROOT/LAB/name)
    tests=None
    if filename==DOWNLOADS[0]:
        test=call(where,['-m','unittest','discover','-s','.','-p','test_record_packet_v1.py','-v'])
        assert test.returncode==0 and test.stderr.strip().endswith(b'OK'),test.stderr[-550:]
        tests=int(re.search(rb'Ran (\d+) tests',test.stderr).group(1))
    program,swap=blocks(ADVANCED,'allocation-keys')
    reverse=program.replace('for row in rows:', 'for row in reversed(rows):')
    details=reverse.replace('"GPU-A" in ', '')
    assert details!=reverse and reverse.count('"GPU-A" in ')==1
    abbreviated={'GPU-A':240,'GPU-B':60,'CPU-slot':80}
    display={k:{'known_device_seconds':v,'complete_for_observed_segments':True} for k,v in abbreviated.items()}
    modified=program.replace('by_kind = {}',swap+'\nby_kind = {}')
    cases=[(program,['7 3','planned-extension','False','480'],False),
           (reverse,['7 3','A','True','480'],False),
           (details,['7 3','A',str(display),'480'],False),
           (modified,['7 3','C-next'],True)]
    checks=[demonstration(where,'check_groups.py',code,out,fail) for code,out,fail in cases]
    probe=call(where,['-c',EXHAUSTIVE])
    assert probe.returncode==0 and not probe.stderr,probe.stderr[-380:]
    for name in [INPUT,SOURCE]:
        assert digest(where/name)==digest(ROOT/LAB/name)
    return dict(sha256=h,members=count,tests=tests,examples=checks,permutations=json.loads(probe.stdout))


def main():
    with TemporaryDirectory() as folder:
        tmp=Path(folder).resolve()
        basic=first(tmp)
        checks={name:lab(tmp/str(i),name) for i,name in enumerate(DOWNLOADS)}
    a,b=checks.values()
    assert a['examples']==b['examples'] and a['permutations']==b['permutations']
    report=dict(script=digest(Path(__file__)),python=platform.python_version(),entry_examples=basic,
                files={p:digest(ROOT/p) for p in [BEGIN,ADVANCED,LAB+SOURCE,LAB+INPUT]},
                downloads=checks,measurements=False,models_run=0)
    write(Path(__file__).with_suffix('.json'),report)
    print(len(basic),a['tests'],len(a['examples']),a['permutations'])


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    main()
