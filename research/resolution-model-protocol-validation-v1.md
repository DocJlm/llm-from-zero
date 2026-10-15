# Lab101模型输入、监督与资源协议检查

2026-10-15。基线0cb69a7cd721c315fd7bc50933851a6ff4ce153c已私有push，85685b核干净。上一批正式CPU实验为progress；本批继续原设计中的监督标签、历史多图回放、不可回答样本与CPU→多GPU完整实验设计，没有将预训练或通信结果编入CPU报告。

## 新输入先冻结

发现原始卡A的VALUE与DETAIL同为18，只裁DETAIL无法排除利用大字猜测。因此本批按原绘图参数重建两张仅DETAIL为43/81的卡，左半裁剪像素相同且VALUE仍18。5d56d9在model_io.py和score_predictions.py尚不存在时生成新model-inputs-v1：3新图/5可引用资产、16请求与独立targets、9拒绝输入、13评分例，10文件freeze2192B/SHA1aa2bb3e115a9170642e4e839b270760fd6428695f5805e60d030ffd46731b42。原始15份CPU冻结文件不变。

9928f4实际核9项参考：两个原图只在数字框内不同、左裁剪逐像素相同、请求与答案分离、完整历史图序/重复occurrence、训练A族与验证B族分离、差值43−18=25、配置参数/存储算术与index元数据一致。报告2394B/SHA3fed131977145a794945bc8875e9f02a299ca0f85e6de133c7cd0522f8df1476；同次functions.exec实际看三张原生新图，确认大字18保留、两张DETAIL各自43/81、裁剪没有DETAIL。不是仅凭hash判图可读。

参数推导文字1,543,714,304、视觉不含merger631,183,360、merger34,087,936，合计2,208,985,600；两字节4,417,971,200等于index tensor payload。只读/机器解析index元数据，不读权重张量。KV每token batch1两字节为28,672，2048位置56MiB；资源报告1518B/SHA2aac5e02c61b540699914fc9b504872083349a810aec9c643af3fe9b4b15d758是算术，不是显存/速度测量。

## 模型输入与标签实际准备

新增model_io.py、score_predictions.py、prepare_model_inputs.py，沿用冻结的旧pipeline.py/upstream.py。prompt函数只接收requests、资产和预算，不接最终target；图片项渲染去掉asset ID/路径/分组，避免文件名43/81泄露答案。完整对话展开所有图片，H03最后一轮无图仍回放A，H04同图两次保留两个occurrence。

训练使用完整真实处理器编码；逐assistant轮次的模板/扩展token前缀必须与全序列逐项相同，再标记正文和im_end。assistant header、用户/系统文字、图像位与边界、尾部换行、padding全部−100。默认last_assistant与all_assistants并存，图像tensor在prompt/训练版之间逐值相同。没有用字符长度猜分词边界，也没有依据无generation块而虚构自动assistant-mask API执行结果。

57890e启动session77254，95a594退出0，48记录/24batch/173检查首次全部通过。报告104424B/SHA3305c55c278df5baeba7d3701a6085b8f38fd796ec7aeaad150b9cfe0e8773c1。输出目录含260文件7764728B（含manifest）：保留源副本、新输入副本、每请求三个预算的prompt/training JSON与NPZ、左右填充batch及实际3轴位置/rope_deltas、异常例与评分fixture。没有预训练权重、生成或GPU。

7fe9c0读低预算16例长度/监督计数，069003定向核T01/U01/H01/H03的200704预算完整监督span与图序。低/中/高预算prompt长度87–182、274–556、292–1096，最长训练186/560/1100。H01最后4个监督目标、全部助手10个；H03最后3/全部9。24batch包含生成左padding、训练last/all右padding和训练last左padding，实际分母均按labels[:,1:]计数，不按非padding输入数。

