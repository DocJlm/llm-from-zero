# 固定仓库采用记录

三个GitHub仓库ID不同，不按名字大小写猜成同仓库。固定commit与每文件blob/SHA见acquisition.json。

- Hunyuan-MT@23380076：README.md实际读1–105行，介绍7B翻译与Chimera融合、2025-09-01发布、2025-12-30转入HY-MT，中文/其他语言/融合模板（六候选）；30/31营销表述必须加AutoRank范围。余文和内嵌图片未另读。License.txt只读1–30行，识别2025社区许可，不计全文；不把Hy-MT2的Apache许可追溯覆盖旧版本。
- Hy-MT@13c207d7：README.md实际读1–105行，1.5大小模型、2025-12-30发布、术语/背景/格式能力、转入2的公告；当前主页包含WMT26活动不属于书的课程内容。License.txt只读1–30行，识别独立HY社区许可；不提供法律结论或复用上游代码。余文/图片未读。
- Hy-MT2@ff1903ec：README.md全文文字已读，内嵌main_result图片未独立获取（主报告图1已看，不因此称图片字节相同）；含1.8/7/30B-A3B、2026-05-21发布、10个权重入口、7类模板、8192上下文、稠密与MoE不同采样参数、Transformers>=5.6、vLLM/SGLang/llama.cpp指针。其STQ内核链接只是依赖指针，PR状态/真实运行未核。训练目录支持SFT/LoRA/ZeRO的宣称不等于论文FCPT全配方开源。末38行语言表与33主语言说明分开。联系信息未使用。
- Hy-MT2 LICENSE.txt全文实际阅读，文件明确Apache2.0并有Tencent2026声明。缓存不提交；当前仅原创讲解，不拷贝上游实现；未来若采用源码，保留许可/NOTICE/修改说明并核具体文件适用范围，数据/独立HF权重另按其声明确认。
- IFMTBench/README.md全文实际阅读：六约束，术语规则+LLM回退，风格/背景0–5→0–1连续，布局/结构/代码门0/1；多约束写gate×连续均分。md5匹配原始response，single4506、multi2838。--skip-llm标为debug模式，不能视为真实完整分数。run_eval/scoring/validators/judge/prepare_data本批尚未取得/阅读/运行，不能据README确定缺失/重复响应、裁判失败、无连续项默认值行为。原始数据也尚未核；这里只核文档声明。
- 三README_CN.md缓存未读，保留为中英对应入口，不虚记去重阅读；两旧README/许可证部分状态不补齐为全文。arXiv摘要HTML仅身份/版本范围，ACL HTML用于身份，全文信用只给实际读的PDF。

后续直接核实际采用的评测入口与训练入口、HF结构配置，优先回答分母/错误/数据泄漏和损失掩码；不安装依赖、不执行上游安装指令或API裁判。
