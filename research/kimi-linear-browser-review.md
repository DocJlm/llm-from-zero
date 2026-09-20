# Kimi Linear三篇与Lab31局部验收

2026-09-20，root完成。此为单个技术专题验收，不等于Kimi全家族或完整首版。

## 全文审校与实际实验

root全文阅读模型/论文/实验三稿、18题解答、Lab31三个Python文件、README、requirements、作者验证/交接资料。原28页及四份FLA来源的阅读范围沿用既有冻结台账，不冒记本次重新通读整个上游。此前root已核原研究包与32项证据。

本次作者包manifest SHA `506b9e2444c2fc0ba920fb76d850dc794d006a9ecdabb23b12d6ef196dc33f1d`；16个冻结文件逐个SHA/长度复验通过。root重新执行24个CPU unittest全部通过。另用12组独立全时段状态方程：把各步`S_t−A_tS_(t−1)=beta*k*v^T`组织成Kronecker块线性系统，一次dense solve求所有状态；dk1/2/4、dv1/3、T1/7/11，与递推及两种chunk结果最大误差均小于2e-12。真实CLI在外部cwd执行与保存report完全相同；已存在目录拒覆盖且report未变。首次拒覆盖检查缺-X utf8造成stderr解码错误，补参数后重跑通过；不是算法失败。详见`kimi-linear-topic-root-verification.json`。

三稿复制到docs后只改一个数学排版错误：遗忘门`operatorname`前缺反斜杠，原KaTeX语法能通过但含义显示不对。修为`\operatorname{softplus}`；作者冻结稿保持原样。集成实验唯一Python块以六位置上下文实际执行，输出与参考完全相同，见`kimi-linear-published-snippets.json`。

## 网站实际检查

- 94篇文章＋7导航，catalog前置/关联/ID检查通过；build21.02秒成功，27项JS测试通过。已有大bundle提示仍在，无新增错误。
- 4199本地preview启动即查看首页，之后查三新页。未部署。
- 手机390×844：模型88、带读92、实验37处KaTeX，共217；0错误、0超出各自容器的display公式；页面整体宽390。答案展开后再次核宽公式。
- 每篇6个答案均逐项真实点击展开，确认6个open，共18。模型related入口实际点击到带读，再点击带读related到实验，URL/标题正确。
- 搜索“两次写入”出现带读对应小节，实际点击结果后URL带anchor，标题top124.171875，搜索框关闭。
- 浅色/深色手机与1440×1000桌面截图实际查看；errors/console均为空。预览和浏览器均关闭。

实际查看的6张截图在research/screenshots：`kimi-linear-model-answers-mobile.png`、`kimi-linear-paper-ut-mobile.png`、`kimi-linear-paper-ut-dark-mobile.png`、`kimi-linear-lab-sequence-mobile.png`、`kimi-linear-search-mobile.png`、`kimi-linear-paper-desktop.png`。

## 边界

CPU核对显式小矩阵状态、数值/因果/续算与条件资源算术。没有模型训练、权重下载、FLA生产kernel或GPU性能验证。48B/3B、1.4T控制组、5.7T发布对照各自条件保留；不将K3门控或AttnRes并入原Linear。整书继续制作，不发布半成品。
