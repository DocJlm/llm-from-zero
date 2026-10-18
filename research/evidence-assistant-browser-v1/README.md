# 浏览器证据说明

这些文件记录作者使用Playwright CLI实际操作本地Lab114应用。最终12项结果由4c037a工具原返回抄录到final-controls-result.json，未为了生成文件再重复写入工作库。final-controls.js是限定复核脚本，需要已连接且已建立本轮特定QA记录，不是通用首装脚本。

首次完整流程含创建任务、选择作者PNG/WAV文件、写明确操作者观察、先存r1待审、再审核并存r2支持。最后反复重开同库确认r1仍待审，注释中的HTML标签按文本呈现。浏览器实际观察、故障和修复范围见observed-issues.md与../reading/multimodal-evidence-assistant-web-v1.md。

最终桌面适应栏宽是desktop-fit-final.png；desktop-final-v1.png展示原始尺寸滚动模式，并非图片被裁掉的数据。mobile-image-final.png、mobile-note-r1-final.png是最终构建。mobile-audio-v1.png、mobile-hidden-note-v1.png和较早截图按发生时版本保留；旧截图不替换为修复后截图。note-revision1-first.png只保存，未额外计入本轮视觉查看数。

before-fix与before-scope-fix保留修复前源码。final-source为最终四个界面文件和资产清单，web-followup-v1/sources保存最终HTTP源码。workspace-final在服务91333退出后复制：仅作者素材和QA笔记，无连接令牌/模型权重/私人资料。不要把它当自己的学习工作库覆盖使用。

音频只做静音播放/seek/暂停程序观察，未听核。未配置完整模型，人工观察不冒称模型答案。无公开部署，独立wheel/仓库外安装还未做。最终浏览器控制台错误0、警告0；启动时旧版本曾favicon404，另有停服后旧标签网络错误，均不从历史中抹掉。

## 分页限定补充

收尾源码读回发现后台刷新会重置offset；已保留before-pagination-fix。仅改首屏刷新与已载末页位置的分离，范围变动/断开重置。217108实际重新构建；8547fa使用明确作者构造的123条任务HTTP响应，真实浏览器定时poll后偏移依次0/50/0/100/0，五检查通过，累计123条且已尽不再显示更多按钮。没有创建123条真实任务或产生模型结果。897cd3控制台0/0。

最终源身份是final-source-v2与当前web-assets-v1，之前12项补验及final-source按当时版本保持，不重跑已通过流程。0e398a关闭分页浏览器，4321d2服务42585收到Ctrl+C终止exit1；该服务只有静态读取，所有library请求被控制路由替代，无业务写入。最初启动连接文件路径误写到labs下，f4b527在提交前原样移入被忽略local-data，未打印令牌或提交；最终身份检查会扫描全部候选提交字节，确认无连接文件/实际令牌残留。
