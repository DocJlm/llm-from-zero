from pathlib import Path
import json,hashlib,difflib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-image-primary-v1'
def rec(name,status,scope,note):
    p=C/name
    return {'path':p.relative_to(R).as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'status':status,'scope':scope,'note':note}
def save(p,obj):
    with p.open('x',encoding='utf8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
rows=[]
configs={
'hf/HunyuanDiT-v1.2/t2i/clip_text_encoder/config.json':'CLIP文本目录的配置实际为BertModel，hidden1024、24层16头、vocab47020、maxpos512；配置上限不等于运行token长度，双语能力也不能仅从名称推出。',
'hf/HunyuanDiT-v1.2/t2i/mt5/config.json':'mT5 d_model2048、d_ff5120、24层32头、d_kv64、vocab250112；配置架构全ConditionalGeneration不意味着推理实际运行decoder，需看调用。',
'hf/HunyuanDiT-v1.2/t2i/sdxl-vae-fp16-fix/config.json':'4潜通道、四级block、scale0.13025、force_upcast false；不能与后续32/64通道VAE仅换参数就共享latent。',
'hf/HunyuanImage-2.1/config.json':'只有model_name，不能据此推断DiT层数、patch大小或计算量。',
'hf/HunyuanImage-2.1/vae/vae_2_1/config.json':'HYVAE2D，64潜通道、空间32倍、scale0.75289；2048方图的latent网格64×64，不等于后续Transformer token数。',
'hf/HunyuanImage-2.1/vae/vae_refiner/config.json':'AutoencoderKLConv3D，32潜通道、空间16时间4、scale1.03682；静态图只可先核空间形状，不能自动把时间4算成另一因子。',
'hf/HunyuanImage-3.0/config.json':'4096宽32层、32Q/8KV头、head128，64专家top8与共享；MLA/CLA均false；VAE16倍32通道scale0.562679178327931，ViT legacy字段不能当实际processor；旧auto_map模块名。',
'hf/HunyuanImage-3.0-Instruct/config.json':'同80B架构，auto_map转modeling_hunyuan_image_3；moe_drop_tokens配置false而README示例override true，采用前需查执行语义。',
'hf/HunyuanImage-3.0-Instruct-Distil/config.json':'同32层4096宽64专家配置，新增cfg_distilled/use_meanflow true；这是80B少步蒸馏路径，不能当论文TMP20B。',
'hf/HunyuanImage-3.0/generation_config.json':'pretrain/image，50步、CFG5、shift3、max_length12800；配置system字符串None需与真正空值区分。',
'hf/HunyuanImage-3.0-Instruct/generation_config.json':'instruct/think_recaption，50步CFG2.5、max_length22800/max_new_tokens2048；文字规划和图像采样两类预算。',
'hf/HunyuanImage-3.0-Instruct-Distil/generation_config.json':'8步，其他主要生成参数与Instruct相同；减少采样步数不等于模型缩小或已测6.25倍墙钟加速。'}
for name,note in configs.items():
    n=len((C/name).read_text(encoding='utf8').splitlines())
    rows.append(rec(name,'full_text_read',f'1–{n}，全JSON；字段含义只在已核范围采用。',note))
card_notes={
'HunyuanImage-2.1':'可见模型卡独立确认32倍VAE、DINOv2对齐、multi-resolution REPA、ReDA及MeanFlow。Report Coming Soon与PromptEnhancer 2509.04545是不同资料；架构图和改写训练图另记，不能按HTML注释冒充可见首页。',
'HunyuanImage-3.0':'重复行覆盖与141非匹配行逐段阅读；Instruct发布、少步路径和示例参数位置与仓库首页不同，未增加新的论文正文阅读。',
'HunyuanImage-3.0-Instruct':'573行中9非匹配行已读，固定HF身份与GitHub共用文本精确映射；不把多轮训练表述升级为已交付多轮API。',
'HunyuanImage-3.0-Instruct-Distil':'536行中14非匹配行已读，8步与80B配置一起判断身份；TMP20B未在本次四模型查询中识别，非全网未发布断言。'}
mapping=json.loads((D/'card-duplicate-map.json').read_bytes())
for m in mapping:
    a=(R/m['source']).read_text(encoding='utf8').splitlines();b=(R/m['target']).read_text(encoding='utf8').splitlines()
    covered=set()
    for block in m['identical_line_blocks']:
        i,j=block['source_lines'];k,l=block['target_lines'];assert a[i-1:j]==b[k-1:l]
        covered.update(range(k,l+1))
    for k,l in m['unmatched_ranges']:covered.update(range(k,l+1))
    assert covered==set(range(1,len(b)+1))
    rows.append(rec(str(Path(m['target']).relative_to(C.relative_to(R))).replace('\\','/'),'full_text_covered_by_dedup_and_read',
      f"全文{len(b)}行：已读GitHub README的精确相同行映射，加{m['unmatched_lines']}非匹配行实际阅读。图片另计。",card_notes[m['model']]))
save(D/'card-reading-completion.json',{'mapped_cards':4,'unmatched_lines_read':sum(x['unmatched_lines'] for x in mapping),'map_sha256':hashlib.sha256((D/'card-duplicate-map.json').read_bytes()).hexdigest(),'unmatched_text_sha256':hashlib.sha256((C/'hf/card-unmatched-text.txt').read_bytes()).hexdigest(),'coverage_verified':True,'note':'Original map retains its acquisition-time pending status; this later event closes text reading only.'})
rows.append(rec('dit/LICENSE.txt','full_text_read','1–77，全部许可及附录文本。','自定义社区许可，不简写Apache/MIT；保留版本/原始许可来源，不据此作个案法律解释。本批不分发上游代码、权重或图片。'))
rows.append(rec('image21/LICENSE','full_text_read','1–78，全部许可及附录文本。','自定义社区许可；地域与模型名称定义相对DiT不同，应随具体版本保留。'))
a=(C/'image21/LICENSE').read_text(encoding='utf8').splitlines();b=(C/'image30/LICENSE').read_text(encoding='utf8').splitlines()
ops=[{'tag':tag,'source_range':[i+1,j],'target_range':[k+1,l]} for tag,i,j,k,l in difflib.SequenceMatcher(a=a,b=b,autojunk=False).get_opcodes()]
save(D/'license-duplicate-map.json',{'source':rec('image21/LICENSE','full_text_read','all','source of mapping'),'target':rec('image30/LICENSE','full_text_covered_by_dedup_and_read','all','Full unified differences read; equal blocks reused.'),'opcodes':ops})
rows.append(rec('image30/LICENSE','full_text_covered_by_dedup_and_read',f'1–{len(b)}，对已完整阅读2.1许可逐差异阅读，精确重复映射另存。','发行日期和链接更新，定义j仍残留Image2.1字样，照实保留版本差异，不擅改上游文本。'))
rows.append(rec('dit/Notice','partial_text_read','仅1–45；曾输出截断的其他范围不计完整。','开头来源/组件许可目录已看；未采用的第三方长许可不扩张为全面审计。'))
rows.append(rec('image21/NOTICE','partial_text_read','仅1–20。','仅观察开头来源与第三方声明；剩余文本未宣称已读。'))
visuals={
'dit-v1':{
2:'中国元素精选展示：诗词/习语、食品、龙和景观；英文是翻译说明，不能当同条件双语生成对照。',
4:'动物、服饰、场景长提示图文可见；精选展示不是全部条件满足率。',
6:'鸟由木变玻璃/陶瓷与猫背景改写保留大体构图、细节改变；固定seed不是像素不变承诺。',
7:'图6中心插值与朴素坐标对齐对比；网络skip不含空间下/上采样层级。',
8:'图7 self/cross/FFN、T5投影后长度拼接；公式2两轴共用S/h，短轴居中子区间。',
10:'图8标签/世界知识注入caption；图9对话MLLM输出文本给DiT，两个模块。',
11:'交互类型/主题/编辑类型分别组织；不可把各列表长度乘积当实际样本数。',
16:'表1Hunyuan四维74.2/74.3/95.4/86.6、overall59.0；不是四维均值。消融另用0.7B/COCO256。',
17:'skip/RoPE/双编码/长度concat曲线已看；曲线交叉，不能称每步全胜，未转录作者日志。',
22:'主体树根与选定分支层级已看；未逐一抄录所有叶节点，不记万类实体全读。',
23:'风格树根与选定分支层级已看；未逐一抄录所有叶节点。',
24:'采集/标签/铜银金训练层次与convoy反馈环路；教学习题需另留冻结测试。',
25:'七项权重5/20/5/10/20/10/20共90%，余10%内部多轮；对外是否重归一不明。'},
'image30-v3':{
2:'多比例精选图可见，单个方程例可算对不代表技术文字普遍正确；不提取总体准确率。',
4:'OCR/IP辅助caption、双向验证接受/拒绝流程；核查器也可能错。',
6:'同A13B骨干，理解接ViT+VAE，生成VAE速度输出；并非离散像素逐词预测。',
7:'训练早期noised Gen对所有后续query挖洞、独立clean Cond供后续使用；文字二维位置在对角线，图像展开二维，不是一图一位置。',
9:'四阶段冻结部件与VAE256/512/1024、ViT512；不能拿旧config224直接解释实际训练输入。',
10:'80B少步蒸馏与20B剪枝两条路径；24GB设备主张属于后者而非现有80B模型卡。',
11:'SSAE500提示3500点12领域，中英雷达图已看；不凭图估精确小数/语言子集样本量或置信区间。',
12:'GSB四类别与专家热图已看；2.64和1.17是净胜百分点；专家图先按模态归一，KL方向/零频处理不详，编号0..64措辞有歧义。',
13:'v3结尾仍称T2I-only/I2I future，与Instruct已发布信息有时间不一致；保留差异。'}}
vrows=[]
for paper,pages in visuals.items():
    for page,note in pages.items():
        row=rec(f'papers/{paper}-render/page-{page:03}.png','visually_inspected',f'PDF第{page}页；具体看图范围见note。',note)
        row.update(paper=paper,pdf_page=page);vrows.append(row)
assets={
'image21/assets/gsb.png':'vsSeedream3四类22.20/23.56/35.62/18.62；vsQwen33.48/30.59/18.02/17.90。第二项合99.99为显示舍入，不擅自归一。',
'image30/assets/gsb_instruct.png':'研发/用户偏好分开：NanoBananaPro -1.43/-2.60，Seedream4.5 7.13/10.48，QwenEdit2511 23.59/34.71；不可与base T2I净胜差合并。',
'hf/HunyuanImage-2.1/assets/framework_overall.png':'MLLM→Token Refiner与ByT5→MLP两路文字，图像patchify；前1/3N双流、后2/3N单流，双流分别调制/门控、联合attention，单流attention/MLP并行拼接。图没有绝对层数或runtime patch大小。',
'hf/HunyuanImage-2.1/assets/framework_prompt_rewrite.png':'SFT初始化改写器；GRPO阶段仅改写器火焰图标，绘图模型和AlignEvaluator雪花冻结；原始prompt另送评价器约束意图，平均检查点奖励。完整数学需另读PromptEnhancer报告。',
'image21/lfs-assets/demo_case5.png':'卡通男孩骑狮子、草原背景；两行英文大标题和底部标语可读，未与缺失的完整生成日志比对，也不推断总体文字准确率。',
'image21/lfs-assets/demo_case6.png':'卡通人物与城市/黄车，顶部两行英文大字可读，背景招牌不是同等清晰；精选单图不能证明所有小字可靠。'}
for name,note in assets.items():vrows.append(rec(name,'visually_inspected','整张图像实际查看；不推断未给出的采样选择过程。',note))
assert len(vrows)==28
save(D/'visual-reading-v1.json',{'PDF_pages_rendered':26,'PDF_pages_viewed':22,'standalone_assets_viewed':6,'rows':vrows,'rendered_unviewed':{'dit-v1':[18,19,21],'image30-v3':[8]},'lfs_failure_resolution':'raw .png files were 132-byte Git LFS pointers; media bytes retrieved at pinned revision, size and SHA256 checked; pointer itself not counted as image viewing.'})
rows+=vrows
p=R/'research/reading/hunyuan-image-primary-files-v1.jsonl'
before=p.read_bytes();existing=[json.loads(x) for x in before.splitlines()];assert len(existing)==48
assert not {r['path'] for r in existing}&{r['path'] for r in rows}
with p.open('ab') as f:
    for row in rows:f.write((json.dumps(row,ensure_ascii=False)+'\n').encode('utf8'))
save(D/'reading-counts.json',{'previous_records':48,'new_records':len(rows),'total_records':48+len(rows),'PDF_text_pages':42,'full_text_files_direct':20,'full_text_files_dedup_plus_differences':5,'partial_text_files':2,'PDF_pages_viewed':22,'standalone_images_viewed':6,'Datawhale_credit':0,'runtime_source_full_read':0})
print(json.loads((D/'reading-counts.json').read_bytes()))
