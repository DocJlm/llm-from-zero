"""Recheck the English edition, selected locale passages, and the distinct Chinese edition."""
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path
import re
import sys

from easy_vibe_backend_map import INDEX, MANIFEST, ROOT

passages = import_module('easy-vibe-stage3-controls-20261210')
FILE = Path(__file__)
CANONICAL = 'docs/zh-cn/stage-3/core-skills/spec-coding/index.md'
CN_ROWS = [119,129,133,134,135,136,140,179,185,192,208,219,226,238,256,413,430,478,525,567,610,638,796]


def structure(lines):
    heading_levels = []
    fences = []
    opening = None
    for n, line in enumerate(lines,1):
        fence = re.fullmatch(r'\s*(`{3,}|~{3,})(.*)',line)
        if fence and opening is None:
            opening = (n,fence[1],fence[2].strip())
        elif fence and fence[1].startswith(opening[1]) and not fence[2].strip():
            fences.append([opening[0],n,opening[2]])
            opening = None
        elif opening is None and re.match(r'^#{1,6}\s',line):
            heading_levels.append([n,len(line.split(' ',1)[0])])
    assert opening is None
    return dict(headings=heading_levels, fences=fences)


def check():
    rows = [json.loads(s) for s in FILE.with_suffix('.jsonl').read_text('utf8').splitlines()]
    english = rows[0]
    original = passages.checked_text(CANONICAL)
    assert len(original)==841 and '90 天' in original[178]
    assert english['path']==CANONICAL.replace('/zh-cn/','/en/')
    assert english['status']=='full_text_read' and english['technical_caveats'] and english['knowledge_points']
    source = passages.checked_text(english['path'])
    covered = [n for a,b in english['covered_ranges'] for n in range(a,b+1)]
    assert covered==list(range(1,len(source)+1)) and len(source)==613
    layout = structure(source)
    def references(lines):
        return [url for line in lines[581:] for url in re.findall(r'\]\((https?://[^)]+)\)',line)]
    links = references(source)
    assert len(links)==19
    expected = {'en','ar-sa','de-de','es-es','fr-fr','ja-jp','ko-kr','vi-vn','zh-tw'}
    assert len(rows)==len(expected) and {r['path'].split('/')[1] for r in rows}==expected
    for r in rows:
        item = INDEX[r['path']]
        assert r['repository']==MANIFEST['repository'] and r['commit']==MANIFEST['commit']
        assert r['blob_sha']==item['blob_sha'] and r['bytes']==item['bytes']
        lines = passages.checked_text(r['path'])
        assert len(lines)==613 and structure(lines)==layout
        assert references(lines)==links and lines[29]==lines[49]
        if r is not english:
            assert r['status']=='duplicate' and r['canonical_path']==english['path']
            assert r['canonical_blob_sha']==english['blob_sha']
            assert r['canonical_reading']==FILE.with_suffix('.jsonl').relative_to(ROOT).as_posix()+'#L1'
            assert passages.selected_digest(lines,r['reviewed_nonempty'])==r['selected_sha256']
            assert len(r['reviewed_nonempty'])==16 and set(r['observation_lines'])<=set(r['reviewed_nonempty'])
    return dict(commit=MANIFEST['commit'],notes_sha256=sha256(FILE.with_suffix('.jsonl').read_bytes()).hexdigest(),
                chinese=dict(path=CANONICAL,lines=len(original),headings=structure(original)['headings'],
                             selected=CN_ROWS,selected_sha256=passages.selected_digest(original,CN_ROWS)),
                english=dict(path=english['path'],lines=len(source),nonempty=sum(bool(s.strip()) for s in source),
                             **layout,references=links),matched_editions=sorted(expected-{'en'}),
                scope='比较版本的标题层级与位置、代码围栏、参考目录及所读选段。通读与选读范围以逐篇台账为准。')


if __name__=='__main__':
    assert __debug__
    result = check()
    path = FILE.with_suffix('.json')
    if sys.argv[1:]==['--write']:
        path.write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
    else:
        assert not sys.argv[1:] and result==json.loads(path.read_bytes())
    print(result['english']['nonempty'],len(result['english']['fences']),len(result['matched_editions']))
