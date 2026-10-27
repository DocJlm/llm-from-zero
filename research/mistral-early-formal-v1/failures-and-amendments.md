# 本批检查失败与修订

## 旧目录全文件锁不适用于新增正文

`preservation-v1`退出1，具体为旧Seed空间formal-lock中`docs/.vitepress/theme/data/catalog.json`的整体SHA改变。四篇新正文需要写入目录，因此这是检查范围未区分可变目录与已验收正文，不是旧正文丢失。

保留`check-preservation-v1.py`、原日志和status。修订版仅将目录从旧整体文件锁中排除，同时单独逐项比较原416条对象必须完全相同，且当前恰好420条。其他35个Seed空间正式文件、41个字体文件及既有研究锁照常逐字节核验。`preservation-v2`退出0。

产品正文、组件和Lab数据没有因这个失败被修改。构建日志中的大于500kB chunk提示仍属于既有全书性能门，未将调整警告阈值当作修复。
