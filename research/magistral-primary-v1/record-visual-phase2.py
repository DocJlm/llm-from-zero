from pathlib import Path
import hashlib,json
D=Path(__file__).resolve().parent;R=D.parents[1]
notes={
5:'原页图2完整显示提示框、think标记和problem占位，数学/编码共用；它是被研究模型的提示，不是本项目指令。下方三worker角色、长度异质及NCCL广播说明均清晰，不能把提示文本中的可见思考当忠实性证明。',
6:'图3实际查看：水平生成序列跨越不同颜色策略区间，绿点为结束/奖励，浅色表示前批序列；预设分发、批次收集和trainer回传形成四阶段。图中途更新与不刷新旧KV的图注一致，不把每段彩线当单一固定策略采样。',
7:'表1原页三列699k、501k、38k核清，分别是初始/格式筛后/难度筛后；没有把约700k四舍五入数字混成新增记录。代码筛选文字明确有按输出共识更新测试的步骤，真值独立性仍需保留边界。',
}
rows=[]
for page,note in notes.items():
 p=R/f'.references/magistral-primary-v1/pages/p-{page:02d}.png';b=p.read_bytes();rows.append({'id':f'magistral-v1-visual-{page:02d}','path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'source_pdf':'.references/magistral-primary-v1/magistral-v1.pdf','page':page,'state':'original_page_pixels_viewed','observation':note,'full_report_credit':0})
with (R/'research/reading/magistral-primary-v1-visual.jsonl').open('x',encoding='utf8',newline='\n') as f:
 for row in rows:f.write(json.dumps(row,ensure_ascii=False)+'\n')
with (D/'visual-progress-phase2.json').open('x',encoding='utf8',newline='\n') as f:json.dump({'additional_original_pages_viewed':[5,6,7],'cumulative_original_pages_viewed':[2,3,4,5,6,7],'remaining_original_pages':[8,9,10,11,12,13,14,15,16,21,22,23],'figure1_small_details_pending':True,'blog_static_image_pending':True,'embedded_videos_viewed':0,'full_report_credit':0},f,ensure_ascii=False,indent=2);f.write('\n')
print('Recorded additional viewed pages5/6/7; initial partial checkpoint unchanged.')
