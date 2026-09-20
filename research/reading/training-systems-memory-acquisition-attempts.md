# 获取过程

首次GitHub API tag请求因公共rate limit返回HTTP403，未取得文件或产生阅读记录。随后改用官方release网页链接固定commit；没有更换目标版本或使用本地torch导入。web工具API入口亦返回Internal Error，均不计已读。

首次猜测snapshot文档为`docs/source/torch_cuda_memory.rst`返回404；随后沿官方页面源码链接定位为`.md`，只补取该正确文件，保留原获取错误及supplement来源身份。没有把失败请求或HTML缓存当全文阅读。
