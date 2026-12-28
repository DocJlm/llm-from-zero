"""Replay the compact receipt; optionally inspect all stored objects of a reader repository."""
from importlib import import_module
from pathlib import Path
import argparse
from part17_reader_zip import HERE,read,digest

NAME='reader-voice-20261228'
project=import_module(NAME+'-project')
scope=import_module('voice-scope-20261228')


def verify():
    rec=read(HERE/(NAME+'.json'))
    build=rec['build']
    proof=build['transport']['prepared']
    projection=build['projection']
    removed=build['filter']['excluded']
    denied=set(removed) | set(project.blocked['excluded'])
    assert not rec['uploaded'] and rec['temporaryRemoved'] and not build['uploaded']
    assert build['private']==project.PIN and build['source']==projection['source']==proof['commit']
    assert len(removed)==32 and len(denied)==projection['removed']==34
    assert set(removed.values())==set(project.blocked['excluded'].values())
    assert all(removed[h]==project.voice.ZIP for h in set(removed)-project.blocked['excluded'].keys())
    assert projection['strict'] and projection['independent'] and not projection['alternates']
    assert len(build['delta']['pairs'])==len(projection['lastPairs'])==28
    assert [r[0] for r in build['delta']['pairs']]==[r[0] for r in projection['lastPairs']]
    assert projection['lastPairs'][-1]==[project.PIN,build['source']]
    assert projection['commits']==1953 and build['filter']['commits']==1953
    assert build['filter']['retainedBlobs']==projection['retained']
    assert build['filter']['current']==project.blocked['current']
    assert build['filter']['originalBlobs']-projection['retained']==32
    assert build['owner']==digest(HERE/(NAME+'-stage.py'))
    for key,suffix in [('driver','project'),('builder','build'),('transfer','copy'),('checkout','checkout')]:
        assert build[key]==digest(HERE/(NAME+'-'+suffix+'.py')),key
    assert rec['script']==digest(HERE/(NAME+'-reader.py'))
    assert rec['sources']['driver']==digest(HERE/(NAME+'-sources.py'))
    assert rec['sources']['script']==digest(HERE/(NAME+'-sources.js'))
    assert rec['tables']['driver']==digest(HERE/(NAME+'-table.js')) and len(rec['tables']['checks'])==24
    comparison=rec['pages']['panelComparison']
    assert comparison['program']==digest(HERE/(NAME+'-panels.py')) and comparison['released']
    assert comparison['count']==6 and comparison['masked']==7 and comparison['author']==comparison['expected']
    assert comparison['reader']==rec['pages']['panels']['content_sha256']
    assert build['installed']==249 and build['tests']==872 and build['failedTests']==0
    assert build['publishing']==build['transport']['tests']==28
    assert build['transport']['read_back']==proof['tree_deployed']
    assert proof['rehearsal'] and not proof['uploaded'] and not build['transport']['uploaded']
    assert build['transport']['transferred']==proof['gzip_bytes']+proof['trees']['release']['bytes']
    assert build['transport']['local_http_responses']==30
    assert proof['site']['local']==172 and proof['site']['remote']==29 and proof['site']['pages']==560
    assert rec['pages']['archives']==201 and rec['pages']['nav']['parts']==17
    assert sum(rec['sources']['report']['placements'].values())==2285
    assert len(rec['sources']['visits']['cases'])==10
    assert rec['search']['queries']['targets']==rec['search']['queries']['first']==92
    for key in ('pages','search','browser','voice','sampling','study','library','sources'):
        assert rec[key]['manifest']==build['manifest']==proof['manifest_sha256']
    assert rec['browser']['pairings']==2649 and rec['browser']['labCases']==610
    assert len(rec['voice']['visits']['cases'])==128 and len(rec['study']['answers']['visits'])==34
    assert all(row['sha256']==project.voice.CURRENT for row in rec['voice']['visits']['runs'])
    ranges=rec['transfer']
    assert ranges['complete'] and ranges['tip']==projection['source'] and not ranges['uploaded']
    assert ranges['objects']==projection['objects'] and len(ranges['rows'])==ranges['ranges']
    end=None
    for row in ranges['rows']:
        group,pack=row['source'],row['pack']
        assert row['program']==build['transfer']
        assert group['before']==end and group['raw']<=ranges['limit']==900000000
        assert pack['bytes']<2000000000 and pack['records']==group['new']+pack['repeated']
        end=group['last']
    assert end==build['source']
    assert sum(row['pack']['bytes'] for row in ranges['rows'])==ranges['bytes']
    assert sum(row['source']['commits'] for row in ranges['rows'])==projection['commits']
    assert sum(row['source']['new'] for row in ranges['rows'])==projection['objects']
    recovery=read(HERE/(NAME+'-recovery.json'))
    assert recovery['script']==digest(HERE/(NAME+'-recipe.py'))
    assert recovery['base']==build['private'] and recovery['tip']==build['source']
    assert recovery['objects']==projection['objects']==recovery['new']+recovery['shared']
    assert recovery['reachable']==projection['reachable'] and recovery['commits']==projection['commits']
    assert recovery['released'] and not recovery['independent'] and not recovery['uploaded']
    return denied,projection


if __name__=='__main__':
    if not __debug__:raise RuntimeError('enable assertions')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reader',type=Path,help='Also check for known Lab106 objects in this repository')
    parser.add_argument('--recipe',type=Path,help='Also validate the private recovery input digest')
    args=parser.parse_args()
    excluded,proof=verify()
    print('receipt',proof['source'],proof['commits'],len(excluded))
    if args.recipe:
        receipt=read(HERE/(NAME+'-recovery.json'))
        assert args.recipe.stat().st_size==receipt['size'] and digest(args.recipe)==receipt['recipe']
        assert read(args.recipe)['kinds']==receipt['form']
        print('private recipe identity checked')
    if args.reader:
        scope.check_objects(args.reader.resolve(strict=True),excluded,project.blocked['current'])
