from pathlib import Path
import hashlib,json,re
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/140-sparse-blocks';A=R/'docs/public/labs/140-sparse-blocks';assert not A.exists();A.mkdir(parents=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,s):assert not p.exists();p.write_text(s,encoding='utf8',newline='\n')
def once(s,a,b):assert s.count(a)==1,a;return s.replace(a,b,1)
assets=[];mapping={}
for rel in [x['path'] for x in json.loads((L/'MANIFEST.json').read_bytes())['files']]+['MANIFEST.json']:
    p=Path(rel)
    if len(p.parts)==1:name=p.name+'.txt' if p.suffix=='.py' else p.stem+'-v1.txt' if p.suffix=='.md' else 'MANIFEST-v1.json' if p.name=='MANIFEST.json' else p.name
    else:name='--'.join(p.parts)+('.txt' if p.suffix=='.jsonl' else '')
    assert name not in mapping.values();mapping[rel]=name;src=L/rel;dest=A/name;dest.write_bytes(src.read_bytes())
    assets.append({'path':dest.relative_to(R).as_posix(),'original':src.relative_to(R).as_posix(),'bytes':dest.stat().st_size,'sha256':sha(dest)})
extra=[('research/sparse-block-lab-v1/lab140-sparse-blocks-v2.zip','sparse-blocks-v2.zip'),('research/minimax-m3-primary-v1/contract-checks.json','primary-contract-checks-v1.json'),('research/sparse-block-lab-v1/upstream-metadata-check.json','upstream-metadata-check-v1.json'),('research/minimax-m3-formal-v1/arithmetic-reference.json','interactive-arithmetic-reference-v1.json'),('docs/.vitepress/theme/utils/sparse-blocks.mjs','interactive-arithmetic.mjs.txt')]
for rel,name in extra:
    src=R/rel;dest=A/name;dest.write_bytes(src.read_bytes());assets.append({'path':dest.relative_to(R).as_posix(),'original':rel,'bytes':dest.stat().st_size,'sha256':sha(dest)})
write(A/'SHA256SUMS.txt',''.join(x['sha256']+'  '+Path(x['path']).name+'\n' for x in assets));assets.append({'path':(A/'SHA256SUMS.txt').relative_to(R).as_posix(),'original':'generated checksums','bytes':(A/'SHA256SUMS.txt').stat().st_size,'sha256':sha(A/'SHA256SUMS.txt')})
write(D/'published-assets.json',json.dumps(assets,ensure_ascii=False,indent=2)+'\n');write(D/'asset-mapping.json',json.dumps(mapping,ensure_ascii=False,indent=2)+'\n');prefix='/labs/140-sparse-blocks/'
sources=[{'title':'MSA原论文v2','url':'https://arxiv.org/abs/2606.13392v2','version':'30页文字与14图6表19式；109B/3T实验、128K质量与1M效率分开'},
 {'title':'M3固定模型卡与配置','url':'https://huggingface.co/MiniMaxAI/MiniMax-M3/tree/f0e1c1e04d40177e4673a22097036854f536e9c0','version':'60层配置与处理器/模板；与发布图分数差异保留'},
 {'title':'M3.1固定模型卡与配置','url':'https://huggingface.co/MiniMaxAI/MiniMax-M3.1-Flash/tree/9e7ebacac350497ad4a1272a2e817639bf11561c','version':'2026-10-23公开非gated文件索引；混合量化/DSpark与effort合同'},
 {'title':'MSA固定代码','url':'https://github.com/MiniMax-AI/MSA/tree/80434d7f67877c6570ca19cac444b84bc9855dac','version':'采用README/adapter/index utils与接口范围；实际paged合同与旧README不同'},
 {'title':'M3发布稿','url':'https://www.minimax.io/blog/minimax-m3','version':'独立正文/评测说明与静态图；OSWorld概览75.2对详细表70.06差异保留'},
 {'title':'M3.1发布稿','url':'https://www.minimax.io/blog/minimax-m31f','version':'2026-10-19发布文；成本图按日期/每题或整套分母区分'}]
