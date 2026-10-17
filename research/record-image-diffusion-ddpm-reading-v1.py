"""Record the actual page/file reads completed in this turn, without executing sources."""
from pathlib import Path
import hashlib,json

ROOT=Path(__file__).resolve().parents[1]
base='.references/multimodal-image-diffusion/ddpm-v1/'
def ident(path):
 b=(ROOT/path).read_bytes();return {'path':path,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
paper=[
 '摘要/引言及图1：无条件图像生成与其他生成模型对照，报告成绩属于2020作者实验，不是本书实测。',
 '图2及式1—4：模型反向链与固定前向链分开；任意t边缘的噪声乘子是方差平方根。',
 '式5—10：给定x0的后验可解，固定方差KL化为均值误差；固定beta时先验项不参与参数梯度。',
 '算法1/2、式11—13：均值噪声参数化、逐步随机采样、最后无噪声展示与离散bin概率分开。',
 '式14与表1/2：简化MSE删时间权重并近似首步；FID训练集3.17/测试集5.24，不能忽略参照集。',
 '图3/4、算法3/4与§4.2/4.3：损失目标与样本质量/码长取舍；压缩需特殊通信原语。',
 '图5—7及式15/16：中间xhat0不是xt，分叉后续噪声产生多样图；边缘反向条件不同于给定x0后验。',
 '图8、§4.4/5：在加噪空间插值；印出x0混合式与xt前后文不一致，教材须明确自己的混合对象。',
 '结论/影响/致谢及参考1—7：原作者提出后续模态方向，不把建议当已实现能力。',
 '参考8—28：涉及score/energy/flow/VAE与压缩等路线，列表阅读不等这些论文全文阅读。',
 '参考28续—50：U-Net/WideResNet等结构来源需与本次采用实现区分。',
 '参考51—72：包含2015扩散、2019score、Vincent2011连接等历史原始入口，只作后续队列。']
supp=[
 '表3/4及附录A式17—21：LSUN大小模型分开；渐进压缩明示只是概念证明；贝叶斯比值连乘消去。',
 '式22—26/附录B：边缘反向KL另式不可直接估计；CIFAR1000步/800k训练及原硬件时间是作者条件。',
 '附录B/C/D：一次最终训练、最低FID选点、50000样本；EMA/dropout/条件方式及共享中途latent的随机分叉。',
 '图9/10与续文：逐步损坏后插值，从像素混合到几乎丢失来源结构；质量随生成进程的图不是步数加速消融。',
 '图11：CelebA-HQ整页生成样例，图像外观不能替代完整分母与测量协议。',
 '图12：像素与Inception近邻并列，比较用100×100脸部裁剪；左列生成，右列训练近邻。',
 '图13：无条件CIFAR10样本网格；不依网格反推逐类成功率或无记忆保证。',
 '图14：CIFAR10中途预测干净图的由粗到细序列，不能当连续保存的xt噪声帧。',
 '图15：CIFAR10两种空间近邻匹配可能不同；不是对全部训练样本无泄漏的证明。',
 '图16：LSUN Church样例及作者FID7.89，细节和水印可能进入生成分布。',
 '图17：LSUN Bedroom大模型样例，FID4.90对应大模型。',
 '图18：Bedroom小模型样例，FID6.36，不能拿同一数据名掩盖规模差异。',
 '图19：LSUN Cat样例，FID19.75，图中复杂背景/文字碎片不能解释为本项目实测。']
entries=[]
for stem,observations in [('paper',paper),('supplement',supp)]:
 for i,observation in enumerate(observations,1):
  if stem=='paper': evidence= 'b501c9+33a060' if i<=3 else '33a060' if i<=5 else '876bba' if i<=8 else '512a86'
  else:evidence='b644da' if i<=3 else 'fb388f' if i<=8 else 'fb388f text + image batch ending156ce1'
  entries.append({'source':ident(base+stem+'.pdf'),'pdf_page':i,'printed_page':i if stem=='paper' else i+12,
   'status':'full_page_text_and_original_page_image_read','text':ident(base+stem+f'/page-{i:02}-readable.txt'),
   'page_image':ident(base+stem+f'/page-{i:02}.png'),'evidence':evidence,'observation':observation,'execution':False})
code=[
 ('README.md',[(1,38)],'487615','TF1.15/Python3.5/TPUv3-8与GCS入口；README不是训练已复现证据。'),
 ('requirements.txt',[(1,115)],'487615','旧环境锁定含TF概率/数据/评测包；只阅读未安装，不顺便升级源码。'),
 ('diffusion_tf/diffusion_utils_2.py',[(1,347)],'156ce1+afa532','t=0对应论文1；后验log首项替换、clip分支、KL/decoder和meanflat分母须分别记录；T=1/beta=1仅静态边界疑点。'),
 ('scripts/run_cifar.py',[(1,168)],'afa532','无条件y=None；eps/fixedlarge/mse默认；dummy_noise只传shape，实际随机初始值另取。'),
 ('diffusion_tf/models/unet.py',[(1,145)],'afa532','下2上3残差块与skip；16分辨率attention之外中间层亦有attention；非文本条件。'),
 ('diffusion_tf/nn.py',[(1,109)],'d01f24','meanflat平均非batch轴；init_scale0实际1e-10，sin/cos分母half_dim-1。'),
 ('diffusion_tf/utils.py',[(1,203)],'d01f24','离散Gaussian似然用tanh CDF与1e-12下限；warmup/裁剪/EMA工具，无实际执行。'),
 ('diffusion_tf/tpu_utils/datasets.py',[(1,154)],'d01f24','整数0—255载入，标签0无条件，repeat/shuffle/drop_remainder；seed形参对三默认路径未使用。'),
 ('diffusion_tf/tpu_utils/tpu_utils.py',[(1,235),(390,515)],'5be32b+2cdbba','模型入口归一化；顶层可下载Inception图；TPU训练max_steps1e10默认，梯度clip/R；dump样本ceil批次未按N截断，求值seed效果未验证。')]
for name,ranges,evidence,observation in code:
 p=base+'code/'+name;total=len((ROOT/p).read_text(encoding='utf-8').splitlines())
 count=sum(b-a+1 for a,b in ranges)
 entries.append({'source':ident(p),'commit':'1e0dceb3b3495bbe19116a5e1b3596cd0706c543',
  'status':'full_file_static_read' if count==total else 'partial_file_static_read','line_ranges':ranges,'total_lines':total,'read_lines':count,
  'evidence':evidence,'observation':observation,'execution':False})
record={'date':'2026-10-17','reader':'root','paper_pages_read':12,'supplement_pages_read':13,
 'full_code_or_support_files':8,'partial_code_files':1,'code_or_support_lines_read':1640,
 'not_read_cached_code':[base+'code/diffusion_tf/diffusion_utils.py'],
 'acquisition_manifest':ident('research/manifests/multimodal-image-diffusion-ddpm-v1.json'),
 'prior_partial_formula_check':ident('research/reading/systems-diffusion-primary-crosscheck.md'),
 'Datawhale_prior_ledgers_consulted_not_new_full_reads':[ident('research/reading/systems-batch15-cookbook08.jsonl'),ident('research/reading/systems-batch15-cookbook10.jsonl')],
 'entries':entries}
assert sum(x['read_lines'] for x in entries if 'read_lines' in x)==1640
out=ROOT/'research/reading/multimodal-image-diffusion-ddpm-v1-ledger.json'
with out.open('x',encoding='utf-8') as f:json.dump(record,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'entries':len(entries),'paper_pages':12,'supplement_pages':13,'full_files':8,'partial_files':1,'lines':1640}))
