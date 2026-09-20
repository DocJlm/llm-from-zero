# Systems reading checkpoint 46

新增22条：Qwen2-VL六篇正文、15cell Notebook，全部14份配套源码/依赖和1个空包文件。累计1313记录/495独立全文，2818下载SHA通过；剩1757（P1=120/P2=1134/P3=503）。记录systems-batch46-self01..02.jsonl。原图/视频尚未全阅，Notebook所有code outputs为空，不能说训练已执行。

对本书多模态/训练章节的具体价值：
- 模板标记不等图像输入：vLLM离线篇仅模板字符串进入llm.generate，无multi_modal_data或图像处理，作者输出.YEAR等；HTTP示例则image_url经服务处理回答TONGYI Qwen。两者不能作模型OCR能力对照，更不能把未送图的失败归模型小。
- 已读本地vision_process.py完整：28倍数尺寸，视频默认2fps与偶数帧4–768；torchvision先解码全部视频再抽样，decord按索引读且不支持起止时间。最终token预算不等解码峰值内存。该本地helper原始commit没有注明，不把它自动当pip0.0.8全文。
- 原始像素路径→processor→pixel_values/grid→模型的两路输入可明确解释；image_grid_thw(1,3) squeeze到(3,)不是“(1,h,w)到(h,w)”。通用DataCollatorForSeq2Seq的像素堆叠需核模型期望，不能外推变分辨率/多图。
- COCO前500行与独立500图未核；一图多caption有按行切分泄漏风险，应按image_id划分。固定280方图训练与原比例测试不同；风格更短不等识别准确率更高。r64alpha16缩放.25，不是增加模型全部参数。
- OCR训练高500宽100、验证高100宽500互换；实际2B权重但追踪名/链接7B；dropout实参.05记录.1。4条验证及图像渲染不支持完美泛化。20GB和4A1008分51秒都是作者条件不完整的报告，非实测。
- Web配套代码图后问题被text=it写成文件路径而非q；这是影响模型输入的静态问题，未做UI审计/复现。cal_model_size把全BF16字节等比缩成int4/int8，忽略非量化层、metadata和KV，不能作实际量化显存。
- 依赖正文/requirements有差异；image API requirements文本实际是pip install命令且缺TF，OCR ModelScope1.15vs正文1.18。FlashAttn轮子cp312与声明Python3.10不一致等记为版本疑点。

没有运行上游、模型/服务或安装；不修改课程/网站。后续补几张与OCR/训练结论直接相关图，再继续Coder等剩余正文；不扩展外部产品核查。
