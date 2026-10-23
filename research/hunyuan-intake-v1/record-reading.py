from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-intake-v1';P=C/'large'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(path,x):path.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
notes={
1:'389B总/52B激活/256K为2024版历史声明；元宝商业旗舰与此开权重模型不能合并身份。',
2:'7T含近1.5T合成；列数据、KV、回收、专家学习率与规模拟合，但最终分数不能独立识别每项贡献。',
3:'图1四步：生成指令、演变、生成回答、过滤；批判与自洽筛选仍可能共享错误。',
4:'表1为64层/80Q/8KV/1共享+16路由取1/hidden6400；报告128K近似词表，配置精确数另核。',
5:'表2是每批/每位置外因子省略的bf16 KV式；原图式1有两个平方根，文本提取丢失；95%以MHA作基线。',
6:'图2容量2时D由专家1重派4；共享/路由LR比值0.31与后文scale down专用专家方向冲突。式2系数限该计算口径。',
7:'图3小模型10M至1B最优点外推58.1B，最终52B是工程取舍；式3按临界batch校正，非普适硬件耗时式。',
8:'图4外推5.6T后选择7T；末5%退火降至峰值十分之一；32K/256K各10B，长/短约25/75，不等于所有长文任务成功。',
9:'SFT先积累超10M指令、最终超1M；规则/70B批判/人工过滤，分类标签平衡。没有完整开放数据集清单。',
10:'SFT3epoch lr2e-5至2e-6/dropout.1/.2；DPO混离线与在线、chosen SFT项及EMA。没有单项消融支持全部因果归因。',
11:'表3与提取错列以原图纠正：MMLU88.4但MMLU-Pro60.2低于61.6，MBPP72.6低于73.4；基线取公开/重跑较佳值，协议非全同运行。',
12:'表4MMLU89.9/MATH77.4，GPQA42.4低于51.1、IFEval85低于86；百分点不等于相对百分比。README另有HellaSwag行，不能称逐字同表。',
13:'表5RULER前三档低于对照，仅64K-128K89.53>86.48；LV-Eval改用LLM裁判，不能与原严格指标直接比较，裁判合同未充分给出。',
14:'表6四子任务与overall原图核；给出相关性观察不证明用户体验因果。论文称待发布而固定README已有2024-11-25发布记录，需按时间分开。',
15:'参考文献GQA/CLA/RULER前置方法；阅读本页书目不等于读取被引论文。',
16:'Li等Surge2405.14578为学习率经验式来源；当前仅书目，方向争议不靠二手猜测解决。',
17:'DPO/HMoE/词表与评测引用继续登记；未把所有外链都列作已读。',
18:'LV-Eval/MT-Bench/IFEval书目读完，报告全18页文本结束；没有额外附录证明或完整训练代码。'}
visual={3,4,5,6,7,8,11,12,13,14};rows=[]
for n,note in notes.items():
 t=P/f'page-{n:02d}.txt';png=P/f'view-{n:02d}.png';rows.append({'page':n,'paper_version':'2411.02265v3','text_path':t.relative_to(R).as_posix(),'text_sha256':sha(t),'text_read':'entire_extracted_page','visual_actually_viewed':n in visual,'visual_path':png.relative_to(R).as_posix() if n in visual else None,'visual_sha256':sha(png) if n in visual else None,'note':note,'new_Datawhale_credit':False})
