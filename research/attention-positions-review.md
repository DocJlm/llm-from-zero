# KV共享与旋转位置：root集成审校

2026-09-20。903/904、12道完整解答及Lab43已完成本组审校，整书未完成、未公开。

root完整读两稿、12答案、主程序/checks/scalar_oracle/verify_saved/config/README、作者审校/交接及四份primary笔记。26作者冻结成果与四PDF核SHA；四篇48页通读由协作者完成，本轮root未冒记独立重读全部原文。root另实际查看PI v2第15页证明原图，确认凸性不等式方向及有限几何和问题，并独立计算d2反例0.1224174大于印刷界0.00678585、小于正确二阶导界0.125。未由此否定论文报告的任务结果，正文采用方法与具体训练/评测条件。

31行为检查、6独立正文Python块和标准库完整前向/概率/预算/两个标量导数复算实际通过，保存在attention-positions-root-validation.json。root另实现复数RoPE及逐头独立投影接PyTorch SDPA，在KV头1/2/4、位置比例1/2的六种条件比较输出、输入与全部Q/K/V/O梯度，也比较分块全参数梯度；均在容差内。异cwd真实CLI输出完整JSON与正式报告相同，已有目录拒覆盖并保持字节不变。结果在attention-positions-root-independent.json，未训练模型或测GPU。

主程序SHA 12ef5011fc4458586eac2ea9d3b17b90301fc37738f91691f8b5ffe42f17f831，正式report SHA e8cf715818667cddbd515856b7d3fb1793a147faddb0ce7c2228d7bb69f7dc65，未修改。共享参数252/平均反例/缓存1568实际float64字节与392 BF16条件预算逐项核对。均匀分组Hq%Hkv与模型投影/输出通道一致；改变位置设置应重建历史，不暗示配置检查已管理权重版本。

root修正一处README的整除方向措辞，改成明确`Hq % Hkv != 0`及“查询头数不能被键值头数整除”。原README逐字节存reading/attention-positions-readme-author.md；旧SHA6f4f9a8cb4e2ef2c0c67427a58df1469bfeab3444a1d57f870758bc4c4b6d86c、新SHA5cb08a6baf69e6c798a8b7ae03d150a3ef758bf98fb48592292196214b60d1e6。此后原冻结清单仅此路径与作者交接时不同，见attention-positions-integration.json；不能再声称旧清单所有现文件未经修改。独立检查程序记录的是修订前核验时点，不需为文字修改重跑数值测试。

正式903的低资源提示明确优先batch2→1；长度变化还须修改固定梯度索引与标签/chunks，避免照短句修改长度后误以为任意短序列都满足实验探针。两作者草稿不变。

首轮四条超宽手机公式拆行，第二轮剩一条352px旋转范数式进一步分行。最终129篇+7导航build25.92秒，既有chunk提示仍在；无JS/Vue改动。两页152渲染数学、12个summary真实DOM点击展开，无错误/超宽/未解析美元符号/坏图，页面390px。401/501px内容表在342px滚动区。pass1/pass2失败报告与最终attention-positions-browser-final.json均保留。

实际点击904上一节回903；搜索“旋转位置”并点击“分别转动Q和K”结果到904正确锚点，搜索层关闭。桌面1440×1000点击深色开关，公式/侧栏/目录无溢出；两张final-mobile及desktop-dark截图实际查看，桌面DOM记录attention-positions-browser-desktop.json。此批无新增图片，不重测旧图像查看器。4212/4213/4214预览及浏览器均关闭。

905/906+Lab44继续制作；Datawhale205批交接root已读，仍2276媒体缺逐项记录。OLMo1 v4的21页及全部图表已root完整读，单独台账记录；OLMo2/3仅获取。未创建公开仓库/网站，goal保持active。
