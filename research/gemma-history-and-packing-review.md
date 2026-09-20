# Gemma历史五页、803/804与Lab36/37审校

2026-09-20，root。七稿与42个解答全文审读，两实验核心/入口/检查/README全文审读，Lab37独立验证器全文审读。两份冻结清单22+29文件SHA通过，Gemma所引13来源与184旧冻结路径复验通过。沿用root之前实际全读的Gemma1/2/3报告与历史实现，不增记新全文次数。

Lab36独立NumPy标量注意力采用3组不同头数/长度/维度及window=1/局部/全局、softcap/QKnorm/插值。最大前向误差1.12e-16，全部Q/K/V坐标中央差分最大7.08e-10。作者28项检查再跑通过，外部cwd完整JSON与保存报告一致；新目录保存后再次请求拒覆盖，原字节不变。记录`gemma-history-root-validation.json`。

Lab37作者21组检查、768事件独立重放、磁盘恢复、行式注意力/直接CE/全参数梯度复核通过；5个正文Python块实际独立执行。root另用NumPy逐篇前向/CE，logits最大误差1.12e-16，18个参数中央差分最大9.12e-11（含明确零梯度坐标），外部cwd正式report完整对象一致，拒覆盖后9文件字节不变。记录`data-mixture-packing-root-recheck.json`与`data-mixture-packing-root-independent.json`。无模型能力、GPU或实际吞吐验证。

正式集成后111篇+7导航。初次build22.89秒；手机发现8处展示公式超过342px容器，在docs分行。Lab36缓存公式原写法省略bytes→GiB换算，改为显式除2^30，其他数学含义不改；作者冻结包保留。最终build23.27秒通过。无JS改动，沿用此前27项通过记录，未称本轮重复执行。

4205生产预览每次启动先实际浏览首页。390×844下七页全部正文宽390，无KaTeX错误/超宽展示公式/坏图。数学数71/31/44/38/56/53/55合计348。通过DOM实际触发每个summary点击，42解答全部open；不是仅数容器。搜索EOS点到804对应节，锚点距顶部124.36px；804页尾上一节→803、Gemma模型相关→报告3→Lab36实际点击成功。首个未加引号的PowerShell @e98被当变量，未导航；后续用带引号引用及实际可见定位重做成功。搜索区域没有role=dialog，选择器尝试失败后从快照读取真实searchbox/listbox，不算失败尝试已验收。

七张`review-*-mobile.png`实际查看，展示各页开头而非全部展开答案；展开状态/公式全页检查另由DOM结果记录。其他局部/深色/桌面截图与浏览器错误检查见后续追加。未公开，本组不代表全书完成。

随后实际查看`packing-eos-search-mobile.png`、`gemma36-cache-mobile.png`、`gemma36-cache-dark-mobile.png`、`gemma-history-desktop.png`；共11张截图。缓存换算公式浅深色清晰、1440×1000桌面侧栏/正文/页内目录正常。最终browser errors/console均为空，浏览器与4205预览进程已关闭。
