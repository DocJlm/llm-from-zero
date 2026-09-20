# Lab72失败定位与一次Linux补采范围

2026-09-20，补采前记录。首次Windows包results/reference-v1保留原8文件；实际2F/2B/2step、11有效目标、24CE，两个Gloo组初始化尝试均失败。root首次CLI退出1；源为先push的9b08520。独立失败审读见first-attempt-review，未把本包交给成功verify，更未补造artifacts。

## 定位依据

实际失败文字为makeDeviceForHostname(): unsupported gloo device，不是端口超时或数值差异。三个相关环境键GLOO_DEVICE_TRANSPORT/GLOO_SOCKET_IFNAME/TP_SOCKET_IFNAME只读均未设置。root完整读固定Torch2.8 GlooDeviceFactory.cpp223行，原理路径是Windows默认WIN32注册项，而UV注册受GLOO_HAVE_TRANSPORT_UV编译宏控制；当前环境不能仅凭is_gloo_available=true判定设备工厂可用。

官方PyTorch2.8 submodule API指向gloo c7b7b022c124d9643957d9bd55f57ac59fce8fa2。其CMakeLists.txt138行完整读，43–55行MSVC分支明确set(USE_LIBUV OFF)。已核本地torch_cpu.dll中没有makeUVDevice/UV lazy提示字串，只作为编译路径判断的辅助，不能当反汇编证明。固定源已足以支持停止端口/环境变量盲试，不修改系统网络、不重编译PyTorch。

采用来源：
- https://github.com/pytorch/pytorch/blob/ba56102387ef21a3b04b357e5b183d48f0afefc7/torch/csrc/distributed/c10d/GlooDeviceFactory.cpp ，缓存.references/training-systems-ddp/GlooDeviceFactory.cpp，6895B，SHA45227bf39a0f190f5d69a54f11d3e74f42a1387ce2e001bf7880ae14b21d6469。
- https://github.com/pytorch/gloo/blob/c7b7b022c124d9643957d9bd55f57ac59fce8fa2/CMakeLists.txt ，缓存gloo-CMakeLists.txt，5054B，SHAd8c7a42ca15a37d5905286c1c02af43c1989ba6df03c2315de64975a194eceb6。

同时读官方issue150381正文和gh api返回的评论（2025-04至11月），其中官方维护者及复现者对构建问题的讨论只作线索；依据仍是以上固定实现，不继承评论中的不相容诊断。搜索出现其他项目issue和第三方索引，未作为本章技术依据。旧ProcessGroupGloo.cpp只另读476–553行，定位默认hostname分支；不计全文件新通读。

## 环境与预算

只读发现现有WSL Ubuntu24.04，Python3.12.3，有venv/pip而无Torch。在仓库忽略目录.venv-ddp-linux建立隔离环境，从官方CPU wheel索引安装torch==2.8.0+cpu；不动Windows既有.venv，不租用GPU或新云机器。依赖安装/元信息读取不创建模型、进程组或训练。三个生成源和五个原合同保持原字节，使用同一个35803B driver26e852cd…ee582，不修改初值、mask、容差、案例或次数。

新目录定为results/reference-linux-v1；仅运行一次既有完整两例。由于从Windows切到Linux构建，重新在同一Linux环境建立独立全批参照，避免用不同构建的旧参照替代同环境对照。新增固定预算10F/10B/6step、22有效目标、48CE；若成功，加首包累计12F/12B/8step、33有效目标、72CE。两组worker启动属于两个独立尝试，不能删去首包。没有额外热身、通信探针、随机案例、性能测量或恢复训练。

使用已有FileStore与共享120秒截止/清理规则，Linux实际环境和路径由原driver记录；不得自动循环重试。随后仅一次Linux异地cwd成功包verify，0新模型/通信；不承诺把Linux路径身份验证器当成Windows跨系统路径核验。若补采仍失败，保留该包并依据具体失败重新评估，不将命令成功预填成本或结果。

本记录制定时隔离环境正在安装，Linux候选尚未运行。先将首包、审查和此范围私有备份，再执行补采。外部源码缓存不提交，安装目录已入.gitignore。
