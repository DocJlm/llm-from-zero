# 1617六个机制交互：实现与局部验收

2026-10-19，父cabe550e7144248406260f5714acbf9d28f38e62。b63431起始干净，Goal actual active；上轮六题与本轮交互都为progress。完整B/C/D、八节及六解答继续保留，没有用交互代替正文。无新模型、训练、GPU、论文/Datawhale通读或独立代理。

## 实现与采用范围

按multimodal-unified-interactions-spec-v1.md先定六模式。新增UnifiedMultimodalLab.vue、unified-multimodal.mjs和unified-multimodal-examples.json；用四个已存来源的SHA绑定六题算术及C请求计划。代码中的数值都是原创确定计算/假设计数，不写回Lab113实际实验产物。

representation用2×2灰度格区分均值、MAP与同分布独立抽样；vocabulary展示联合/图内概率及logit梯度；attention用13位置允许矩阵与两层均匀平均展示u/35绕路；sampling分开遮罩后验、严格并列/稳定重遮罩和CFG类别温度；reduction展示样本、rank/micro和任务概率的有效权重；evaluation按图像slot配对，另提供可展开的KV算账。

采用frontend-design和Playwright技能，沿现有书籍字体、墨绿/暖橙、表格与原生控件。不换框架、不开外部服务。Vue3.5.29采用接口经Context7核官方[useId](https://vuejs.org/api/composition-api-helpers)、[computed](https://vuejs.org/guide/essentials/computed)和[可访问性](https://vuejs.org/guide/best-practices/accessibility.html)选定说明；只读返回的相关段落，不记框架整页/整仓通读。useId在setup顶层，输入label/标题关联唯一，computed只派生结果。

六标签分别在1.6后vocabulary、2.4后representation、5.12后sampling、6.7后attention、7.6后reduction、7.12后evaluation。67c792逐字节检查去掉标签可恢复原文件；最终67f5a9核旧正文164714B原样（制作状态另行更新）。正式主题尚未注册组件，没有正式1617或主站导航变更。

## 计算与功能

872820七组首次PASS：六模式数值/端点/不变量/拒绝/null，以及Vue脚本和模板编译。默认值对照已存六题报告，其他值按独立闭式/显式允许集合核。包括所有图内共同偏移不变、所有rank切分、后验45组、两图颜色16组合、零概率与空分母。原B/C检查未重跑，没有模型或GPU。

3ee203创建tmp/unified-multimodal-preview，仅本地fixture，源文本和SHA保存于unified-local-preview-v1.json。npx已存在，固定@playwright/cli0.1.22；e6255b启动预览49377/5185，f5a082开启隔离浏览器unified1617/PID36116。447405大快照输出截断后e81600保存完整并限定读控件；9d4d7f实际打开动态选择与KV，953fa9读取新增控件，不凭未见UI猜元素。

eceda7的functional-v1全部通过：六默认记录、54个ID全部唯一、0无label控件、0丢失标题关联；原生键盘p0/概率/CFG端点；先验0/无M后验未定义；并列重遮罩、任务缺失、级联计数夹紧/禁用、按实际图像改答案、单卡KV与副本区分；真实复制本项目当前记录及读回、复位/输入变化清反馈、模拟clipboard拒绝后的手动回退；六题展开/关闭、101公式、0pageerror。模拟拒绝只临时替代本页writeText并恢复，未读用户之前的剪贴板。

## 视觉、原失败与有限修补

visual-v1首先通过浅色1440×1000、390×844、320×760：无页面/组件横向溢出，button/select至少44px，宽表可聚焦。随后在320宽度找桌面主题switch超时，0958b5结果passed=false保留；e5e5ce真实快照显示导航已经收成mobile navigation按钮。失败属于检查路径，不是组件本身故障。

visual-v2改为切换主题前恢复桌面视口，沿用上述三个已通过布局结果，仅继续三种暗色布局及后续检查，7bbb3a通过。实际ArrowRight后focus-visible为true、2px solid；表格键盘scrollLeft=40并保留焦点。未为了脚本通过隐藏导航或修改组件CSS。

15张内容长图逐张实际查看：六桌面浅色、六手机浅色、桌面暗色vocabulary、手机暗色错误mask、320暗色展开KV。它们使用组件高度+200的长视口，并把组件放在导航下120px；短视口布局检查另存，不能声称手机一屏容纳全部。最后一张自动缩图过小，改用original细节再次查看原尺寸，不把不可读缩图冒充完整视觉复核。

发现桌面reduction的旧“错误：本地均值再等rank平均”选项被截断。7ac738先把原27491B组件归档到unified-interactions-before-ui-v1/UnifiedMultimodalLab.vue.txt，再仅将该选项改为“错误：两组均值等权”。纯计算、状态和数据均未改。70d2ce只复核受影响选项：1440/390/320下全部选项文字宽度小于可用宽度，新桌面截图实际查看通过。旧15张及失败全部保留，不重跑七组或完整功能组。

最终共16张不同截图实际查看。宽表有自身横向滚动和明确提示，表格截图中右侧未展示列不等页面被撑宽。原生select最终标签完整；像素、数值、明暗状态和移动端布局可读。79480b console：Errors0、Warnings0。该证据不扩展成所有HTTP请求或正式全站验收。

## 最终身份、静态与清理

5c2cc8候选静态v16通过：177280B/SHAe466f1f133a1ffcec530f3c170d67f6a08a1919719267445bb94cb43ebf534ce，116源小节、310公式/105显示/12表/44来源，六details与六组件标签。正式内容仍242+7。67f5a9验证标签删除后旧正文一致、旧组件归档身份、唯一标签修补逆变换、未变计算/数据、最终Vue编译和保存浏览器报告；未把源码标题计数当运行时全部组件标题数。

最终组件27481B/SHA8efce1cb27ef11b7eec2a2b9d170c9bccc0c0f40a7ef420f4b18f106c88d4acf；原组件SHA01f7e090de08f52775fe539f0f9b05859bb7f594747584537a96ba65c33c1e65仍可从归档验证，首次报告未改。纯模块8438B/SHAab77371607219ab3c6b804339b0d25912fbdd224994325b59b39eee861133258。

ff5599关闭指定浏览器，1771bb向预览发Ctrl-C，退出1为有意停止；f9ee0c确认5185无监听、PID36116不存在，cleanup-v1已保存。无活进程待poll。67f5a9确认仓库PRIVATE。一次检查脚本工具参数中的反引号引起JS语法错误，未落盘/未运行，改为普通拼接后首轮检查通过。

下一步全章作者整合审校，然后注册组件、正式1617/Lab113阅读入口、导航/互链与生产构建及搜索/书签/阅读恢复/键盘/手机验收。六交互已制作并局部验证，不再列待首次实现。用户要求完整实验设计，不默认执行B12全训、C1446请求或云GPU；后续证据综合项目、多模态收束、第17编、家族、原文、Datawhale、全书审验与完整首版公开范围不缩。
