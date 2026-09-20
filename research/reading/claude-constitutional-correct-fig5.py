"""Record the Figure 5 clarification verified by the root review and PDF p9."""
import json
from pathlib import Path

path = Path(__file__).with_name('claude-constitutional-reading.jsonl')
rows = [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line.strip()]
record = next(row for row in rows if row['pages'] == [9,10,11,12])
record['knowledge_points'][0] = '图5三列分别使用无害性、帮助性、混合比较训练的52B PM，均只用人工反馈；每列固定相应评估器比较多轮修订，不是同一PM输出三种分数。无害性/HH分提高，纯帮助性下降，高分区校准可能变差。'
record['technical_caveats'].append('2026-09-19根代理独立审读图5 caption后，已纠正此前笔记中PM单复数含混及综述中同一个PM的误述；图7统一用同一个52B harmlessness PM的说明仍成立。') if not any('图5 caption' in note for note in record['technical_caveats']) else None
path.write_text(''.join(json.dumps(row,ensure_ascii=False)+'\n' for row in rows),encoding='utf-8')
