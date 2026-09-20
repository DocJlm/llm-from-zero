# Task arithmetic 官方源码阅读记录

固定仓库 `mlfoundations/task_vectors`，HEAD `826a64c67082fab0f40628233287948f0f8d7fa3`。以下范围均实际全文读取，不是AST索引替代阅读；AST行号索引只方便回查。每个文件SHA与定义起止行见 `research/manifests/task-arithmetic-primary-code.json`。

第一次尝试GitHub REST commits/main遇HTTP403速率限制，没有取得文件。随后一次 `git clone --depth 1` 成功并固定HEAD；未使用凭据绕过，未下载权重/数据，没有运行仓库训练或安装旧环境。获取脚本保留失败路径说明；实际成功的Git命令在manifest中。源仓库一直未改。

| 文件 | 实际行范围 | 阅读所得 |
|---|---|---|
|README.md|1—136|确认论文归属与8个视觉任务；λ .5/.8为演示；第65行C+B-A需调用类未实现的减法；权重外链只看入口未下载。|
|environment.yml|1—108|Python3.10.4、Torch1.12.1/CUDA11.6、OpenCLIP2.0.2旧环境；没有安装，当前tiny tensor检查单独记录Torch版本。|
|src/task_vectors.py|1—62|构造取模型对象state_dict差，跳int64/uint8；加/负/apply实现，缺key打印warning，strict=False回写。无common-base身份、exact-shape检查或__sub__。|
|src/finetune.py|1—149|冻结CLIP文本分类头，仅图像模型训练；DataParallel、AdamW、cosine、clip1；按epoch表与论文2000步不完全同一预算。保存的是encoder对象，跳过训练所查checkpoint命名与实际保存名并非同一套；未执行此入口。|
|src/eval.py|1—80|eval_single_dataset按选择的dataset对象test_loader算top1；该字段可能是从训练中留出的validation。无论文全套λ选择循环。|
|src/modeling.py|1—142|OpenCLIP构造/默认openai预训练；可删语言transformer，归一化线性头、冻结head、multi-head选择；若干旧load接口变量/签名不完整，未尝试其加载路径，也没有权重运行主张。|
|src/heads.py|1—66|每类多模板text embedding各归一化、平均、归一化、乘exp(logit_scale)成为固定分类头；按dataset名缓存，非训练新head后一起求和。|
|src/args.py|1—106|batch128、wd.1、warmup500；lr默认.001在finetune main覆盖1e-5；仅凭默认args不能声称重现论文200warmup。|
|src/utils.py|1—91|warmup(step+1)/warmup与cosine；LabelSmoothing；torch_save会把对象移到CPU，torch_load对象接口不在本次执行范围。|
|src/datasets/registry.py|1—100|seed0从训练集划validation，10%/最多5000；MNIST首索引断言；EuroSATVal走显式类；输出test_loader不等于最终盲测。|
|src/datasets/common.py|1—139|统一dict batch；ImageFolder返回image/label/path；feature缓存和DataParallel路径；特征缓存key不足以当通用模型身份合同，未启用。|
|src/datasets/cars.py|1—155|Stanford Cars .mat标签从1转0，原train/test载入，汽车类别名取注释；自动下载路径未运行。|
|src/datasets/dtd.py|1—34|原train及val目录；通用DTDVal再从train留出，不要因字段名混淆最终split。|
|src/datasets/eurosat.py|1—75|显式EuroSAT_splits/train、val、test；类别名转换为自然文本以配CLIP head。|
|src/datasets/gtsrb.py|1—205|训练目录排序映射、test CSV ClassId、43条交通标志自然文本；下载逻辑只读未调用。|
|src/datasets/mnist.py|1—41|MNIST官方train/test对象，数字0—9文本类名；上层Val再划训练子集。|
|src/datasets/resisc45.py|1—304|45类别、遥感split文件及md5入口；预存文件名集合过滤；包装类用train/test，上层Val分割不是直接用该loader的val文件。未下载外部split内容。|
|src/datasets/sun397.py|1—32|train/val文件夹、类别字符串去前两字符再换下划线；目录准备按README，未实际载入数据。|
|src/datasets/svhn.py|1—45|原train/test、数字类名；只读没有触发下载。|
|src/datasets/imagenet.py|1—253|1000类名列表完整读取、ImageFolder train和val_in_folder/val路径；控制集与类别次序绑定，ImageNetK是每类抽样接口。|
|src/datasets/templates.py|1—225|完整读各类多模板列表及映射，含ImageNet80模板；Val名映射回基本任务模板。没有把CIFAR/STL模板读到算作其数据loader已读。|

共21文件2548行。首个较大工具输出曾被截断，GTSRB等受影响文件随后较小批次完整显示读取。未读：`src/datasets/cifar10.py`、`cifar100.py`、`stl10.py`（主8任务不需要）；`.gitignore`仅获取身份；`img/task_vectors.png`未另查看（论文图1已看，但不把它等同该PNG已看）。这5项已记录SHA但不计入阅读。

实际执行仅 `src/task_vectors.py` 的 `vector=` 原创微小tensor路径：加、取负、sum、减法不存在、缺key跳过和形状广播；没有调用torch.load/apply_to、CLIP构造、数据载入或训练。另有标准库小公式/表值重算。22项检查逐项保存在 `task-arithmetic-primary-arithmetic.json`，不属于模型质量验收。
