# Lab108 C：固定开放库的有限接口检查

2026-10-17。此合同先于首次执行冻结；检查Diffusers0.35.2/b71269675ec1b85193107a691dd35c308e46f0a5采用路径的行为，不下载模型权重或CIFAR图集，不训练，不生成质量样张。上游轮子只在忽略的.references内解压并临时加入当前Python进程路径，不安装/覆盖全局环境。

使用PyPI wheel SHA256 d50d5e74fdd6dcf55e5c1d304bc52cc7c2659abd1752740d736d7b54078b4db5。模型配置来自google/ddpm-cifar10-32固定267b167dc01f0e4e61923ea244e8b988f84deb80；manifest保存小文件身份。只加载JSON配置并随机初始化CPU float32网络，手动种子10835、单线程、eval、inference_mode。HF离线/禁遥测，同时阻断该子进程socket连接；CUDA不初始化。

预期与检查分开：

1. 配置中的固定大方差、线性1000步、epsilon预测和clip保持；模型参数应35,746,307、328个参数张量，六处单头自注意力，输出1×3×32×32。
2. 真实前向用给定线性斜坡输入`linspace(-1,1,3072).reshape(1,3,32,32)`、代码时间500。保存原始输出.npy与逐模块形状；它是随机初始化网络的输出，不能称预训练去噪结果。四下采样块末尾形状依次128×16²、256×8²、256×4²、256×4²；中间256×4²；四上采样末尾256×8²、256×16²、256×32²、128×32²。
3. 读取实际时间表。DDPM1000从999到0；DDIM50 leading从980到0，trailing从999到19；DDIM100 trailing从999到9。上述DDIM列表内相邻目标须与step里的整数步长一致。反例DDIM50 linspace存在19处不一致、DDIM333 trailing存在1处；这是该版本列表/更新目标不匹配的诊断，不把反例作为采用路线。
4. 指定标量x=.3、预测ε=.2，选linspace第一个目标不一致的位置。实际step与它代码采用的`t−1000//50`公式比较，再展示与列表下一时刻公式的差别。比较容差abs2e−6、rel2e−6，要求两个目标的输出存在可检测差别。
5. 指定DDPM50 trailing最后时间19，fixed_large实际仍因`t>0`加噪声。x=.5、预测ε=0、CPU种子123，比较完整均值+方差公式并保存结果。该现象只支持拒绝这个未采用组合；完整DDPM1000在代码时间0应不抽噪声，输出等于预测x0。
6. DDIM50 trailing在代码时间499，x=1、预测ε=−1。分别保留原ε、裁剪x0后重推ε；两条实际step均与各自公式核对并应不同。B自己的裁剪约定不能代替库默认值。
7. 使用真实EMAModel但只管理一个标量参数；初始0、两次更新权重2再0，use_ema_warmup=True、power=.75、inv_gamma1、decay上限.9999。第一次decay0并复制2，第二次decay=1−2^(−.75)，shadow应2*decay。这不是B的固定.999 EMA，也不是模型训练。

各项失败保留报告/堆栈和已写文件，输出目录必须不存在。原输入actual_results=null，不填入测得结果。结果只证明这份库/配置/环境的有限路径；预训练safetensors加载、CIFAR处理、完整模型采样、训练恢复、GPU/分布式与质量评价都未执行。

```powershell
python -X utf8 labs/108-image-diffusion/c_library_probe.py --out labs/108-image-diffusion/results/my-c-library
```

默认需要research/acquire-image-diffusion-c-v1.py已取得的忽略缓存；完整身份见research/manifests/multimodal-image-diffusion-c-open-v1.json。已保存的首轮不为续作重跑。脚本是作者编写的API调用与独立公式检查，没有将上游源码提交进本书。