13条评分例是作者给定字符串，不是模型回答。NFKC/空白折叠、大小写/单位保留、数值与ID归属分别核；018 ML数值对但字符串不同，A1:43数值对而ID错，length残片和runtime_error不进入正常完成评分。9种拒绝覆盖漏历史图、反序、assistant带图/保留标记、未知资产、错误角色/结束轮次和非法target。

## 真正的小型模型前向/反向

668ed3启动session37012，ff6e0b退出0，10项首次通过。check_tiny_model.py从已准备的T01/H01 batch取真实结构，把出现的ID一一映射进256词表；实例化18,088参数随机Qwen2-VL，seed20261015、FP32/eager/CPU。没有借“tiny”名义加载2B，也没有把随机logits称为语义结果。

只有merger6个参数张量共1600元素可训，embedding/head共享。实际model loss5.519893169403076与手工shifted CE和71.75862121582031除13一致。左右padding有效logit最大差7.450580596923828e−8；merger完整梯度范数0.6072795391082764，27个冻结参数张量无grad且更新后字节相同。一次SGD0.01最大变化0.002928702160716057符合显式更新式。

两个顺序CPU模型副本分别3/10个目标，用2*N_local/N_total缩放后取梯度平均，与同batch全局目标梯度最大差2.9802322387695312e−8。它验证数学加权和实际梯度，不含进程组/all-reduce或DDP通信。tiny报告4636B/SHA53096954c57878f5758de3ce637240e37dbd6990c9139f4ae3d66596ae6749b1；保存配置、映射、原始logits、完整merger梯度与更新前后数组。0e6fe3实际读全部10项结果及资源/分片元数据。

## 来源与协议边界

ac2de2读固定模型1244–1287/1350–1390和已安装loss_utils28–67，确认模块位置、共享head、kwargs损失与内部shift；eb76e4读配置构造184–253、模型777–831的3轴/4轴位置与mask路径。模型LICENSE202行本次补全：eb76e4合并输出截断中段后492e24补145–180，不能将首次截断算作全读。旧阅读台账保持历史，不改早期未读状态。

9819cc从同一Transformers commit获取loss_utils.py，7046B/SHAfa65f18b3167f45989d7a8ba86432a41d322338f9789cc89b08d5d7f20f110b7，与已安装字节同；只采用28–67，其他任务loss未读。helper manifest4596B/SHA7486911f96642f165ae5fe0d865ee04e59d0dd2a5a5b5ea8467bb7b891027ba2保存来源、LICENSE范围、机器选出的两个权重分片LFS hash/尺寸、旧分布式文档身份。未下载分片payload。

Context7查固定v4.57.3，仅采用通用多模态模板/左padding片段；返回的Idefics2监督提示不当作Qwen实现证据。官方DDP/FSDP2.9网页本次仅刷新输入分配/梯度平均/no_sync、冻结/共享权重/子模块限制，范围见turn691view0/turn692view0/turn692view1，不称全页或新Datawhale通读。

REAL_MODEL_PROTOCOL.md给出固定模型/3预算/48格、显式下载及分片SHA、teacher forcing和生成/评分、20步merger-only训练、全局目标分母、恢复、CPU/单GPU状态算术、样本分发与模型切分推理、DDP和FSDP1包装设计、测时/峰值/错误状态及层级验收。FSDP共享embedding/head留同根管理、冻结/可训分组明确，但实际共享/通信路径仍须tiny两rank验证，不宣称方案已经跑通。预训练质量、20步适配和GPU/真实多卡均明确为协议完成、未运行。

README/CONTRACT/SOURCES更新到新阶段；旧CPU接收中这些说明文件的hash是当时版本，新接收记录当前身份，旧15输入和已跑源码/结果不改。全书1605正文/练习/交互仍未创建，下一步进入正式章写作与网站整合；全17方向/家族/带读/相关Datawhale真实逐篇阅读及完整首版后公开Goal保持active。网站229+7未变，无构建浏览器；新增Datawhale唯一全文0，无默认GPU/API费用。15编独立审阅已完，16编没有新范围授权，本批仍是作者检查。
