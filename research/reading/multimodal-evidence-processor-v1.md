# 1607：真实processor、输出边界、资源协议及完整候选

2026-10-16，承接cf10a1a0ea6203f6b33344236c5b99eb61fafb45。上一轮已实质完成69合同检查、90请求传输和评分CLI、候选1—7；本轮不重跑这些实验，不改变冻结原件。

## 环境和来源范围

c00b7a实际观察Python3.13.7、Torch2.9.1+cpu/Torchvision0.24.1+cpu、Transformers4.57.3、tokenizers0.22.1、NumPy2.3.5、Pillow12.3.0、Jinja2 3.1.6。47442a确认.venv-resolution实际从.venv-dense载包；未安装或升级依赖。初次rg用Windows路径通配及假定.venv-resolution内有包目录失败，随后按find_spec的实际路径读取，没有把失败定位当成缺依赖或重建环境。

530056完整复读本项目Lab101 upstream.py；固定SHA c4d5738e32652e9c861567124345b9c936791aafa12a377605cc23074f4cc900。仅with_internvl=False使用其Qwen Backend，不执行InternVL分支。3f96df复读实际slow smart_resize54—80；b986c2复读processing_qwen2_vl.py133—195与modeling_qwen2_vl.py977—1088的实际输入展开/位置函数。Lab102输入与生成代码及协议只按本次需要复读相关范围，不把一次截断的长协议显示记为全文复读。原上游来源与11小文件由既有manifest绑定，实际加载核7份安装源码hash；没有新的论文/整仓/Datawhale通读声明。

## 事前规格与一次运行

先写processor-spec-v1.json，f72e97核5453B/SHAf6393de8abfb969593372182b56e371561043f13a8661945f8185091b87492c4；随后写processor_inputs.py与verify_processor.py。手算三档168×252/364×504/476×644，grid[1,12,18]/[1,26,36]/[1,34,46]、patch216/936/1564、视觉token54/234/391；M-RoPE每图delta分别-45/-216/-368。输出11反例和输入12检查在实现前声明。

486644两AST通过；4e92d5启动session33901。导入阶段先无输出目录，8dc234/d48527仍确认运行；f87a55/d673af核对应python活进程，没有因短暂无输出而重启。最终5e761e同句柄终态exit0，23/23，report60375B/SHA2822bb0972e138567dd98693f28fe28dd860d98f8056432361fa600a402af0cd。此会话现已结束，不再轮询或重跑。

90默认solo含18无图，实际token92—232。6额外solo只取S01/S04/S05各一道原图题的medium/high，不冒充完整高预算模型比较。四行混合左pad长度93/163/223/223、统一223，五次图片出现1080patch；去pad IDs/三轴位置/逐出现pixels/grid与solo逐值一致。位置参考用独立文字计数及行列坐标循环，不再次调用被测get_rope_index当参考。

S01 base/bytes全部数组相同；S06交换同尺寸图后IDs相同、两个不同像素块反序；重复A保留两块432patch；视觉调用后无图与原无图数组相同，实际processor原字段无pixels/grid，生成投影只IDs/mask。14条答案变化边实际视觉数组均不同。I09只将S01一个像素红通道200→201，RGB身份改变而默认processor全部数组相同；这是数值微扰观察，不是语义真值改变或模型忽图证据。数组改一个image_pad位置被拒绝，文本含控制token拒绝，边界prompt+64接受/少1拒绝。

11组截取是作者答案经真实tokenizer拼接的完整sequence：D01 yes，D02四行unknown/yes/12/12均从223截取；D03恰64个X无EOS记length；改前缀/EOS后非pad/正文控制/提前无EOS/词表外ID/空后缀/行数不等/超限均拒绝。没有model.generate、随机模型、权重、forward、API或加速器。

aa9970读完23项摘要和全部后端身份。219个产物加report共220文件，2,117,707B，最大66,991B；包含90×2默认、6×2额外、batch/微扰各2、11×2截取、generation-config和report。没有裸上游源码或预训练权重副本。

## 截取到评分的连接

939cde先保存processor-bridge-case-v1.json，SHA34aa2b63e021902864bc4d1cbda0e8f4860b2cf7a70a62eed6bd9d1ffc2ca15e。f56d14不重跑processor，读取D02保存的四条作者decode，按原batch_ids及request hash逐项映射，经过原严格评分器。实际4/90、86missing、0/18组、1/72边，与事前手算一致；仅S06-Q1 base/repeat成对。report5581B/SHAbaf96a5d5bb1691a36288b605ef5a8082c3b3cf817a17748c433dc7554a88dce。

## 文稿与执行设计

新增REAL_MODEL_PROTOCOL.md13483B/SHA4540a517193fe9dc10730dc90f45a34b68bab06a1db792b37d1641f2575325ed（后续若文字修订，以本批acceptance最终身份为准）：固定检查点与11小文件、两LFS分片hash/字节、离线权重加载与生成连接、保存原始序列、重试/分片终态、CPU/单卡/多卡、模型切分边界、资源下界与测量条件。1fd057仅复核既有LFS metadata，未下载/读张量。预训练连接代码仅静态检查，不当运行结果。新processor的严格CPU包约束不谎称直接兼容CUDA；GPU路线使用已核CPU数组并独立记录运行环境。

候选已补第8—9节与六份完整解答，状态complete_candidate_unintegrated。采用行/组/边/分类覆盖分母、来源族权重、相关样本与区间边界、真实处理器结果、batch截取和资源算术；补固定模型/源码一手引用。4e6119以Fraction核实际混合例来源族均值1019/1080，核KV28672×296及参数存储算术。候选最终身份由acceptance绑定；首次64436B/6ac2d745为增加两条来源前版本，不作当前身份。

下一步对完整候选做作者审校、从已保存产物制作交互与静态资料、正式1607接入和浏览器验收。全书17方向、家族、原文、实验与阅读范围未缩减；默认只要求完整实验设计，不将未执行预训练/云GPU作为人为阻塞。旧Lab102/CHAIR/POPE/HallusionBench/69评分均不重跑，新唯一Datawhale全文0。15编独立审阅已完成，16编无新代理授权。网站仍231+7，无构建或浏览器，Goal active未complete，持续私有同步。
