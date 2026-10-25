# 二进制属性修正

git add终态确认后，首轮暂存检查在部分mesh.bin上报告trailing whitespace。Git的内容启发式把这些float32缓冲的开头识别成文本；它们本来就是规范定义的二进制，不能修改字节来消除“空格”。

参照仓库已有的特定.bin属性，为`labs/154-star-surface/**/*.bin`添加binary属性，未改变任何资产文件。旧.gitattributes逐字节保存在before，单独记录旧新hash及限定路径。后续staged-v2为最终检查，原失败日志保留；不重跑训练或改动评分阈值。