specs=[('model','models/minimax-m3','model-minimax-m3','MiniMax M3到M3.1：长任务的成本花在哪里','拆开稀疏注意力、视觉token、混合量化和草稿解码，再核对版本与分数。',132),
 ('paper','papers/minimax-msa','paper-minimax-msa','带读MSA：少看一些历史，怎样选、算和验证','从因果选块推导KL教师和LSE合并，分开注意力FLOPs与真实模型效率。',144),
 ('lab','labs/sparse-blocks','lab-sparse-blocks','Lab140：历史选成几块，答案会丢在哪里','用修订档案、严格CSR和小模型梯度恢复检查，核对块预算与证据完整性。',154)]
for kind,slug,id,title,desc,order in specs:
    pre=[{'id':'model-minimax-m2-followups','title':'M2.1到M2.7：分数提高时，到底改了什么','link':'/zh-cn/models/minimax-m2-followups'}] if kind=='model' else [{'id':'course-causal-attention','title':'亲手算一次因果Attention','link':'/zh-cn/course/06-transformer/causal-attention'},{'id':'course-flash-attention','title':'分块计算相同的Attention','link':'/zh-cn/course/12-training-systems/flash-attention'}] if kind=='paper' else [{'id':'model-minimax-m3','title':'MiniMax M3到M3.1','link':'/zh-cn/models/minimax-m3'},{'id':'paper-minimax-msa','title':'MSA选块与合并','link':'/zh-cn/papers/minimax-msa'}]
    meta={'id':id,'title':title,'description':desc,'kind':kind,'part':'开放权重模型的现代演进' if kind=='model' else '注意力与推理系统' if kind=='paper' else '开放模型与研究实验','order':order,'sourceChecked':'2026-10-23','prerequisites':pre,'related':[x for x in ['model-minimax-m3','paper-minimax-msa','lab-sparse-blocks'] if x!=id],'sources':sources}
    if kind in ['model','paper']:
        text=(R/'research/sparse-block-lab-v1'/('model-candidate.md' if kind=='model' else 'paper-candidate.md')).read_text(encoding='utf8')
        text=re.sub(r'\]\(\.\./\.\./docs/zh-cn/([^\)#]+)\.md(#[^)]*)?\)',lambda m:'](/zh-cn/'+m[1]+(m[2] or '')+')',text)
        text=text.replace('](paper-candidate.md)','](/zh-cn/papers/minimax-msa)').replace('MSA带读候选','MSA带读')
        text=text.replace('](../../labs/140-sparse-blocks/README.md)','](/zh-cn/labs/sparse-blocks)').replace('](../../labs/140-sparse-blocks/training-design.md)','](/zh-cn/labs/sparse-blocks#full-design)')
        if kind=='model':
            meta.update(family='MiniMax',versions=['MiniMax-M3','MiniMax-M3.1-Flash'],navTitle='MiniMax M3/M3.1')
            text=once(text,'## 3. 从全书查找，变成先选几页','## 3. 从全书查找，变成先选几页 {#block-selection}')
            text=once(text,'## 4. 一张截图怎样变成token','<SparseBlocksLab />\n\n## 4. 一张截图怎样变成token')
            text=once(text,'旧参数名仍能作为模板输入传入，不代表它会改变输出。','旧参数名仍能作为模板输入传入，不代表它会改变输出。可查看[固定模板离线检查]('+prefix+'primary-contract-checks-v1.json)。')
        else:
            meta.update(originalUrl='https://arxiv.org/abs/2606.13392v2',originalTitle='MiniMax Sparse Attention')
            text=once(text,'## 3. 同组共享选择，当前块占一个名额','## 3. 同组共享选择，当前块占一个名额 {#group-block-budget}')
            text=once(text,'## 4. 索引器向谁学习','<SparseBlocksLab />\n\n## 4. 索引器向谁学习 {#teacher-distribution}')
            text=once(text,'## 5. 把循环反过来，还要正确合并','## 5. 把循环反过来，还要正确合并 {#lse-combine}')
            text=once(text,'## 6. 28.4倍到底减少了什么','<ProbabilityMergeLab />\n\n三个算例的[独立算术参考]('+prefix+'interactive-arithmetic-reference-v1.json)与[交互计算代码]('+prefix+'interactive-arithmetic.mjs.txt)可逐项核对。\n\n## 6. 28.4倍到底减少了什么')
    else:
        meta.update(code='labs/140-sparse-blocks/README.md',hardware='标准库CPU；可选PyTorch CPU诊断；完整CPU至8GPU设计',goals=['分开命中相关块与完整证据','核对因果预算和CSR往返','检查KL梯度路由与跨阶段恢复'])
        text=(L/'README.md').read_text(encoding='utf8')
        text=once(text,'## 1. 先做一次档案查询','先读[M3/M3.1专题](/zh-cn/models/minimax-m3)和[MSA带读](/zh-cn/papers/minimax-msa)，再用下面的档案任务亲手检查。\n\n## 1. 先做一次档案查询')
        text=once(text,'在本文件所在目录打开终端，使用Python 3.10或以上。','下载[Lab140完整练习包]('+prefix+'sparse-blocks-v2.zip)，按[SHA256清单]('+prefix+'SHA256SUMS.txt)核对。解压后在目录打开终端，使用Python 3.10或以上。可先读[独立说明]('+prefix+mapping['README.md']+')和[来源与许可]('+prefix+mapping['SOURCES.md']+')。')
        text=once(text,'## 4. 先选块，再反向找query','## 4. 先选块，再反向找query {#strict-csr}')
        text=once(text,'## 5. 为什么同样的k=2会有79与96','<SparseBlocksLab />\n\n[严格CSR参考结果]('+prefix+mapping['reference-v2/results.json']+')、[JSON快照]('+prefix+mapping['reference-v2/csr-example.json']+')和[独立源码]('+prefix+mapping['reference.py']+')保留全部边界。\n\n## 5. 为什么同样的k=2会有79与96')
        text=once(text,'所有3块大小×3预算×3方法×1024请求共27648项控制都保留；','[分组汇总]('+prefix+mapping['control-v1/summary.json']+')和[逐请求控制记录]('+prefix+mapping['control-v1/controls.jsonl']+')可查。所有3块大小×3预算×3方法×1024请求共27648项控制都保留；')
        text=once(text,'它用完整矩阵加mask实现数学参考，**不具备GPU稀疏kernel的计算节省**。','它用完整矩阵加mask实现数学参考，**不具备GPU稀疏kernel的计算节省**。这里按目标token平均LM、按有效query与组平均每层KL，再把层损失相加：\n\n$$\n\\mathcal L=\\frac{\\sum_b\\sum_{t\\in\\mathrm{target}_b}-\\log p_\\theta(y_{b,t}\\mid x_{b,\\le t})}{\\sum_b T_b}+\\lambda\\sum_\\ell\\frac{\\sum_b\\sum_g\\sum_{i=1}^{N_b}\\operatorname{KL}(p_{\\ell,b,g,i}\\Vert q_{\\ell,b,g,i})}{H_{kv}\\sum_b N_b}.\n$$\n\nT_b是4个目标token的数量，N_b是有效输入query数量；两种分母不同，padding不参与。拆microbatch时应沿用各自的全局分母。')
        text=text.replace('结果在model-check-v3/results.json','[实际诊断结果]('+prefix+mapping['model-check-v3/results.json']+')与[诊断程序]('+prefix+mapping['check-model.py']+')可核对')
        a=text.index('## 7. 扩展实验时记录什么');b=text.index('## 8. 六个自查问题')
        design=(L/'training-design.md').read_text(encoding='utf8');design=design[design.index('## 1.'):].replace('## ','### ')
        design=design.replace('验收是讲解正确、数据程序可复现、必要小检查及完整设计；昂贵训练与多GPU实跑不会成为新增发布门槛。','从CPU正确性检查起步；完整训练和多GPU路线应在资源与记录条件具备后分别执行。')
        design=design.replace('共享初始化、数据顺序、目标token数，','上面程序控制的local仅保留最近块，下面训练对照的local保留首块加最近块，二者需要分别报告。共享初始化、数据顺序、目标token数，',1)
        text=text[:a]+'<ProbabilityMergeLab />\n\n## 7. 完整训练与资源设计 {#full-design}\n\n也可下载[独立八节设计]('+prefix+mapping['training-design.md']+')和[资源公式估算]('+prefix+mapping['budget-v1/estimates.json']+')。三步诊断不替代完整训练、生成评价或GPU测速。\n\n'+design+'\n'+text[b:]
    text=once(text,text.splitlines()[0],'# '+title)
    write(R/'docs/zh-cn'/Path(slug+'.md'),'---\n'+json.dumps(meta,ensure_ascii=False,indent=2)+'\n---\n\n'+text)
