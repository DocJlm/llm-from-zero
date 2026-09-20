# Lab63优化模式入口修复

2026-09-20，root。独立实现审校指出，Python的-O/PYTHONOPTIMIZE会删除assert，原两个CLI仍可能打印pass。这不否定已经保存的普通执行结果，但核验入口必须拒绝这种环境。

原run_lab.py（5644字节，SHA7818b72689bdd236811f957d3e2704666c9d2ed5bf478fecb496dab4b85bd6c5）与verify_saved.py（1510字节，SHA9b2f22c612841e0e50939a76179b1464767a8ccd1e6b76bd4c2aa8910e5ea647）逐字节归档到 `labs/63-answer-verifiers/archived-source/cpu-formal-v1/`。原report/context不改。

现行两个入口在模块导入阶段用非assert的 `if not __debug__: raise RuntimeError` 拒绝优化模式，早于导入数学模块、创建目录或处理例子。现行保存工具只识别唯一已知原driver生成行，核对应归档大小/SHA后接受；checker、fixture和设计三行仍按当前真实身份严格比较，未知清单拒绝。原报告不回写，工具身份单列。

修复后计划：普通保存核验一次（重放同36例）；两个-O CLI各一次，预期拒绝、0检查器调用、原report不变、运行输出目录不创建。无新正式实验、模型、训练、采样或故意数学异常。身份修复不扩大解析器处理域。
