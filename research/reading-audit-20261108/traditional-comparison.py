"""Compare fixed Simplified/Traditional Markdown. No full-reading status is inferred."""
from collections import Counter
from functools import lru_cache
from hashlib import sha1
from importlib.metadata import version
import argparse
import json
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
DATA=ROOT/'.references/datawhalechina/easy-vibe'
CONVERTERS=()
HAN=re.compile(r'[\u3400-\u9fff\uf900-\ufaff]+|[^\u3400-\u9fff\uf900-\ufaff]+')
FENCE=re.compile(r'^\s*(`{3,}|~{3,})([^\s`~]*)')
# All non-Han characters are literal. Route changes are left for individual review.
@lru_cache(maxsize=48000)
def spellings(source):
    return tuple(dict.fromkeys([source,*(c.convert(source) for c in CONVERTERS)]))


@lru_cache(maxsize=32000)
def matches_han(source,target):
    if target in spellings(source):
        return True
    # A paragraph can mix dictionary conventions. Only consecutive source spans
    # may be converted, in order, with nonempty output. Nothing can be dropped.
    pairs={(0,0)}
    seen=set()
    while pairs:
        i,j=pairs.pop()
        if (i,j) in seen:
            continue
        seen.add((i,j))
        if i==len(source):
            if j==len(target):
                return True
            continue
        for length in range(1,min(8,len(source)-i)+1):
            for value in spellings(source[i:i+length]):
                if value and target.startswith(value,j):
                    pairs.add((i+length,j+len(value)))
    return False


def matches_line(source,target):
    if source==target:
        return True
    a,b=HAN.findall(source),HAN.findall(target)
    if len(a)!=len(b):
        return False
    for x,y in zip(a,b):
        if x==y:
            continue
        if not ('\u3400'<=x[0]<='\u9fff' or '\uf900'<=x[0]<='\ufaff') or not matches_han(x,y):
            return False
    return True


def scan(source,target):
    a,b=source.splitlines(),target.splitlines()
    counts=Counter()
    residual=[]
    fence=None
    for i,(x,y) in enumerate(zip(a,b),1):
        match=FENCE.match(x)
        if match:
            if fence is None:
                fence=(match.group(1),match.group(2))
            elif match.group(1)[0]==fence[0][0] and len(match.group(1))>=len(fence[0]) and not match.group(2):
                fence=None
        if x==y:
            counts['literal']+=1
        elif matches_line(x,y):
            counts['converted']+=1
            if fence:
                counts['changed_in_fence']+=1
            if any(mark in x for mark in ('](','href=','src=')):
                counts['changed_link_or_image_line']+=1
        else:
            residual.append(i)
    return {'line_count_zh':len(a),'line_count_tw':len(b),'counts':dict(counts),'residual':residual}


def load_text(entry):
    raw=(DATA/entry['path']).read_bytes()
    assert len(raw)==entry['bytes'] and sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==entry['blob_sha']
    return raw.decode('utf-8-sig')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--package-dir',type=Path,help='Directory with extracted OpenCC 1.4.2 wheel, or use the current environment.')
    parser.add_argument('--output',type=Path,required=True,help='Write candidate evidence here. This does not write to reading ledgers.')
    args=parser.parse_args()
    if args.package_dir:
        sys.path.insert(0,str(args.package_dir.resolve()))
    from opencc import OpenCC
    assert version('opencc')=='1.4.2'
    global CONVERTERS
    CONVERTERS=tuple(OpenCC(mode) for mode in ('s2t','s2tw','s2twp'))
    manifest=json.loads((ROOT/'research/manifests/datawhalechina--easy-vibe.json').read_bytes())
    assert manifest['commit']=='130e9b75b28b524e8cc74e615fd9733a4e2b330d'
    entries={e['path']:e for e in manifest['files']}
    report=[]
    for path,entry in entries.items():
        if not path.startswith('docs/zh-tw/') or not path.endswith('.md'):
            continue
        canonical=path.replace('docs/zh-tw/','docs/zh-cn/',1)
        if canonical not in entries:
            continue
        a,b=load_text(entries[canonical]),load_text(entry)
        if len(a.splitlines())!=len(b.splitlines()):
            report.append({'path':path,'unaligned':True})
            continue
        report.append({'path':path,'blob':entry['blob_sha'],'canonical_blob':entries[canonical]['blob_sha'],**scan(a,b)})
    args.output.write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
    aligned=[x for x in report if 'residual' in x]
    print('aligned',len(aligned),'others',len(report)-len(aligned))
    print([(threshold,sum(len(r['residual'])<=threshold for r in aligned)) for threshold in (0,1,2,5,10,20,50)])
    print([(r['path'],len(r['residual'])) for r in sorted(aligned,key=lambda x:len(x['residual']))[:15]])


if __name__=='__main__':
    main()
