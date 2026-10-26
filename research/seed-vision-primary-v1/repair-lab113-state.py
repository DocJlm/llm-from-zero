"""Replace one stale paragraph; preserve every other byte of the existing README."""
from pathlib import Path
import hashlib
import json

R = Path(__file__).resolve().parents[2]
D = Path(__file__).resolve().parent
rel = 'labs/113-unified-multimodal/README.md'
p = R / rel
before = p.read_bytes()
old = '解释与推导位于[1617候选正文第7—9节](../../research/reading/multimodal-unified-course-candidate.md)，尚未接入正式站点。六题覆盖信息损失、联合词表、混合监督与可见范围、遮罩/CFG、损失归约、配对评价和资源恢复；完整解答与有限算术核查已保存，六个解析交互已放入候选相应小节。此前Janus/Chameleon/Show-o/Transfusion实际阅读与有限机制仍在research台账，不重复计信用。下一步是全章作者审校与正式章节及网站验收。'.encode('utf-8')
new = '解释、推导、六道完整题解和六个机制交互已接入[1617正式课程](../../docs/zh-cn/course/16-multimodal/unified-multimodal.md)，并完成本地生产构建和浏览器验收；[早期候选正文](../../research/reading/multimodal-unified-course-candidate.md)保留作制作记录。题解覆盖信息损失、联合词表、混合监督与可见范围、遮罩/CFG、损失归约、配对评价和资源恢复。Janus/Chameleon/Show-o/Transfusion的实际阅读与有限检查仍以research台账为准，不重复计信用；完整B训练、C真实模型请求和多GPU运行仍是设计范围，全书尚未公开发布。'.encode('utf-8')
assert before.count(old) == 1
backup = D / 'before' / rel
backup.parent.mkdir(parents=True, exist_ok=True)
with backup.open('xb') as f:
    f.write(before)
after = before.replace(old, new, 1)
p.write_bytes(after)
assert after.replace(new, old, 1) == before
with (D / 'lab113-state-repair.json').open('x', encoding='utf-8', newline='\n') as f:
    json.dump({'path': rel, 'replaced_paragraphs': 1, 'all_other_bytes_preserved': True,
               'before_sha256': hashlib.sha256(before).hexdigest(),
               'after_sha256': hashlib.sha256(after).hexdigest(),
               'new_execution_credit': 0,
               'evidence': ['README current first paragraph', 'formal lab and1617 front matter',
                            'research/seed-prover-formal-v1/next-source-handoff.json']},
              f, ensure_ascii=False, indent=2)
    f.write('\n')
print('Replaced one obsolete Lab113 integration-status paragraph; other bytes preserved.')
