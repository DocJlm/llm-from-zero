"""Derive a compact conversion recipe from a verified history. Replay from the private source alone.

The output view is ephemeral and uses read-only source objects. Publication requires
a separate, self-contained transfer and all release checks.
"""
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from hashlib import sha256
from importlib import import_module
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import argparse
import json
import os
import sys
import zlib

from part17_reader_zip import ROOT, HERE, read, write, digest
project = import_module('reader-voice-20261228-project')
p, git, hist, trial = project.p,project.git,project.his,project.trial
voice = project.voice
SELF = Path(__file__).resolve()
SOURCE = project.PIN
ZERO = trial.ZERO


def differences(a,b):
    # Record only the replacement text, never the deleted source text.
    aa,bb=a.splitlines(True),b.splitlines(True)
    offsets=[0]
    for line in aa:
        offsets.append(offsets[-1]+len(line))
    patches=[]
    for action,i,j,x,y in SequenceMatcher(None,aa,bb,autojunk=False).get_opcodes():
        if action=='equal':
            continue
        left,right=b''.join(aa[i:j]),b''.join(bb[x:y])
        start=len(os.path.commonprefix([left,right]))
        tail=len(os.path.commonprefix([left[start:][::-1],right[start:][::-1]]))
        while start>0 and start<len(right) and right[start]&192==128:
            start-=1
        while tail and right[-tail]&192==128:
            tail-=1
        fragment=right[start:len(right)-tail].decode('utf8')
        assert len(fragment)<4096
        patches.append([offsets[i]+start,offsets[j]-tail,fragment])
    return patches


def converted(data,rule,mask):
    if rule=='zip':
        with ZipFile(BytesIO(data)) as z:
            assert len(z.namelist())==len(set(z.namelist()))
            direct={}
            for name in z.namelist():
                body=z.read(name)
                if mask[0].search(body):
                    direct[name]=sha256(body).hexdigest()
        assert direct
        target=BytesIO()
        p.tools.repack(BytesIO(data),target,direct,mask)
        return target.getvalue()
    changed,n=p.tools.replace_home(data,mask)
    if rule=='mask':
        assert n>0
        return changed
    pos=0
    pieces=[]
    for a,b,text in rule:
        assert pos<=a<=b<=len(changed)
        pieces.extend([changed[pos:a],text.encode('utf8')])
        pos=b
    pieces.append(changed[pos:])
    return b''.join(pieces)


def changes(repo,tip):
    return hist.transitions(git(repo,*hist.RAW[:-1],tip))


def overrides(left,right):
    # Store offsets in the ordered author changes, not full paths for every modified file.
    edits={}
    additions={}
    origins={}
    original={}
    for n,((_,rows),(_,other)) in enumerate(zip(left,right,strict=True)):
        targets={name:(mode,oid) for name,_,_,mode,oid in other}
        assert len(targets)==len(other)
        for i,(name,_,_,mode,oid) in enumerate(rows):
            original[name]=oid
            if name not in targets:
                edits.setdefault(str(n),{})[str(i)]='skip'
                continue
            m,h=targets.pop(name)
            assert m==mode
            if h!=oid:
                assert ZERO not in (h,oid)
                edits.setdefault(str(n),{})[str(i)]=h
                origins.setdefault(h,oid)
        for name,(mode,h) in targets.items():
            additions.setdefault(str(n),[]).append([name,mode,h])
            assert h!=ZERO and original[name]!=ZERO
            origins.setdefault(h,original[name])
    return edits,additions,origins


def derive(reader,dest):
    assert not dest.exists()
    expected=read(reader.parent/'integrity.json')['projection']
    tip=expected['source']
    assert expected['independent'] and expected['strict']
    assert git(reader,'rev-parse','HEAD').decode().strip()==tip
    left=changes(ROOT,SOURCE)
    right=changes(reader,tip)
    edits,additions,origins=overrides(left,right)
    print('differences',len(origins),len(additions),flush=True)
    source_ids=p.repo.reachable(ROOT,SOURCE)
    other_ids=p.repo.reachable(reader,tip)
    required={h for h,(k,_) in trial.inventory(reader).items() if k=='blob'}-source_ids
    assert required<=origins.keys()
    instructions={}
    stats=Counter()
    mask=p.tools.masks(Path(hist.source.profile()))
    with voice.batch(ROOT) as source,voice.batch(reader) as clean:
        for oid in sorted(required):
            before=origins[oid]
            data=source(before,'blob')
            if data.startswith(b'PK\x03\x04'):
                rule='zip'
            else:
                masked,_=p.tools.replace_home(data,mask)
                after=clean(oid,'blob')
                rule='mask' if masked==after else differences(masked,after)
                assert rule
            got=converted(data,rule,mask)
            assert trial.identify('blob',got)==oid,oid
            instructions[oid]=[before,rule]
            stats[rule if isinstance(rule,str) else 'text']+=1
    assert trial.summary(other_ids)==expected['reachable']
    result=dict(source=SOURCE,tip=tip,commits=len(right),objects=len(other_ids),reachable=expected['reachable'],
                inputObjects=len(source_ids),shared=len(source_ids & other_ids),edits=edits,extra=additions,
                instructions=instructions,kinds=dict(stats))
    body=(json.dumps(result,ensure_ascii=False,separators=(',',':'))+'\n').encode()
    assert len(body)<750000
    assert not hist.matches(body,hist.variants(hist.scan.local_paths(hist.source.profile())))
    assert not p.prev.source.matched(body,p.prev.source.needles(p.prev.source.contact()))
    with dest.open('xb') as f:
        f.write(body)
    print('recipe',len(body),digest(dest),stats,flush=True)


