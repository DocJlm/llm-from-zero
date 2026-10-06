# 独立分发检查：当前开发包

> 更新：当前安装版产品检查见PRODUCT-CHECKS.md，采用成员清单9b2c2d032dfec5c0f7708ba99d0f658cd16807466ebea69beed0dcb55d79a8ca。下文是v3首次安装检查的历史记录；v5已补齐作者侧产品步骤，v6补齐源码包文档并核相同运行成员。

## v3首次独立安装记录

2026-10-06。采用 `results/release-build-v3` 中的0.1.0.dev1开发包。它已通过独立安装与CLI检查，尚不是8项产品检查全部通过或整书首版发行。前两轮失败及原包均保留，不能用旧结果替换本轮身份。

| 产物 | 字节 | SHA-256 |
|---|---:|---|
| llm_study_assistant-0.1.0.dev1.tar.gz | 273861 | c76ed74bf3dda0573d0008cc457f6820c2ad993e7eb43d8624f10b33294321ef |
| llm_study_assistant-0.1.0.dev1-py3-none-any.whl | 139133 | 664b2fbc4643a7a34d4a50bd2214eb9d0fb0932b4d034cb6dcc4732ae16eea27 |

清单有46个代码/数据/网页/许可成员，不包含清单自身；清单文件SHA为 `8428289c8db19111afb364ce6ab3b8debaa43a95d049970fce3d05d5ba759e1d`。它采用与数据库对象摘要一致的规范化UTF-8 JSON：键排序、紧凑分隔符、无尾换行。安装运行先逐成员核摘要、必需成员及多余文件；损坏时不回源码目录补文件。pyc缓存不计入发行成员。

## 实际构建与安装

`scripts/build_release.py` 在新的临时暂存区复制明确的源码成员，用ui自己的锁执行npm ci/build；再运行build1.6.1的默认sdist→wheel，实际后端setuptools84.0.0。日志明确显示从sdist构建wheel。两归档逐成员核实际字节/SHA；源码归档包含独立UI源/锁、构建脚本、合同和作者检查输入。wheel不含fixtures期望、上游快照、node_modules、工作库或历史结果。

许可证从本次实际文件复制，源/版本/字节身份在包内licenses/license-sources.json。保留CC BY-NC-SA 4.0归属说明、easy-vibe固定版本与改编范围，以及Vue与运行依赖各自原许可。包内NOTICE说明根THIRD_PARTY_NOTICES中的其他实验并不包含在本包。没有模型权重或在线Vue依赖。

`tests/run_distribution.py` 在源码目录之外建两个新venv，清除PYTHONPATH/PYTHONHOME。正常环境的模块实际位于新环境site-packages；通过Python -I以及审计钩子，拒绝运行应用访问本项目源码目录。另直接调用真实console script `llm-study`。无工作库时doctor为ready/workspace_present=false且没有新建目录；init后doctor为ready并检查真实库。

本次实际Python3.13.7；新环境解析出的依赖为jsonschema4.26.0、attrs26.1.0、referencing0.37.0、rpds-py2026.9.1、jsonschema-specifications2025.9.1。项目声明Python>=3.12不是跨解释器/跨系统实测结论。普通wheel运行不需Node；本批源码重建实际用Node22.23.2/npm10.9.8，详情以commands.json为准。

新问题为“独立安装验证：记录没有次数这一项，可不可以直接记成零？”，由作者在本次验收时提供，确认不在冻结core题包中。实际返回材料，并逐段按原资料字符区间核对。保存笔记后用新CLI进程重开，note_id/修订1和原回执一致；同操作再提交不新增修订。另实际导入WHEEL_CARD_OCT06新文本，普通检索只命中新卡片。它们不是独立读者评审或模型质量测量。

## 两次失败与修复

1. release-build-v1构建成功，distribution-v1的提问报record_digest：发行清单以排版JSON文件字节作摘要，历史读取按规范化对象核摘要，二者不一致。修复为同一规范化编码，并在加载时拒绝非规范化清单；未修改旧包或失败报告。
2. release-build-v2安装后提问完成，但接收端中文与原文区间不符。Python -I忽略PYTHONUTF8，本环境重定向编码实际为gbk、utf8_mode=0（4e1ae7）；驱动以UTF-8读取，造成输出损坏。CLI现显式将stdout/stderr设为严格UTF-8。distribution-v3在相同-I入口核原文切片通过。

v3还将一次性安装副本的清单改为排版编码，doctor正确失败；恢复原字节后重新ready。另从完好wheel复制出缺app.schema.json的坏包，在第二个新venv安装，doctor与init均报告package_integrity，init没有创建工作库，完好归档SHA未变。诊断对象由外部检查器拿完整包Schema核形状，坏应用本身没有收到Schema补充。

## 采用范围与余项

构建/安装日志、归档清单、环境身份、逐命令stdout/stderr/退出码与新问题原件分别在release-build-v3及distribution-v3。本批执行P01/P02/P05的作者侧步骤；独立审查未完成。新增源码资源核验后，core29、开发补充13、HTTP生命周期2定向回归通过，源码清单摘要 `64352f586bb06520ea03094291a75bae57b513f4c04d05ba44aa7050e2b139dc`。源码摘要与发行包清单是不同对象，不能互换。

上一HTTP/UI批的112案例与两视口记录仍对应当时源码4e3371…；本批没有把全部112项重新运行在wheel上。待P03/P04/P06/P07/P08：安装版CLI↔网页同任务、新问题与保存重开、完整键盘/审核、缺JS复制件、重启撤权、受控服务的页面取消和关闭。UI源码构建产物与上批同字节，但不以此代替安装版浏览器实查。

还需1514八节六题、独立审阅与书站集成及整书剩余目标。仓库继续私有备份，未上传PyPI、未公开Pages；模型/真实分词器调用0。
