# 本地预览首次搜索的压缩等待

## 问题与限定诊断

修复中英混排检索后，浏览器第一次获取同一语言的完整索引仍花17.2835秒。索引为15,770,916字节；当时响应编码体积2,496,663字节。该记录只能证明资源等待，不能独自区分传输、临时压缩或客户端初始化。

root实读已安装VitePress 2.0.0-alpha.16的预览与压缩实现：`dist/node/chunk-CCYAX98b.js` 的serve段显式使用`compression({brotli:true})`；压缩中间件在符合条件的每次请求中创建压缩流。没有修改node_modules。

对已运行的4294预览，同一份固定索引仅顺序各请求一次identity、gzip、br。原始记录见[search-transfer-probe.json](search-transfer-probe.json)，脚本为[probe-search-transfer.mjs](probe-search-transfer.mjs)。三次解码后SHA均为`845ada87580de3b1daba610990a597dd887a866613e54b2fb82e0fb3fe21c6ce`。

| Accept-Encoding | 实际响应编码 | 首字节约ms | 接收完整响应约ms | 编码字节数 |
|---|---|---:|---:|---:|
| identity | identity | 4.55 | 30.14 | 15,770,916 |
| gzip | gzip | 3.20 | 416.57 | 3,860,397 |
| br | br | 8,868.00 | 16,888.76 | 2,496,663 |

解压与SHA校验在响应接收完成计时之后。没有浏览器查询、压力测试或模型调用；这三个请求不是延迟分位数实验。记录中的Brotli默认质量常数也不单独证明实现传入`level=-1`后的具体内部参数映射。

该对照与先前浏览器的编码体积/资源耗时相合，支持本地预览的逐请求Brotli路径是这次长等待的主要来源。它不证明GitHub Pages的缓存、压缩或网络会有相同问题，也没有测全站首次可用时间。

## 改动

`npm run preview`改用已经安装、现在显式固定为开发依赖的Vite 7.3.6 CLI，读取[preview.config.mjs](../preview.config.mjs)。网站开发与生产构建仍使用原VitePress，索引内容及查询算法未改。

该配置只从站点配置继承base，预览已有`docs/.vitepress/dist`，采用MPA。root与指定代理定点读了当前Vite的preview、htmlFallback、压缩和静态服务段：默认gzip开启、Brotli关闭；clean URL可对应`.html`；没有SPA首页兜底。小型中间件保留目录无斜线重定向及构建的404页面。裸仓库base仍须使用规范末尾斜线；这次不模拟所有托管平台的路径规则。

显式依赖的版本没有变更现有Vite，lockfile只增加根依赖声明。Node版本条件同步为其已安装版本实际要求的`^20.19.0 || >=22.12.0`。原README过期的文章数更新至本次构建前实际200篇，不能当整书完成。

官方说明入口：[MPA配置](https://vite.dev/config/shared-options.html#apptype)、[preview CLI](https://vite.dev/guide/cli.html#vite-preview)。本次行为判断以已安装7.3.6源码及后续实测为准，没有将现行网页的全部内容登记为旧版本通读。

## 实际验证状态

新预览仅绑定127.0.0.1:4295，后台隐藏启动。独立桌面会话已完成首页、1401首屏、四查询及真实段落点击、目录302重定向和站点404。首个索引资源是gzip，3,860,397 B编码、15,770,916 B解码，duration415.9ms。本次新浏览器只请求一次索引；没有清空操作系统缓存，也没有测完整UI首次可用延迟。九截图均由操作者实看，root读完整报告、核12项当前文件身份并看三张关键图，见[接收记录](search-preview-acceptance.json)。

四条工具定位/PowerShell失败原样留在原始JSON中；它们发生在搜索成功打开前，没有再次触发索引请求或证明网页失败。目录和404检查通过，404仍是现有英文模板，留待全站文字审校。旧4294服务在核对进程命令后停止；4295保留。随后1402构建已更新dist，因此旧索引身份按原浏览器记录和HTTP探针绑定，不能冒称root在新构建后又读到了旧文件。

生产构建产物、全文、单汉字、双字和标识符覆盖都保留。全量首版与公开站点验收仍未完成。
