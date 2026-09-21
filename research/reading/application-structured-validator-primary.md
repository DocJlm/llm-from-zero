# 1503 验证器采用前的有限源码阅读

2026-09-21，root。在用户要求收尾1502后停工之前完成的接读；Lab85尚未实现。

实际环境仅查询包身份：jsonschema 4.26.0、referencing 0.37.0、jsonschema-specifications 2025.9.1。采用文档为[4.26.0 Schema Validation](https://python-jsonschema.readthedocs.io/en/v4.26.0/validate/)，网页工具turn588view0，重点读Basics、Validator Protocol、类型检查与Versioned Validators。没有声称全库代码审计。

源码实际读到：`_types.py`1–80、176–末；`validators.py`307–325、349–398、812–858；`_keywords.py`36–90、149–161、231–238、269–313、382–391。缓存保存完整文件身份，但没有将未读行计入阅读。9b87cc复合命令因末尾可选labs/requirements.txt不存在而exit1；此前源码输出完整，未发生验证失败。

具体观察：

- 基础integer排除bool；Draft6开始额外接受`float.is_integer()`，2020-12沿用。因而有限float1.0可按integer处理，不能只引用基础is_integer函数而漏掉draft重定义。
- number先排除bool，再接受numbers.Number；不能凭该类型检查保证有限浮点数或任意复数都属于JSON原文。Lab85应先按实际JSON解析结果处理范围，不能把Python对象类型等同于JSON词法。
- Draft202012Validator绑定2020-12 meta-schema、对应type checker，以及if、required、properties、additionalProperties等关键词。
- check_schema检查schema自身；iter_errors按已注册关键词生成错误并附实例/规则路径，未知关键词不自动等于非法schema。
- properties只检查存在属性，required另查存在性；additionalProperties处理同一schema对象下多余名称。条件if先验证，再执行then或else，不能把if本身当成最终拒绝条件。
- minimum只对number比较，minLength对字符串用len；长度至少1不是去空白后的非空。业务非空与算式事实另核。

没有导入验证器、检查本章schema、运行fixture或创建Lab85。完整schema仍未落盘；下一电脑应先完成设计与版本固定，再安排一次有针对性的有限验证，不把这份源码观察称为运行通过。
