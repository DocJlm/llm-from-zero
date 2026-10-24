from pathlib import Path
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;P=R/'research/hunyuan-hy3-formal-v1'
def put(name,s):
 with (D/name).open('x',encoding='utf8',newline='\n') as f:f.write(s)
def adapt(s):return s.replace('hunyuan-hy3','hunyuan-hy4').replace('hunyuanhy3','hunyuanhy4').replace('4209','4210').replace('labs/rule-drafts','labs/index-reuse').replace('lab-rule-drafts','lab-index-reuse').replace('data-rule-revision','data-hy4-index').replace('data-draft-verification','data-hy4-streams')
for name in ['pw.py','pw-start.js','pw-final.js','pw-links.js']:put(name,adapt((P/name).read_text(encoding='utf8')))
put('start-preview.py',adapt((P/'start-preview-v2.py').read_text(encoding='utf8')).replace('preview-v2.log','preview.log').replace('preview-owner-v2.json','preview-owner.json').replace('preview-status-v2.json','preview-status.json'))
put('check-http.py',adapt((P/'check-http-v2.py').read_text(encoding='utf8')).replace("'rule-drafts' in body","'index-reuse' in body").replace('http-check-v2.json','http-check-v1.json'))
put('pw-copy.js',adapt((P/'pw-copy.js').read_text(encoding='utf8')).replace('count<5','count<4').replace('i<5','i<4'))
put('pw-download.js',adapt((P/'pw-download.js').read_text(encoding='utf8')).replace('Lab148','Lab149').replace('rule-drafts-download','index-reuse-download'))
put('pw-reading.js',adapt((P/'pw-reading-v2.js').read_text(encoding='utf8')).replace("['尺寸没有变','同一行分数','Lab148']","['哪些位置值得','计算对象','Lab149']").replace('-v2.png','-v1.png'))
put('pw-progress.js',adapt((P/'pw-progress-v3.js').read_text(encoding='utf8')))
put('pw-search.js',adapt((P/'pw-search-v2.js').read_text(encoding='utf8')).replace('尺寸没有变','哪些位置值得反复看').replace('同一行分数','可核查的计算对象').replace('Lab148','Lab149').replace('候选尚未验证，也能暂停','已提交的词元怎样恢复').replace('pending-recovery','committed-recovery').replace('候选尚未验证','已提交的词元').replace('Hy3','Hy4'))
print('Browser helpers prepared; not executed')
