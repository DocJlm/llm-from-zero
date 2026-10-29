from pathlib import Path
import hashlib,json
D=Path(__file__).resolve().parent;R=D.parents[1]
notes={
2:'图1整体原页已查看：分组柱按任务排列，AIME叠加多数票层，其他任务是单个准确率柱；基座AIME24顶部看似43.3，与表2的43.4待高分辨率复核，细小图例不猜。原始GRPO公式视觉可辨，组求和内按单序列长度归一；没有自行补写原页未显示的1/G。',
3:'原页的红色修改明确为组内所有生成长度之和作分母、规范化advantage、上下不同clip阈值，以及存在两个不同reward的组约束。格式列表/不等号完整可读；Poppler字体告警未在这页造成公式缺字。',
4:'长度惩罚三段边界视觉核清：≤lmax-lcache为0，中段线性至-0.1，超lmax仍-0.1；不是超过即额外持续线性罚。数学/代码/语言奖励段落与提取文本一致。',
}
rows=[]
for page,note in notes.items():
 p=R/f'.references/magistral-primary-v1/pages/p-{page:02d}.png';b=p.read_bytes();rows.append({'id':f'magistral-v1-visual-{page:02d}','path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'source_pdf':'.references/magistral-primary-v1/magistral-v1.pdf','page':page,'state':'original_page_pixels_viewed','observation':note,'full_report_credit':0})
with (R/'research/reading/magistral-primary-v1.jsonl').open('a',encoding='utf8',newline='\n') as f:
 for row in rows:f.write(json.dumps(row,ensure_ascii=False)+'\n')
with (D/'visual-progress-first-three.json').open('x',encoding='utf8',newline='\n') as f:json.dump({'pages_viewed':[2,3,4],'records':rows,'figure1_small_legend_and_cell_discrepancy_pending':True,'original_page_scope_remaining':[5,6,7,8,9,10,11,12,13,14,15,16,21,22,23],'render_exit_code':0,'render_tool_session':1151,'render_warnings':["No display font for 'Symbol'","No display font for 'ArialUnicode'"],'full_report_credit':0,'embedded_videos_viewed':0},f,ensure_ascii=False,indent=2);f.write('\n')
print('Recorded three actually viewed source pages; full report credit remains zero.')
