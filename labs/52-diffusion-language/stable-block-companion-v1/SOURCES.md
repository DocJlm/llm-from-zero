# 来源与原创范围

- Stable-DiffCoder，[报告v2](https://arxiv.org/abs/2601.15892v2)，第3节课程、warmup与clip/fallback，第4节实验和设置。本包只借用需要解释的问题和公开机制，全部输入/有限分布程序/调度示例为本书原创。
- [官方仓库固定提交](https://github.com/ByteDance-Seed/Stable-DiffCoder/tree/ece1ffb526ee44fb6c9f212a8ef118d204cb9145)。软件MIT，版权2026 ByteDance Ltd.及关联方。本包不打包该仓库源码、PDF、图片或权重。
- [Base新版公开实现](https://huggingface.co/ByteDance-Seed/Stable-DiffCoder-8B-Base/blob/9a79dfa4d6d0cb56d4308fa2fde3447ddb86462f/modeling_stable_diffcoder.py)，与Instruct revision `10cdaf9b486f1cf0273ad968459dbe2d21a1482a`同源码。文中nfe含干净回填、不含提示预填；本包以明确命名的`nfe_style_count`展示这个计数口径，不执行该模型。
- [旧Base实现](https://huggingface.co/ByteDance-Seed/Stable-DiffCoder-8B-Base/tree/1a32eee228720b745e3d5a1eb838907e4aa48482)与旧Instruct `b5fd5dc011d47ab6d3669fe6fed8c172b9cd7f39`仅用于版本比较。新模型卡要求Transformers5.3.0，旧卡4.46.2；不能只换版本字符串就假设所有推理行为相同。

本包不宣称实现官方训练器、完整采样器或置信校准。固定位置标签没有语言能力，解析概率不是训练日志，调用次数不是速度。报告结果在网页中标明为来源报告，未混进本包结果。
