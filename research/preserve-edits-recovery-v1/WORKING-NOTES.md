# Lab151恢复批次续作定位

## 最新状态（下文实施中间笔记按历史保留）

完整包外workflow与保持检查均终态exit0。包内5223个非张量成员，原始核心与新运行均保留；训练payload、33生成作业状态/读取日志、七组评分、两图与本地一致。outside另实际执行36更新/72backward/793Editor入口；本地825，合计1618入口、72更新、144backward，最长仍每模型6步，主18请求质量全0。

HTML403后已从官方固定GitHub提交获得3缓存，3条部分阅读台账落盘。README/设计/SOURCES已更新且有before；runtime-adopted-v1说明设计快照与当前实现。当前进入清单、局部验收、维护更新和私有提交推送，不能预称已同步；最终Git验证为准。

## 实施中间笔记


父dd3ddd5b，Goal active，前一goal轮为progress。当前新增工作尚未提交，原正式337+7不变。已在.gitignore追加精确Lab151 pt规则；旧内容和README/设计的before已存。

已完成并终态：

- views-v1及view-check-v1：train2412/val318/test399真值分开，只复制7个JSONL+manifest，不复制图片；13检查/21open事件/3真实越界拒绝。生成不读combined truth或test truth。
- training-check-v1：三组各6与2+4完整payload精确相同，text254张量/49Adam状态，clean/noisy257张量/50Adam状态；每组27坏状态拒绝。实际36更新、72backward、108Editor forward；最长6步。三组样本/epsilon/time/eta流相同。教师检查点源身份已稳定，后面不要随便改checkpoint/runtime_data/training等共用文件，否则须明确新源版本及重验。
- generation-clean-full-v1是第一次4请求/32full前向预试，之后为配对oracle/rollout请求修订generation.py，保存before-generation-pairing。当前采用clean-full-v2为基线。
- generation-check-v1在clean full stop9的export metadata比较失败：payload和tensor/PNG一致，只有raw_file_sha256不同。观察并查看安装PyTorch构造器确认相对ASCII路径与绝对中文路径触发不同ZIP根名。原log/source保留；修改的是check-generation比较口径，保留每个文件自身hash并核规范化ZIP成员内容、tensor与PNG精确，不修改采样器。
- generation-check-v2在原父进程已经终态exit1后复用完成子作业，只运行缺的4个生成命令，已终态exit0。13恢复/29坏状态；text/clean full-cache误差9.5367431640625e-7/7.152557373046875e-7，PNG相同。物理矩阵288full+336cached+42prefill+19replay=685入口；另有预试v1的32full，总生成717。实际链第一输出作为第二条件，未读gold中间图。训练108加生成717=825本批本地Editor入口，尚无包外重复运行。
- evaluation-check-v1失败于故意损坏pt触发PyTorch weights-only parser IndexError；前版scorer已保存。只在torch.load处把该解析异常转换为无效记录。evaluation-check-v2终态0：15文件协议检查；主组18实际请求各项质量全0、有效18；8个cached请求为重复控制不混质量分母。三个单步组各4、oracle2、rollout4；无学习成功声明。
- gallery-v1两个实际对照图已view_image查看，所有神经结果仍为彩色噪声；参考/原图能看清形状和字。不是“编辑学会了”。

源码新入口prepare-views/read_audit/runtime_data/checkpoint/training/train/generation/generate/evaluate及各checks均在labs/151-preserve-edits。verify-workflow.py和make-gallery.py已写；完整fresh workflow尚未运行，要在最终包外跑。

三处边界：private/truth大文件只由离线preparer读；运行只读角色视图。text未用condition_proj，clean/noisy未用null，Adam覆盖按arm核验；DDP计划需处理unused参数。Tensor/PNG精确不等于torch.save容器字节精确，容器自身校验仍不可省。

当前官方PyTorch2.9网页的DDP unused参数与serialization ZIP/weights_only局部已通过web读；直接HTML下载HTTP403，raw官方固定提交快照fallback脚本已写，须运行并读采用段。安装2.9.1+cpu的21行writer构造器已读并有记录。不是全文/不是Datawhale信用。

接下来：完成有限文档快照/局部阅读记录；更新README/设计（保留before）和来源说明；把完整短流程包到仓库外，从原始数据重建视图、重跑训练/生成/评分/画图，核模块来源/结果/覆盖拒绝。然后保持旧2920缓存/65历史/26旧锁+核心锁/六旧Lab+Lab151核心/240正式源/78旧张量；新tensor全留本地，出索引。更新4维护/局部验收、private commit/push，Goal不complete。之后四正式页/两交互，再所有既定家族/阅读/公开验收。