def replay(recipe,view):
    assert not view.exists() and recipe['source']==SOURCE
    view.mkdir()
    git(view,'init','--bare','--quiet','--initial-branch=candidate')
    input_ids=p.repo.reachable(ROOT,SOURCE)
    assert len(input_ids)==recipe['inputObjects']
    created=set()
    def emit(kind,raw):
        key,packed=voice.hashed(kind,raw)
        if key not in input_ids and key not in created:
            dest=view/'objects'/key[:2]/key[2:]
            dest.parent.mkdir(exist_ok=True)
            with dest.open('xb') as f:
                f.write(zlib.compress(packed,1))
            created.add(key)
        return key

    mask=p.tools.masks(Path(hist.source.profile()))
    original=p.prev.source.contact()
    deny=p.prev.source.needles(original)
    parents=None
    folders={():{}}
    left=changes(ROOT,SOURCE)
    assert len(left)==recipe['commits']
    with voice.batch(ROOT) as source:
        for oid,(before,rule) in recipe['instructions'].items():
            assert before in input_ids and oid not in input_ids
            assert emit('blob',converted(source(before,'blob'),rule,mask))==oid
        for n,(rev,rows) in enumerate(left):
            updates=[]
            for i,(name,_,_,mode,h) in enumerate(rows):
                replacement=recipe['edits'].get(str(n),{}).get(str(i),h)
                if replacement!='skip':
                    updates.append((name,mode,replacement))
            updates.extend(recipe['extra'].get(str(n),[]))
            dirty=set()
            for name,mode,h in updates:
                bits=tuple(name.encode('utf8').split(b'/'))
                for j in range(len(bits)):
                    dirty.add(bits[:j])
                    folders.setdefault(bits[:j],{})
                folder=folders[bits[:-1]]
                leaf=bits[-1]
                if h==ZERO:
                    assert mode=='000000'
                    del folder[leaf]
                else:
                    assert mode in ('100644','100755') and (h in input_ids or h in created)
                    folder[leaf]=mode.encode()+b' '+leaf+b'\0'+bytes.fromhex(h)
            for key in sorted(dirty,key=len,reverse=True):
                items=folders[key]
                if not items and key:
                    del folders[key]
                    folders[key[:-1]].pop(key[-1]+b'/',None)
                    continue
                tree=emit('tree',b''.join(items[k] for k in sorted(items)))
                if key:
                    leaf=key[-1]
                    folders[key[:-1]][leaf+b'/']=b'40000 '+leaf+b'\0'+bytes.fromhex(tree)
                else:
                    root_tree=tree
            raw=source(rev,'commit')
            rendered=p.prev.last.mask.render(raw,original,parents,deny,root_tree)
            parents=emit('commit',rendered)
    assert parents==recipe['tip'],parents
    env=dict(os.environ,GIT_ALTERNATE_OBJECT_DIRECTORIES=str((ROOT/'.git/objects').resolve(strict=True)))
    def target(*args):
        return voice.git(view,*args,env=env)
    target('update-ref','refs/heads/candidate',parents,ZERO)
    reachable=voice.paths(target('rev-list','--objects','--no-object-names',parents))
    assert len(reachable)==recipe['objects'] and trial.summary(reachable)==recipe['reachable']
    assert reachable-input_ids==created and len(reachable & input_ids)==recipe['shared']
    assert not reachable & project.blocked['excluded'].keys()
    target('fsck','--connectivity-only','--no-dangling',parents)
    assert not git(view,'remote') and not (view/'objects/info/alternates').exists()
    return dict(tip=parents,commits=len(left),objects=len(reachable),new=len(created),shared=recipe['shared'],
                reachable=trial.summary(reachable),bytes=sum(f.stat().st_size for f in (view/'objects').rglob('*') if f.is_file()))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('enable assertions')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--derive',type=Path)
    parser.add_argument('--recipe',type=Path,required=True,help='Private input outside the checkout')
    args=parser.parse_args()
    project.b.repo.last.shell()
    args.recipe=args.recipe.resolve()
    if args.recipe.is_relative_to(ROOT.resolve()):
        raise ValueError('Keep the recipe outside the repository')
    if args.derive:
        derive(args.derive.resolve(strict=True),args.recipe)
    with TemporaryDirectory(dir=args.recipe.parent) as tmp:
        result=replay(read(args.recipe),Path(tmp).resolve()/'view.git')
    assert not Path(tmp).exists()
    print(json.dumps(dict(result,released=True,recipe=digest(args.recipe),script=digest(SELF))))
