# 1104与Lab60最终作者交接

2026-09-20。1104完整候选与Lab60已完成作者检查，等待root编辑/技术接收和并站。未操作Git、docs、旧实验或公开部署。

## 阅读与编写范围

全文读KL/TRPO主笔记、root审阅、交接与算术设计，完整读1101–1103；1007/1008仅读已记录相关段。直接读官方KL博客的完整派生正文、TRPO物理p3 TXT与PNG。精确路径、范围及来源SHA见阅读scope和design freeze；不把别人的20页/16页等通读归为本次新阅读。

章节：`research/reading/kl-course-1104.md`，ID `course-controlling-policy-changes`，order1104，建议正式URL `/zh-cn/course/11-reinforcement/controlling-policy-changes`。约31.7KB，81个已渲染公式、6道完整解答、1个完整Python代码块。正文SHA `05de5960b765adbb8741ac892904ad9a277ee1bf5e9518155c65405b04f8aafa`。

讲解主线是旧数据重复使用与参考行为保留，依次引入old/current/reference、熵/方向、全词表与采样k1/k2/k3、支持集、数值和梯度、序列前缀、奖励系数与变长分母。TRPO证明/求解和PPOclip保留给1105。

## Lab60真实完成状态

`labs/60-policy-divergence/`包含完整固定fixture、源码、来源、README及两套成功原始结果。39项检查由28数学/协议与11保存行为组成；6个不同中心差分坐标，最大误差约4.66e−11。正常和foreign-cwd两次运行完全等义，报告逐字段一致，不为效果重复运行。

无随机、SGD、critic或模型。每次数值运行15次autograd，共30；正文代码示例另外实际运行一次、4次autograd；作者总计34。验证器使用标准库，autograd为0。

变长三条均列一次的平均log比值明确是人工固定批，允许为负；按真实序列分布加权的KL另列。第24项future log-ratio使用固定reference，并显式说明直接score项期望为0的条件。

数值45文件已先行冻结，允许root先私有push；清单及SHA见 `kl-course-lab60-numerical-freeze.json`，后续正文制作没有动这些文件。本最终包另冻结README、正文与作者检查/交接，不回写旧数值freeze。

## 实际检查入口

```powershell
.venv/Scripts/python.exe -B -X utf8 research/kl-course-freeze.py --verify
.venv/Scripts/python.exe -B -X utf8 labs/60-policy-divergence/verify_saved.py labs/60-policy-divergence/outputs/cpu-formal-v1
```

第一条核本次作者产物、已冻结数值45包和设计6包的身份，读取依赖是历史观察身份，不锁死root持续编辑的docs。第二条只核保存数值、合同和来源，不训练或autograd。正文代码与排版已实际检查，避免为留存结果再次运行相同代码；对应JSON保留。

## 需保留的边界

失败路径只保证错误/traceback/求导次数及已有identity；不保证数学断言失败前全部中间数组都已保存。原设计中的更强保存目标尚未完整实现，未注入数学断言失败验证，不声称已经完成。两次实际数值运行首轮成功，未因此丢失失败数组。

静态公式/内链检查已完成，未进行本页网站构建、搜索、移动端或浏览器验收，由root并站后处理。Root对数值源码的审读与一次保存验证另有其自己的记录，本交接不把这些算为代理自己的独立审校。

后续若审稿需要改正文，请另存新版本审校身份；当前源码、报告和freeze都已停止写入。最终freeze SHA在消息中报告，避免自引用。