(R/'research/reading/hunyuan-large-pages-v1.jsonl').write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rows),encoding='utf8')
full={
 'large/repo/README.md':'阅读全文/代码/表格；只读外链名称，外部logo和应用未审。模型存HF同一repo子目录；TRT标题仍待开放；硬件计时是作者历史条件，非本书实跑。',
 'large/repo/models/configuration_hunyuan.py':'配置全文；默认值与docstring和实际checkpoint均不同，不能用默认290943代替正式词表；RoPE验证调用被注释。',
 'large/repo/models/tokenizer_config.json':'模板全文；model_max_length1048576不是检查点已验证上下文，system/user/assistant标签与extra符号另需实际分词核验。',
 'large/repo/models/generation_config.json':'所有字段；eos两ID/pad127961，与模型配置bos/eos等不同口径待tokenizer实际核对。',
 'large/repo/.gitmodules':'vLLM为外部quinnrong94/dev_hunyuan子模块；未拉取或执行，不能宣称主仓已覆盖其后端。',
 'large/repo/requirements.txt':'三个固定依赖版本读完；没有安装或执行。',
 'large/hf/config.json':'完整文件只有downloads counted，不是有效JSON模型配置；使用明确子目录，记录而不改上游。',
 'large/hf/Hunyuan-A52B-Pretrain/config.json':'全部配置：128512词表、262144长度、dynamic alpha100000、16取1/CLA2/关闭drop和random。',
 'large/hf/Hunyuan-A52B-Instruct/config.json':'全部配置：129024词表、131072长度、dynamic alpha1000；与base分开。',
 'large/hf/Hunyuan-A52B-Instruct-FP8/config.json':'全部配置：静态FP8，所有64路由gate与lm_head例外；torch_dtype BF16不表示所有权重无FP8。'}
partial={'large/repo/models/modeling_hunyuan.py':([[1,227],[394,499],[512,718],[1340,1400]],'只读这些连续范围及符号定位：Top1容量N/topk容量kN、共享MLP和加权合并、普通attention传原始KV、逐层cache.update和主循环来源传播；Flash/SDPA/LMhead/分类等尚未通读，无上游执行。'), 'large/repo/train/train.py':([[231,390]],'仅读取保存回调与train主体到文件末尾；Trainer继承与完整参数/数据处理未通读，不据检索结果宣称原预训练优化器实现已核。')}
manifest=json.loads((R/'research/manifests/hunyuan-intake-v1.json').read_bytes());file_rows=[]
for source in manifest['sources']:
 rel=source['path'].split('.references/hunyuan-intake-v1/',1)[1];p=R/source['path']
 row={'path':source['path'],'url':source['url'],'sha256':source.get('sha256'),'status':'not_read','scope':None,'note':None}
 if source.get('error'):row.update(status='fetch_failed',note=source['error'])
 elif rel in full:row.update(status='full_text_read',scope=f'1-{len(p.read_text(encoding="utf8").splitlines())} lines',note=full[rel])
 elif rel in partial:
  intervals,note=partial[rel];size=len(p.read_text(encoding='utf8').splitlines());intervals=[[lo,min(hi,size)] for lo,hi in intervals];row.update(status='partial_text_read',scope=intervals,note=note)
 elif rel.endswith('paper-v3.pdf'):row.update(status='full_text_and_selected_visual_read',scope='18text pages and10original page images;4figures6tables3numberedformulas',note='Per-page actualreading record separate;source extraction errors checked againstoriginal pages.')
 elif rel=='organization.json' or rel.startswith('heads/') or rel.endswith('github-head.json') or rel.endswith('hf-canonical-meta.json') or rel.endswith('tree.json'):row.update(status='metadata_fields_inspected',scope='identity/revision/file list only',note='API commit patch body orallJSON text notcountedfullread;no modelreport credit.')
 elif p.stat().st_size==0:row.update(status='empty_file',scope='0bytes',note='Empty README provides no technicalbody credit.')
 file_rows.append(row)
(R/'research/reading/hunyuan-large-files-v1.jsonl').write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in file_rows),encoding='utf8')
save(D/'reading-scope.json',{'paper_text_pages':18,'original_pages_viewed':sorted(visual),'figures_viewed':4,'tables_viewed':6,'numbered_formulas_viewed':3,'files':len(file_rows),'file_status_counts':{k:sum(x['status']==k for x in file_rows) for k in sorted({x['status'] for x in file_rows})},'source_code_partial_only':True,'new_Datawhale_credit':0,'audio_or_video_listened_or_viewed':False,'upstream_execution':False})
print({'paper_text_pages':18,'original_pages':len(visual),'files':len(file_rows)})
