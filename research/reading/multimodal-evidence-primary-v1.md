# 1618证据位置采用来源：限定阅读记录

2026-10-19。四份原件在.references/multimodal-evidence/primary-v1，身份见research/manifests/multimodal-evidence-primary-v1.json。b8b458只证明下载，清单downloaded_not_read保持采集时状态；本记录另述实际范围。不是论文或Datawhale新增通读。

| 来源 | 实际阅读范围 | 具体采用与不采用 |
| --- | --- | --- |
| Web Annotation Data Model，2017-02-23 Recommendation | turn889view0的4.2/4.2.1、turn889view1的4.3/4.3.1指定段落与可见表例；e89733固定缓存对应四节直接段落复读 | 选择区域和资源版本分开描述；先找正确表示再解选择器。内部asset/view合同不声称JSON-LD或完整标准兼容，不因采用这些概念就实现全部State机制。 |
| Media Fragments URI 1.0 basic，2012-09-25 | turn889view2采用4.2.1/4.2.2；63ae58固定缓存两小节正文、语法与例子实际完整读 | 时间为半开区间；xywh后两值是宽高，而Lab框后两值是结束边界。NPT便利写法不承诺帧精度。未读完整传输/HTTP/错误恢复章节，更未实现全URI解析。 |
| Pillow12.0.0 tutorial.rst | e4cc27固定源第135—195行，重点140—158裁剪坐标；Context7另取open/NEAREST/resize有关片段 | 像素间边界，不把首像素中心当坐标零。实际环境Pillow12.0.0；Context7 main片段非固定12.0.0源码全文，不增加源码通读信用。 |
| Python3.13 wave文档快照 | 5c7983从固定HTML按ID提取open/getparams/readframes/setpos/writeframes各方法说明 | open读写分开；readframes至多返回n帧，所以程序核实际payload长度；setpos是帧位置。下载时文档显示3.13.16，实际解释器3.13.7，二者分别记录；没有把整个标准库页面或底层实现算已读。 |

最初wave纯文本查找因HTML元素拆分未匹配完整名字，输出空段及尾部，不算已读；随后5c7983按DOM ID准确读取。媒体规范id是h4内的a，e89733第一次直接子段提取为空；63ae58从父标题到下一标题读取成功。一次web批输出截断，只采用实际可见范围并用固定缓存补齐必要小节。

本项目代码为原创实现，只使用上述接口和概念，没有复制上游代码随仓库发布。图像与声音来自此前原创Lab101/104，旧源文件保持；6e05e4读取其生成/映射实现的可见采用段落，不增加上游阅读信用。四份原件SHA直接在build_bundle_v1.py固定，并在实际生成前校验。

教学上的关键区别来自本项目反例：位置合法仍可能错列；相同坐标可对应不同页；相同PCM字节可有不同采样率解释；几何逆变换不能恢复裁剪信息。这些是原创合同与实际材料观察，不能误写成标准为模型语义作了保证。
