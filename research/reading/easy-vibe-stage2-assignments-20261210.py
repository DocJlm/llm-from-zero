"""Check which assignment requirements a learner can actually locate in the pinned snapshot."""
from collections import Counter
from hashlib import sha256
from importlib import import_module
from pathlib import Path
import json
import re
import sys
from easy_vibe_backend_map import INDEX, MANIFEST, ROOT

passages = import_module('easy-vibe-stage3-controls-20261210')
FILE = Path(__file__)


def check():
    notes = [json.loads(s) for s in FILE.with_suffix('.jsonl').read_text('utf8').splitlines()]
    assert len(notes)==len({row['path'] for row in notes})==31
    originals = (FILE.parent/'easy-vibe-root-24.jsonl').read_text('utf-8-sig').splitlines()
    result = {}
    for r in notes:
        path = r['path']
        assert r['repository']==MANIFEST['repository'] and r['commit']==MANIFEST['commit']
        assert r['blob_sha']==INDEX[path]['blob_sha'] and r['bytes']==INDEX[path]['bytes']
        lines=passages.checked_text(path)
        assert passages.selected_digest(lines,r['reviewed_nonempty'])==r['selected_sha256']
        assert set(r['observation_lines'])<=set(r['reviewed_nonempty']) and r['observation']
        cn=r['canonical_path']
        assert cn.endswith(path.split('/',2)[2]) and r['canonical_blob_sha']==INDEX[cn]['blob_sha']
        assert passages.selected_digest(passages.checked_text(cn),r['canonical_selected'])==r['canonical_selected_sha256']
        for expected,file_ref in [(cn,r['canonical_reading']),(r['prd_chinese_path'],r['prd_chinese_note'])]:
            filename,offset=file_ref.rsplit('#L',1)
            assert Path(filename).name=='easy-vibe-root-24.jsonl'
            source=json.loads(originals[int(offset)-1])
            assert source['commit']==r['commit'] and source['path']==expected
            assert source['status']=='full_text_read' and source['knowledge_points']
        all_links=[(n,m[1]) for n,line in enumerate(lines,1) for m in
                   re.finditer(r'https://github\.com/datawhalechina/easy-vibe/blob/main/(docs/[^)]+/PRD\.md)\)',line)]
        (n,target),=all_links
        assert n in r['reviewed_nonempty'] and target==r['prd_link_target']
        assert (target in INDEX)==r['prd_target_in_fixed_manifest']
        assert r['prd_chinese_path']==cn.replace('index.md','PRD.md')
        if r['status']=='full_text_read':
            assert '/fr-fr/' in path and '/custom-dify-agent-platform/' in path
            assert r['reviewed_nonempty']==[i for i,s in enumerate(lines,1) if s.strip()]
            assert r['covered_ranges']==[[1,len(lines)]] and r['knowledge_points']
        else:
            assert r['status']=='duplicate' and len(r['reviewed_nonempty'])==9
        result[path]=dict(prd_line=n,linked=target,linked_blob=INDEX.get(target,{}).get('blob_sha'),
                          chinese=r['prd_chinese_path'],chinese_blob=INDEX[r['prd_chinese_path']]['blob_sha'],
                          disposition=r['status'],lines=len(lines),reviewed_nonempty=len(r['reviewed_nonempty']))
    counts=Counter('available' if v['linked_blob'] else 'absent' for v in result.values())
    assert counts=={'available':16,'absent':15}
    return dict(commit=MANIFEST['commit'],notes_sha256=sha256(FILE.with_suffix('.jsonl').read_bytes()).hexdigest(),
                linked_targets=dict(counts),rows=result,scope='在固定清单内解析题面链接，保留实际目标、可用简中原件及通读笔记。当前上游 main 的可达性另计。')


if __name__=='__main__':
    assert __debug__
    result=check()
    path=FILE.with_suffix('.json')
    if sys.argv[1:]==['--write']:
        path.write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
    else:
        assert not sys.argv[1:] and json.loads(path.read_bytes())==result
    print(len(result['rows']),result['linked_targets'])
