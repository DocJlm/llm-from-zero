# Lab114本地界面的来源与改动

使用固定Vue3.5.29、Vite7.3.6、@vitejs/plugin-vue6.0.9，独立package-lock从本项目Lab96同版本锁继承并改项目名。书站仍为VitePress+Vue；没有另建公网网站或更换托管平台。

src/book-base.css按原字节复用Lab96的同名文件，该文件改编自本书easy-vibe衍生docs/.vitepress/theme/upstream.css的1—68行；上游Datawhale easy-vibe提交130e9b75b28b524e8cc74e615fd9733a4e2b330d，CC BY-NC-SA4.0。保留原注释；新style.css覆盖品牌色并增加纸面阅读、证据/审核双栏和移动布局，不带原站品牌、备案或背书。

legacy-client.js按原字节保留Lab96 client.js供来源与共用ID/审核标签；新client.js扩展Bearer请求、字节上传和Blob读取。EvidenceApp借鉴旧StudyAssistant的连接切换、选择版本、显式审核/保存意图和回执模式，改为媒体view、ASR来源、图像区域/音频区间及新笔记修订；MediaReader、上传/视图与新的呈现由本项目编写。用户文本只用Vue插值，不执行材料里的HTML或指令。

Python HTTP层web_service_v1继承旧Lab96 Handler/LocalServer的有界连接、超时、错误响应和loopback校验结构，扩展上传容量、Blob媒体CSP与新业务分发；不改旧模块。界面静态文件构建到web-v1，web-assets-v1.json仅记录实际字节身份，不能替代HTTP/浏览器/安装验收。

原创及改编沿用根LICENSE.md的CC BY-NC-SA4.0，第三方依赖仍遵守各自许可。来源完整说明见根THIRD_PARTY_NOTICES.md及Lab96 ui/SOURCES.md；新独立安装包需保留这些说明及依赖许可。
