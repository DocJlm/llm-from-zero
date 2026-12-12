"""Compare the three fixed inputs with the relevant patterns in the archived transcription."""
from pathlib import Path
import re

from part17_reader_zip import ROOT, HERE, digest, read, write

TRANSCRIPT = ROOT/'.references/history-eliza-20261212/DOCTOR.txt'
REFERENCE = HERE.parent/'reading/history-eliza-20261212.json'
OBSERVED = ROOT/'labs/200-script-state/observed.json'


def lists(text):
    roots = []
    stack = [roots]
    code = '\n'.join(line.partition(';')[0] for line in text.splitlines())
    for token in re.findall(r'\(|\)|[^()\s]+',code):
        if token == '(':
            row = []
            stack[-1].append(row)
            stack.append(row)
        elif token == ')':
            assert len(stack)>1
            stack.pop()
        else:
            stack[-1].append(token)
    assert len(stack)==1 and roots[1]=='START' and roots[-1]==[]
    return {row[0]:row[1:] for row in roots[2:-1]}


def test_pattern(pattern,words,groups):
    """Only the literals, variable-length spans and word sets used by the three keys."""
    if not pattern:
        return not words
    head = pattern[0]
    if head=='0':
        return any(test_pattern(pattern[1:],words[i:],groups) for i in range(len(words)+1))
    if not words:
        return False
    if isinstance(head,list):
        if head[0].startswith('*'):
            accept=words[0] in [head[0][1:],*head[1:]]
        else:
            assert head==['/FAMILY']
            accept=words[0] in groups
    else:
        assert not head.isdigit()
        accept=head==words[0]
    return accept and test_pattern(pattern[1:],words[1:],groups)


def audit():
    assert digest(TRANSCRIPT)==read(REFERENCE)['versions']['files']['sources/DOCTOR.txt']['sha256']
    rules=lists(TRANSCRIPT.read_text('utf8'))
    groups={k for k,v in rules.items() if any(isinstance(t,list) and 'FAMILY' in t for t in v)}
    assert 'MOTHER' in groups and 'EXHIBIT' not in groups
    ranks={k:next(int(t) for t in rules[k] if isinstance(t,str) and t.isdigit()) for k in ['MY','IF','LIKE']}
    assert rules['MY'][:2]==['=','YOUR'] and ranks=={'LIKE':10,'MY':2,'IF':3}
    found=[]
    for s in read(OBSERVED)['sessions']:
        if s['my']!=2 or s['sort_all']:
            continue
        tokens=s['text'].split()
        keys=[w for w in tokens if w in rules]
        assert len(keys)==len(set(keys)) and set(keys)<=ranks.keys()
        words=['YOUR' if t=='MY' else t for t in tokens]
        if s['scene']=='exhibit':
            assert keys==['LIKE','MY','IF']
        snapshots=[]
        for end in range(1,len(keys)+1):
            # Running maxima go to the front, in reverse order. Other items stay in arrival order.
            peaks=[w for j,w in enumerate(keys[:end]) if all(ranks[w]>ranks[v] for v in keys[:j])]
            snapshots.append(peaks[::-1]+[w for w in keys[:end] if w not in peaks])
        assert snapshots==s['steps']
        trace=[]
        for key in snapshots[-1]:
            patterns=[t for t in rules[key] if isinstance(t,list)]
            i=next(i for i,p in enumerate(patterns) if test_pattern(p[0],words,groups))
            action=patterns[i][1]
            trace.append(dict(key=key,pattern=i+1,alternatives=len(patterns[i])-1,
                              move='advance' if action==['NEWKEY'] else 'redirect' if action==['=DIT'] else 'compose'))
            if action!=['NEWKEY']:
                break
        assert key==s['winner'] and s['rejected']==[r['key'] for r in trace[:-1]]
        assert s['tail']==' '.join(words[tokens.index(key)+1:])
        found.append(dict(scene=s['scene'],keys=keys,steps=snapshots,trace=trace,chosen=key))
    assert len(found)==3
    return dict(observed=digest(OBSERVED),source=digest(TRANSCRIPT),checker=digest(Path(__file__)),
                ranks=ranks,scenes=found,scope='Three input patterns and first actions only. No historical replies or machine execution.')


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    result=audit()
    write(Path(__file__).with_suffix('.json'),result)
    print(result['scenes'])
