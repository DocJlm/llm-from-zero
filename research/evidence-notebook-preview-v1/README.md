# 六机制交互的局部SSR与浏览器证据

这是Lab114/1618的新EvidenceNotebookLab的独立局部预览，复用书站Vue/Vite和CSS，使用真实服务端渲染再在浏览器接管。不是正式1618页、生产构建或整站验收。

18项Node测试记录在../evidence-notebook-tests-v1.json，图像4/时间5输入由make-evidence-notebook-examples-v1.py调用现有Python定位纯函数获得，不包含媒体字节解码或语义判读。其他状态是明确作者演示。

浏览器行为按阶段保留：v1前8项不受后续act修复影响；v2修复后版本/回执/分母8项通过；v3完成焦点/手机2项。acceptance-summary.json只合成这18个不同检查，不把原失败记录改成通过。完整原命令输出保存在各log，组件修复前副本按before-*目录分开。

final-surface-result-v2.json是在最终CSS上的限定检查：六个SSR/浏览器ID一致，暗色两单元格和两按钮对比度均超过9，手机无横向溢出。十一张截图已实际查看，原暗色不清晰截图仍在；*-fixed.png是修复后结果。最终控制台0错误0警告（df4c74）。

final-source保留最后的组件/纯函数/数据/测试字节。服务50376已4bf89f退出0，浏览器bec433已关闭；server-runtime.json与server.stop是这次已结束运行的记录，不代表当前服务还活着。重新审校要使用新的运行记录位置，不能覆盖旧结果或仅看旧PID就假定仍运行。

原CSS路径错误、favicon404、失败保存后选中修订错误、浏览器2.4px焦点取整、暗色配色及Vue选择器编译问题详见observed-issues.md。原始API文档只读采用段落，不计整篇通读；组件与源码身份在本批验收清单中。
