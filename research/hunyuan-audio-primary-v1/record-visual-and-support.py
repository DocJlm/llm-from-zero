from pathlib import Path
import json,hashlib,difflib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-audio-primary-v1'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(name,obj):
    with (D/name).open('x',encoding='utf8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
# Manually authored observations AFTER actual view_image calls; no rendered-only credit.
notes={
'foley-v1':{
3:'图2区分SigLIP2语义和Synchformer同步；联合音画self-attention之后才由AV查询文本；单流保留音频。图示同步也进入time分支，现有YAML sync_modulation=false，待代码确认实际分支。',
4:'图3插值/交错RoPE示意与图4训练用ATST目标分开；不能从箭头猜测还原长度或REPA归一化。式子为负余弦相似而非推理阶段多调用一位教师。',
5:'数据流程从场景切分、静音与带宽进入质量和对齐筛选，再到检测/分类/描述；箭头不说明阈值敏感性与各阶段保留比例。',
6:'三表逐行复核了Kling/VGG/MovieGen及各列方向；Foley并非所有指标最优。VGG的IS16.14低于MMAudio21，MovieGen的CLAP.33低于.35。缺失横线不能算零。',
7:'表4三个数据集的128维行均完整核对，合并单元格避免错配；表5 joint-only在PC/CLAP更优，表6 ATST并非CU第一。表7 Layer12 PC2.84加粗与向下箭头及Layer16 2.74不一致，采用数值与列方向。',
10:'附录高质量标签以有效采样率16kHz为界，与主文32kHz筛选的关系未解释；视觉页确认不是抽取漏掉比较符号。',
11:'三张雷达图缺少可直接还原数值的统一刻度；有轴并非Foley最外，不以多边形面积替代分项表。',
12:'图12四场景的视频静态帧与生成/真值频谱可见，但缺少完整数值坐标；只看静态排版不能测事件时间误差、判断音质或称播放/听核。'},
'auk-v1':{
1:'首图各评测维度分开，MMAE青色Flash13.85、蓝色基础12.44；放大裁图后颜色和标签与表7一致，初看小图的疑问已解除。',
3:'图2五类统一接口展示声音生成与编辑，不是联合生成视频。声学操作、语义内容和选择性去除各有不同保留条件。',
5:'图3数据构造连接同说话人的不同语句，训练实例的组合扩增不等于新增独立录音小时；增强/分离目标不应与输入混合文件混用。',
8:'架构图冻结MLLM及VAE，语义层融合与声学参考各走一路；双流之后单流。图上×32及t均匀为示意，实际公开配置与训练logit-normal应单独核。',
9:'VAE图核非因果编码、因果解码和中间latent轴；normalizing flow只在训练密度路径，不能误写为生成器也必须从变换后latent解码。',
10:'式1至3的均值/方差与重建/KL路径可分辨；三帧lookahead在解码器入口，不等于整条MLLM加DiT链零延迟流式。',
11:'条件流训练噪声0到数据1，参考与目标沿序列拼接；mask分母是有效帧数，逐特征平均仍需看实现。表1五类采样概率分母明确。',
12:'分层dropout有独立总撤除覆盖；ordinal偏好关系1>0、2>0、2>1先各求均值再加权，避免候选数多的组自动占大权。',
13:'编辑偏好训练文字确实印作104 optimizer updates，另裁图确认，不自动改成10^4。内容奖励的指数项与容错门控是两套判断。',
14:'说话人奖励仅在内容通过的候选中标准化；500更新和500采样步是不同数。CA/DM分开重加噪，不当同一t的简单相减。',
15:'式16分离样本的损失对为clean regression与0，即同时排除学生DMD与fake-score学习；PE外置可绕过，先校验参数再采样。',
16:'式17六种时长规则逐项核，UTF8字节比不是字数或token比；表2 32/4NFE与4.5倍作者计时分开。',
17:'总表跨数据集保留各自指标，MMAE IFR/CR基础更高但EMR Flash更高；不可混列平均一个总冠军分。',
18:'表4三域四项重建分逐行可读；生成测试明确三次均值且无额外PE，不能套用MMAE的启用PE条件。',
19:'IFR/CR是规则层平均，EMR是所有规则同时成功；识别保留、未编辑部分WER与操作成功要分别报告。',
20:'VCTK500句×8退化=4000，2kHz是有效截止而非WAV采样率；跨任务/语言迁移是作者定性观察，结尾承认自由指令仍依赖PE。',
29:'表5英文WER、中文CER分列；VoxCPM2普通中文CER0.97低于AuK1.02。表6不同语言APS/DSD/RP各自比较，缺项不能补零。',
30:'表7星号基线限定≤10秒；表8/9编辑内容和未编辑区都要评。表10中英语速RDE、音量RAE均有Ming更优的反例，不能以低WER代替目标控制。',
31:'DNS感知与识别排名不同；Libri2Mix Flash感知较强但WER10.07高于基础9.12；VCTK Flash六项优而基础SIM.97较高。'}
}
visual=[]
for paper,pages in notes.items():
 for page,note in pages.items():
  p=C/f'papers/{paper}-render/page-{page:03}.png'
  visual.append({'path':p.relative_to(R).as_posix(),'sha256':sha(p),'paper':paper,'page':page,'scope':'rendered_page_actually_viewed','observation':note})
extras={
'papers/auk-v1-render/preference-updates-crop.png':'放大p13，104是同行普通数字，不是10的上标4；按印刷保留并列实现核查问题。',
'papers/auk-v1-render/chart-crop.png':'放大p1图：青色Flash13.85、蓝色AuK12.44，与表7无倒置。',
'auk/assets/performance.png':'README大图复核全部评测面板，MMAE颜色标签与论文一致；图值为上游报告，不是本书重跑。',
'auk/assets/arch.png':'README架构与论文图4相符：语义条件含可选音频，VAE参考另一路，图上×32与t~U[0,1]不覆盖正文实际配置。',
'foley/assets-lfs/pan_chart.png':'实际文件是WEBP而非后缀暗示的PNG，LFS OID/长度均同；雷达图无统一可还原刻度，不能从面积推全指标最优。',
'foley/assets-lfs/data_pipeline.png':'真实LFS PNG：两组质量/音画对齐过滤框先于分类描述；图中没有各过滤器阈值与存活率。',
'foley/assets-lfs/model_arch.png':'真实LFS PNG：REPA是训练辅助路径；音画self-attention后AV query/text KV cross-attention，不能把文本塞进同一第一层自注意力描述。'}
for name,note in extras.items():
 p=C/name;visual.append({'path':p.relative_to(R).as_posix(),'sha256':sha(p),'scope':'static_image_actually_viewed','observation':note})
save('visual-reading.json',visual)
support={
'foley/README.md':'全文文字；XL1.3B与XXL3B、48kHz与50Hz、任务/部署入口已区分，ALL metrics宣传受原表反例约束；外链演示未播放。',
'auk/README.md':'全文文字；五类任务与Base/Flash、独立Qwen编码器和VAE依赖已分开，30秒边界与PE配置不能视作训练报告的全部配方；演示未听。',
'foley/LICENSE':'全文含附录，固定Tencent Hunyuan Community版本；地域/再分发/其他模型训练条款保留原文身份，不把下载代码等同于MIT或Apache授权。',
'foley/NOTICE':'全文明确主项目社区协议、Synchformer第三方MIT；不能用依赖MIT覆盖整个项目。',
'foley/INSTALL.md':'全文含代码块；源码/包入口、特殊依赖与GPU建议为文档声明，未安装或运行；安装说明不证明模型按所列设备可用。',
'foley/pyproject.toml':'全文只是black/isort/flake8/mypy工具配置，没有主许可声明；setup.py的包元数据仍需另核。',
'foley/configs/hunyuanvideo-foley-xl.yaml':'全文：12+24块、1408/11头、128维50Hz；sync_modulation=false且add_sync_feat_to_audio=true，须追实际forward。',
'foley/configs/hunyuanvideo-foley-xxl.yaml':'全文：18+36块、1536/12头，与主文大模型规格相符；REPA层8和论文层消融不能直接套同一索引，flow_reverse需代码闭合。',
'auk/LICENSE':'全文MIT及Tencent范围声明，训练/推理代码和公开权重属于该声明；Qwen等外部依赖仍各自保留许可。',
'auk/pyproject.toml':'全文：torch2.7系列、transformers范围，gradio/comfyui/train是可选依赖；公开CLI不等于已安装。',
'auk/docs/COOKBOOK.md':'全文与全部代码块；歌词需清唱，增强/分离保存等长，速度要显式目标时长；情绪段写等长但论文用κ系数，须区分有无PE路径。',
'auk/docs/FINETUNING.md':'全文与样例；target duration驱动动态批，2700帧≈54秒且max8；参考长度如何计入待代码。恢复宣称的model/EMA/optim/scheduler不保证RNG逐位续跑。',
'auk/docs/DISTILL.md':'全文与样例；公开Stage1默认CFG3而论文2，task_routing默认false而论文分流；必须查launcher/覆盖后生效参数，不能直接把文档默认称论文复现。',
'hf/foley/config.yaml':'全文：相较GitHub XXL多use_mmaudio_singleblock:true，潜在结构兼容性需跟构造器；模型卡checkpoint与GitHub配置不可混用。',
'hf/foley/config_xl.yaml':'全文；内容与GitHub XL同字节将在清单去重，但本次确实逐项显示阅读。',
'hf/auk/config.yaml':'全文：10+20层、1536维24头、64维/480降采样；causal:true不能消去论文三帧lookahead，Qwen隐藏层数量待实现。',
'hf/auk-flash/config.yaml':'全文：结构同Base，名称/vae路径不同；少步和CFG不在此文件，需要加载器/metadata/CLI覆盖链。'}
rows=[]
for name,note in support.items():
 p=C/name;rows.append({'path':p.relative_to(R).as_posix(),'sha256':sha(p),'lines':len(p.read_text(encoding='utf8').splitlines()),'status':'full_text_read','observation':note,'commands_executed':False})
for key,base in [('foley','foley'),('auk','auk'),('auk-flash','auk')]:
 p=C/f'hf/{key}/README.md'
 rows.append({'path':p.relative_to(R).as_posix(),'sha256':sha(p),'status':'full_text_read_by_exact_line_mapping_plus_all_differences','mapping':'hf-readme-line-mapping.json','source':f'{base}/README.md','observation':{'foley':'补读全部变动：社区许可元数据、EU标记、命令config_path与删减展示；相同段落映射到本次已读GitHub README。','auk':'补读全部变动：Base权重身份、MIT、SGLang-Omni入口和论文引用；链接工具只发现未审计。','auk-flash':'补读全部变动：Base模型关系、四步蒸馏身份、MIT和引用；未把少步名当质量同等证明。'}[key]})
for target,source in [('hf/foley/LICENSE','foley/LICENSE'),('hf/foley/NOTICE','foley/NOTICE'),('hf/auk/LICENSE','auk/LICENSE'),('hf/auk-flash/LICENSE','auk/LICENSE')]:
 assert (C/target).read_bytes()==(C/source).read_bytes()
 rows.append({'path':(C/target).relative_to(R).as_posix(),'sha256':sha(C/target),'status':'full_text_read_by_byte_identical_mapping','source':(C/source).relative_to(R).as_posix(),'observation':'固定模型卡许可文件与本次逐行已读仓库文件同字节；不增加独立协议数量。'})
save('support-reading.json',rows)
print(json.dumps({'visual':len(visual),'pdf_pages':27,'support_files':len(rows),'direct_full':len(support),'mapped':7},ensure_ascii=False))
