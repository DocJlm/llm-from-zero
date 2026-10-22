"""Record only the pages actually read and original page images actually viewed."""
from pathlib import Path
import json
R=Path(__file__).resolve().parent
p=R/'paper-progress.json';j=json.loads(p.read_bytes())
j['printed_text_read_pages']=list(range(1,31))
j['viewed_original_png_pages']=[1,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,21,22,23,24,25,26,27,28,29,30]
j['partial_pages']={}
j['status']='full_paper_read_with_26_original_page_images_not_all_cited_sources'
j['notes'].update({
'11':'文字抽取首次截断，后由完整原页图补读全文与图4/5全部小图；不把caption小于0.3%接受率自动当图中接受长度差。reasoning64K/SWE128K200turn；veRL异步+SGLang，LR1e-6或2e-6。',
'12':'图6与表3实际核图。gamma3却length接近3.7，含bonus与否不能混记；Agent旧3.6Plus99.1高于3.7Max94.6/Plus98.6，MTBenchMax73.2低于Plus74.3，跨代跨loss不可归因纯规模。',
'13':'图7五张latency子图与图8三散点图全看：系统step与rollout分开，1.5—1.8倍/2.4倍是作者实验。斜率-1.68到-.06是特定范围经验拟合，非所有分布的定理；训练步进度非可换算GPU费用。',
'14':'图9/10原图看。图10caption entropy gap/RS的r=-.54、KL/RS的r=.13，与图内图例r=-.16、r=-.32不一致（细字另大图复核）；保留冲突，不选一个冒充核定。图9样本24组合r=.81不能推出每个系统收益。',
'15':'图11四panel看；7.3称TO因target top1交换而从接受跳到拒绝，与本论文TO接受概率p(argmax q)定义不符：固定q时p从.31到.29连续，非1到0。7.4固定logits正温度熵单调成立，不自动推出任意p,q接受率单调。23/24不是普适部署保证。',
'16':'图12两图/13全部看：图12b两均值随输出长度总体上升，7.6正文说初高后降，不能用正文代替所示曲线。图13有一个No-RS更好的点，与23/24一致；阴影未明确统计含义不称95%CI。图12aRS在高温也下降。',
'17':'图14两panel看：均值约3.7但周期起伏，最大到4；top10k曲线早终止并恶化、top20k略慢，不能造完整训练日志。7.8最终采用全词表融合TV，后附录称topK误差可忽略与此存在张力。相关工作只按本篇已读，不把参考文献链接计全文。',
'18':'相关工作末尾/结论/limitations/参考文献前段全读。明确均匀/比例错配假设启发式而非已证明；覆盖外高熵下可需TV联合训练，不能摘结论写永远无需在线更新。首次提出的优先性是作者主张未独立穷尽检索。',
'19':'参考文献页全读，仅书目核对，未声称其中所有论文全文已读。GLM5.1/Kimi2.6日期为引用metadata，独立来源核查另做。',
'20':'参考文献页全读；LKloss/OPD/D-pace等为后续入口，非本批全文范围。',
'21':'参考文献尾与附录A链式推导逐式及原像读：target detached，S=sum q I(q<=p)；相等点是选定次梯度，不是唯一导数。',
'22':'附录B/C原文原像读：forwardKL梯度q-p同样绝对值<=1；reverseKL q(log(q/p)-KL)需p>0等支持条件。q近0梯度小不等于target质量小；loss梯度结构不自动规定有限容量最优误差。',
'23':'附录C结论排序不是一般数学优劣定理；无限容量三者q=p同最优。D1/2 again把maxp视H单调函数，Jensen下界不足；有效支持阈值计数不等于expH。',
'24':'D2/3所有式20—27及原像读。下界函数不直接约束函数导数；tail上|q-p|<=q只有p=0等条件，p近0需保留误差项。每token误差上界不证明每处都饱和到sigma，更不自动得TV近似sigma*expH/2。',
'25':'D3/4原像确认Pinsker有根号；文本抽取漏掉。原像Cauchy等号条件写|eta|成比例sqrt(p)，按其展开应为成比例p；二阶KL近似+CS不是全域严格Pinsker证明。高q不保证梯度强，因为还乘(I-S)。',
'26':'D4式33—41全读原像看：同时更新全部logits需减logZ变化，不能只看自己z增就保证q增；bounded log-ratio明确额外假设。tail要p和q总质量小，q小本身不足。',
'27':'D4/E全读原像看：Adam可能改变q比例梯度；有效支持内假设推广全词表时需加tail残差。alphaRS>alphaTO当且仅当TV<1-p(yhat)严格成立，但不是吞吐充分条件。',
'28':'F算法1/2与G开头全读原像看：clamp若触发backward需导数掩码，伪码未给；缓存m/D/S与TP allreduce注意归一化。topK negligible说法不能覆盖p17实测退化。TO与RS分别argmax/采样q，外链PR尚待读。',
'29':'G1/2算法3全读原像看：所有gamma草稿接受后应在新prefix采额外位置gamma+1，伪码只提供p1..pgamma并复用pgamma，存在索引歧义/差一风险，须实现核查。CDF>=在u=0可选零概率格，工程需严格边界。缓存完整q是O(gamma*V)，非无代价。',
'30':'算法4与G2续全读并看原图；allaccepted同样复用zgamma需核对额外位置。Gumbel应加到已按目标温度/截断定义好的log residual，不可重复温度；log0=-inf与全零分支须处理；不是已运行Triton/vLLM。'
})
j['visual_corrections']=['图3原图为total黑/entropy紫/mismatch红，caption灰/橙/绿不一致。','图10图例细字待额外放大确认具体r，冲突已看见。','第15—17页文字与12—14页图片有一次工具输出被上下文截断；未据此计读，本轮重新完整显示后才登记。']
p.write_bytes((json.dumps(j,ensure_ascii=False,indent=2)+'\n').encode())
p=R/'blog-reading-progress.json';j=json.loads(p.read_bytes())
j['glm-5.1']={'body_lines_read':[[1,283]],'status':'full_visible_body_read_visuals_pending','notes':[
'600多提交/6000多工具调用21.5k QPS对50turn3547不是同预算对比；Recall>=95%约束不允许把红叉失败轮当合格纪录。',
'KernelBenchL3 50题各单H100/1200turn，eager baseline/独立CUDA context、atol=rtol1e-4，双模型审计取较低speedup且cap50；3.6对4.2是几何均值而非所有题都快。',
'Linux桌面是8h自评循环演示，未给独立全面功能验收；增加runtime收益不能只归因模型参数。',
'表与所有脚注已读。SWE58.4、NL2Repo42.7、Terminus63.5/ClaudeCode69.0不同harness不能混；AIME/HMMT等并非5.1每项超过5。',
'HLE163840output/textsubset对星号fullset，tools202752；SWE/NL200K/32768。Terminus3h16CPU32GB/8192output对ClaudeCode2.1.69移除时限128Koutput5runs；CyberGym1507task250min1run及不同CLI/拒答因素。',
'MCP500/10min；tau3模拟器额外prompt和4trial；限时4月定价为历史不作当前建议。完整可见正文已读，动态图所有帧/视频/下游库均未自动计读。']}
p.write_bytes((json.dumps(j,ensure_ascii=False,indent=2)+'\n').encode())
print('recorded Bebop 30 pages, 26 viewed pages; GLM-5.1 visible body 283 lines')
