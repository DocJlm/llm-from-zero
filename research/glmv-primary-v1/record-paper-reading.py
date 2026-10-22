"""Record the 42 pages actually read and 23 original PNGs actually inspected in this session."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent;M=R/'research/manifests/glmv-primary-v1.json'
notes={
1:'标题/摘要与图1已读；v6正文已含4.6V，不能只按旧标题讲两型号。雷达各轴尺度不同不比较面积；柱图标+10.6%依Accuracy纵轴实际表示分数差，不能自动说相对提升10.6%。两条Symbol/ArialUnicode渲染警告保留，图文可见。',
2:'42基准8类别、106B-A12B与9B路径及预训练/SFT/RLCS介绍完整；摘要/引言宣称4.1V胜72B的29项需对照原表逐行，不把参数小直接等同部署成本低。多域泛化是待验证经验，不是全域必正。',
3:'架构AIMv2-Huge、MLP、0414或4.5-Air语言底座，视频3D卷积时间压缩2，单图复制；2D-RoPE与原可学习绝对位置并存。式1半格中心归一化/式2bicubic原图已核；LLM3D位置与字符串时间戳分开。引用[13]是2024ChatGLM，不能当2025两底座的完整训练来源。',
4:'图2含三模态拼接与时间标记；1574/5187/13650为图示token数，不能跳过整数resize/patch/merge与边界标记按原像素直接算资源。图3只比较MathVista非选择题子集pass@1..64与InternVL3-9B-Pretrain，样本数/置信区间未给；基座上限只是arguably，不是数学证明。',
5:'图4两例重描述把singing改为可见栖枝、去日期但保留地名；地名来自原文本，不因图片重述被独立核实。100亿图文原池不等于最终样本；规则/CLIP>.3/概念重采样/recaption混合比例分工，阈值本身不保证正确性。',
6:'网页信息密度筛选与1亿数字书籍原池、220M OCR三来源、40M自然grounding与140M GUI QA均区分来源/最终量。DOM渲染box不同于模型成功动作；自动标注仍有误差。视频人工细粒度动作/字幕/镜头标注与双模态去重，不代替实际质量审计。',
7:'5000万指令样本与污染检查声明；预训练8192×1536×120000、长训32768×1536×10000，4.6V另131072×128×2000。乘积仅槽位上限，packing实际有效token未知；EP8/PP4与额外CP4不直接给总GPU数。初期无视频，长训加入。SFT跳过短CoT是流程选择非知识注入不可能的定理。',
8:'长CoT标准think/answer/唯一box协议，4.5V去answer；文称标签special需核发布配置。4.6V工具XML格式是序列化，不保证权限/语法永不失败。质量过滤与回流RL样本、全参SFT32K或4.6V128K/全局batch32，工具提示仅资料未执行。',
9:'4.1V纯thinking，4.5/4.6V混合/nothink空思考；从think样本answer构造非思考样本的经验结论不扩大。RLVR与RLHF跨领域、去KL/熵/动态扩采样与基础设施是组合条件，不能从结果单独归因一种方法。',
10:'从可验证任务、去随机猜测选择题到难度分级/pilot。奖励先抽最终答案再按任务比较；LLM抽取遇长循环与异型答案失准，所以使用显式box。某弱域verifier可连累整体是图例经验，不等于任何微小错误都必崩溃。',
11:'图5实际查看：训练奖励与独立评测脱钩，多图奖励后期升而STEM/综合指标降，不能把reward曲线当能力曲线。泛泛区间/近光速回答骗裁判是作者例。43与43.0数学/OCR语义不同，box提取与域判断要拆；样式规则与真实性也不同。',
12:'表1全部行列已看；OCR连续编辑距离、grounding阈值框比例、图表年份例外与物理单位分支，不能都叫二元精确匹配。空字符串分母与框分配需实现核查。RLCS离线多模型pass@k+人工、在线分级，按能力重采样中等难度，未公开完整档位/权重函数。',
13:'ratio=1/(1-invalid_rate)再做EMA，与先平均比例再求倒数不同；invalid=1、EMA系数/初始化/上限/不足批处理未详述。全对/全错同题组仅在无其他损失等条件下无相对梯度。force answering插入终止思考但仍需输出预算；去KL/clip-higher/批量经验不普适。1000vs2000 SFT可终点同分不证明所有基座等潜力。',
14:'本报告per-sample更稳定、均值奖励无明显差别，与语言4.5 token归约收敛经验条件不同。top_p1防乱码是作者观察/假说，不应视作充分条件。DP长度平衡/packing/按sample数累积才对应整体样本目标；半耗时是该系统观察，不是本书实测。',
15:'表2全部42行原图已读，修提取行错位。GLM4.1V RefCOCO85.3/LV44.0与附表87.4/45.1不一致；OCR Kimi86.9高于被加粗GLM86.5，不盲信粗体。4.6V若干列退步/Geo缺值，不能所有项都赢。OSWorld/WebVoyager100步，标星自复现、缺值不补0。4.1V对72B严格逐行计数待保存42行核算。',
16:'评测42条目含中英MMBench/字幕分支/单多WebQA，不是42独立能力。vLLM图/SGLang视频、8192输出、图6144/视频48000预期输入与GPT4o2024-11-20条件。成功请求率至少95%，生成/API失败样本排除，分数有条件分母且各模型可能不同；不自动公平。全文all-bench领先表述需用原表例外限制。',
17:'OCR非思考/其他模型更高的例外与SOTA概述相区别。跨域5组从同一4.1V SFT开始；单域所见样本数等于混合中该域数量，不是全训练总量/总算力相等。未训练通用VQA检验迁移，不能外推所有新域。',
18:'图6的25格实看：MixAll +6.6/+5.2/+30.1/+6/+3.4只在3/5评测域超过每个单域；grounding单域30.4、GUI单域9.2更高。OCR到grounding−14.5、grounding到OCR−4.6显示负迁移。颜色逐列归一化，不跨列比绝对红深。最终答案正确不保证中间推理正确，作者明确承认。',
19:'局限与贡献者全读：RL设置敏感、遮挡/杂乱/不清视觉细节可诱发猜测；中间推理验证/新基准与纯文本迁移属于未来方向，不作已完成实验。贡献者名单不转授其他文章阅读信用。',
20:'参考[1]—[17]逐条读；AIMv2/DFN/数据卡与主报告来源分工可用于后续追溯。参考[13]仍是2024家族报告，不能单靠引用支持0414/4.5-Air完整版本。此处是书目阅读，不是17篇正文通读。',
21:'参考[18]—[34]逐条读，GUI/视频/grounding/文档基准各有独立协议；[27]实际BLIP2，用作LAION115M描述需区分文献与数据身份。仅记录入口，未因此执行环境或读这些论文全文。',
22:'参考[35]—[47]前段含MiMo-VL与长Gemini作者名单实际文字已读；Design2Code URL排版被断开，后续采用应回原入口核，不从坏URL猜下载物。未给被引正文授信用。',
23:'本页全为[47]Gemini长作者名单续页，所有显示文字已读；这是同一书目条目，不多计论文、页外内容或方法理解。保留页级证据而不是以下载替代阅读。',
24:'读完[47]作者尾/标题与[48]—[50]含Kimi作者前段。旧Gemini2023书目不等于2025Flash系统卡或当前API说明；Gemma/Robotics/Kimi入口未因出现于引用即成正文已读。',
25:'[50]尾与[51]—[66]完整读；基准/模型/数据/弹性推理/DAPO分清。DAPO与elastic reasoning是方法线索，不为本文未公布ratioEMA超参或强制回答细节自动补齐。',
26:'[67]—[74]全文，包括MMMU/Pro、GLIPv2、MathVerse/MMVU、InternVL3、MMC4、DynaMath；引用条目总计74，只有当前GLM-V报告新增正文通读。',
27:'图7原/渲染UI及图片中的HTML/React代码可见部分实际读；代码以省略号截断，含外部CDN不执行。两图布局近似但不是像素同一，也不能证明交互功能通过。原文请求不是本任务新指令。',
28:'图8三帧与英文输出全读；手肩动作可见，但头部触摸/亲属或恋爱关系等在展示帧中不足以独立核实。只查看论文静态蒙太奇，未播放源视频；详细长描述不自动等于每项准确。',
29:'图9同三帧与中文完整输出已看，属于另语言回答而非另一段已播放视频。反复爱意/关系判断需与可见动作区分，教学可借其失败提醒，不能把叙述风格当事实证据。',
30:'图10三杯与纸巾的静态序列已看，文本从渗透/毛细摇摆到最终毛细解释。只确认示例结构与图示现象；不把中间推理全正确或空杯一定填满当新实验结论，未做物理试验。',
31:'图11日历/红框/JSON动作全读；这是点某日期的一步，不是已创建15分钟事件。今日高亮和缺失历史应保持条件，原文预约请求不执行；0真实日历操作。',
32:'图12信息图与回答全看；按图内annual profit挑对象再用旁注找segment，注意profit不是margin/revenue。图有不同CY/FY时间/汇率舍入，不把数值当当前公司财务事实或投资建议。',
33:'图13城堡与位置推断全读；外形匹配只是作者模型给出的候选，缺独立地点真值，不授地理定位正确性验证。未外扩成旅游/地理资料核查。',
34:'图14输入与修正代码图片全部可见行实际读：left从1改0、right从len改len−1，跳非字母数字/小写比较。文字行号与截图有偏移；静态检查不等于执行代码或完整编码基准，未执行上游。',
35:'图15题图/四选项/化学回答已看，模型选C；部分对聚合物/酯水溶性的泛化解释不能据最终选项就宣布正确。未把此化学例子变成新的化学教程或实验结论。',
36:'图16原题与数学式实看，恢复提取时错位根号：PA=AB=sqrt2，D=(sqrt3+1,0,0)，O=(1,0,0)，余弦sqrt2/3。图中坐标等距可核，不将文本提取乱码当作者计算错误。',
37:'图17的42张金融文档缩略图与中英输出已看，但缩略图不等于读过底层42页研报。中文星际之门与英文Starlink名词不对应可见，不能将长摘要和正确理解等同；未采用其行业/商业判断。',
38:'图18绿点杯、键盘、鼠标与答案全看；给定移动到键盘左侧后判断相对方向，是条件空间推断，不是执行真实移动或长期动态规划验证。',
39:'图19原图/红框和[835,626,931,883]全看；坐标须按图宽高千分制解释，不能直接当像素。人物关系称呼来自原prompt，不额外根据外观推断；未执行检测器。',
40:'图20三张图、两次crop请求及返回全看；第二次仍引用img_url_1原图，不能按第一裁剪图继续套相对坐标。工具schema0..999和B.3乘1000的边界要另核。只读论文静态调用示例，未执行crop/购物或价格查询；商品细字未取得原图独立核金额。',
41:'附录B/C全文；Design2Code direct无增强/自修，o4-mini视觉judge、阈值>=80得到比例，不是原CLIP指标/平均相似分/功能测试。GUI两版本agent文档只是入口未读；grounding宽高归一化×1000，不同括号等价需解析。28任务23领先是旧表范围。',
42:'表3全部原图已读，5项非最佳与23/28可对上；比较组Kimi为A3B而非保证总参<10B。GLM4.1RefCOCO87.4/LV45.1和表2不一致，QwenMotionBench缺值不补零；第三方SoM/无障碍树条件单列，不合并为相同纯视觉设置。'
}
assert set(notes)==set(range(1,43))
original=M.read_bytes();(O/'manifest-before-reading.json').write_bytes(original);m=json.loads(original)
rendered=json.loads((O/'render-batch-1.json').read_bytes());viewed={r['page']:r for r in rendered}
visual=[]
for r in rendered:
 b=(R/r['path']).read_bytes();assert hashlib.sha256(b).hexdigest()==r['sha256']
 visual.append({k:r[k] for k in ['page','path','bytes','sha256']}|{'actually_viewed':True})
rows=[]
for p in m['pages']:
 i=p['page'];p['state_when_acquired']=p.pop('reading_status');p['current_reading_status']='full_text_read';p['png_actually_viewed']=i in viewed
 row={'source':'GLM-V report','version':'2507.01006v6','url':'https://arxiv.org/abs/2507.01006v6','page':i,'status':'full_text_read',
      'text_sha256':p['sha256'],'png_actually_viewed':i in viewed,'note':notes[i],
      'scope':'complete printed text including references; all 20 numbered figures and 3 tables inspected, embedded excerpt omissions remain omissions; no source video playback or underlying report reading'}
 if i in viewed:row['viewed_image']=viewed[i]['path']
 rows.append(row)
out=R/'research/reading/glmv-v6-pages.jsonl';assert not out.exists()
out.write_bytes(('\n'.join(json.dumps(r,ensure_ascii=False) for r in rows)+'\n').encode('utf-8'))
(O/'visual-reading.json').write_bytes((json.dumps(visual,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
m['paper_license_url']='https://creativecommons.org/licenses/by/4.0/'
M.write_bytes((json.dumps(m,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
print(json.dumps({'pages':len(rows),'visual_pages':len(visual),'figures':20,'tables':3,'upstream_code_executed':False}))
