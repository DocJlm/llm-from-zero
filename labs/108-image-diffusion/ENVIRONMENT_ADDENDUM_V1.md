# Lab108新建环境的补充说明

2026-10-17。本补充说明适用于B/C及后续D的新环境；不重写已冻结的输入或实际结果。

早期有限运行报告记录Python3.13.7、NumPy1.26.4；B_SPEC第12节把这组观测版本直接列为基础环境，范围过宽。报告如实保留当时加载环境的版本字段，但其安装/构建来源尚未完整审计，不能据此断言读者可从常规wheel重建相同组合。

[NumPy1.26.4发布说明](https://numpy.org/doc/stable/release/1.26.4-notes.html)明确支持Python3.9—3.12。为保留已采用NumPy1.26.4而避免这一安装歧义，新建环境选择**CPython3.12系列**；C01/D环境门槛必须固定实际补丁号、解释器来源和所有wheel的SHA。参考[Python3.12维护发行页](https://www.python.org/downloads/release/python-31210/)区分发行系列与当前补丁，不把3.12.10宣称为最新版或强制读者退回旧补丁。

本次只查PyPI元数据，已确认Torch2.9.1、SciPy1.16.3、NumPy1.26.4有CPython3.12的Windows amd64及Linux x86_64发行文件；文件存在不等于整套环境已经安装通过。Torch的CPU/CUDA构建必须分别固定。Pillow12.0.0、Diffusers0.35.2以及C列出的Hub/序列化依赖也在资产门槛登记，运行前做导入、给定数组/配置及保存重载检查。

保留旧结果时沿用其真实环境身份；在新环境执行时新建结果目录，不覆盖旧结果，也不把不同环境输出逐位一致作为未经检查的承诺。优先使用已保存原创数据，避免单靠种子跨环境重新生成。环境元数据清单见`research/manifests/multimodal-image-diffusion-c-environment-v1.json`；本次没有更换解释器、安装全局包或重跑旧实验。