p=R/'docs/.vitepress/theme/index.js';s=p.read_text(encoding='utf8')
s=once(s,"import SelectionBiasLab from './components/SelectionBiasLab.vue'","import SelectionBiasLab from './components/SelectionBiasLab.vue'\nimport SparseBlocksLab from './components/SparseBlocksLab.vue'\nimport ProbabilityMergeLab from './components/ProbabilityMergeLab.vue'")
s=once(s,"    app.component('SelectionBiasLab', SelectionBiasLab)","    app.component('SelectionBiasLab', SelectionBiasLab)\n    app.component('SparseBlocksLab', SparseBlocksLab)\n    app.component('ProbabilityMergeLab', ProbabilityMergeLab)");p.write_text(s,encoding='utf8',newline='\n')
notes={'models/index.md':'[MiniMax M3到M3.1](./minimax-m3)拆开长任务的注意力、视觉token、量化与草稿解码成本。',
 'papers/index.md':'[MSA带读](./minimax-msa)从选块预算讲到KL教师和LSE合并，并区分质量与效率证据。',
 'labs/index.md':'[Lab140：因果选块](./sparse-blocks)用原创修订档案、严格CSR和CPU梯度恢复检查证据完整性。',
 'models/minimax-m2-followups.md':'继续读[M3到M3.1](/zh-cn/models/minimax-m3)，观察稀疏注意力、多模态、量化和草稿解码怎样改变长任务成本。',
 'course/06-transformer/causal-attention.md':'进一步看[MSA带读](/zh-cn/papers/minimax-msa)与[Lab140](/zh-cn/labs/sparse-blocks)：选历史块之前也要遮住未来，当前块仍须遵守token级因果性。',
 'course/12-training-systems/flash-attention.md':'[MSA带读](/zh-cn/papers/minimax-msa#lse-combine)把LSE合并用于稀疏选块；[Lab140](/zh-cn/labs/sparse-blocks)检查局部输出直接平均为什么会错。',
 'labs/workflow-selection.md':'接着做[Lab140](/zh-cn/labs/sparse-blocks)，把“保留哪些历史消息”推进到“访问哪些KV块”，同时检查索引器梯度与恢复阶段。'}
for rel,note in notes.items():
    p=R/'docs/zh-cn'/rel;s=p.read_text(encoding='utf8');marker={'course/06-transformer/causal-attention.md':'\n## 练习','course/12-training-systems/flash-attention.md':'\n## 12. 练习与详解'}.get(rel,'\n## 8.' if '\n## 8.' in s else '\n<ContentDirectory')
    assert marker in s,rel;s=s.replace(marker,'\n'+note+'\n'+marker,1);p.write_text(s,encoding='utf8',newline='\n')
print(json.dumps({'new_pages':3,'widgets':2,'assets':len(assets),'checksum_entries':len(assets)-1}))
