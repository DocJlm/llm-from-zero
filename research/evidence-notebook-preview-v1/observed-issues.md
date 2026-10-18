# 局部预览问题记录

0ff81f服务已启动，但main.js误用了不存在的styles/vp-doc.css，依赖扫描失败。f71b0d核实际路径为styles/components/vp-doc.css；保留原main后只修导入，沿用同一活服务。不是主站或组件算法失败。

39cc01首浏览器唯一错误为favicon.ico 404，六组件均完成SSR/接管且useId对应正确。仅局部预览加空data favicon避免无关请求，沿用服务。

130d36首轮交互前11项通过，第12项恢复旧修订检查失败。原因：act(save)无条件把选中修订切到列表末尾，即使历史候选保存已被拒绝。保留原组件before-selection-fix；只在notes长度实际增加后切换。v2仅重查受影响版本动作并继续原未执行回执/分母/键盘/手机检查，不重跑前8项。

55921f修复后的版本/回执/分母8项通过，键盘检查对outlineWidth精确等于3px的假设失败。2dfbbb实际焦点为top输入，:focus-visible=true、solid、2.4px绿色，CSS源仍3px，属于浏览器像素换算。v3只把检查改为可见solid且宽至少2px，并继续尚未执行的截图/手机检查；不修改产品样式。

九图实际查看发现暗色表格VALUE/DETAIL格从书站继承浅背景，文字却变浅，按钮固定深绿也偏暗。before-dark-fix保留组件；显式设置单元格背景/文字及高亮格配色，暗色交互文字用浅绿，原图外的SVG字用主题文字色。只改本组件CSS，后续限定暗色对比度/截图复查。87ce90内联regex命令被PowerShell拒绝，没有执行SSR检查；改文件方式另查。

136abf限定暗色检查确认格子已修复（12.81/9.18），按钮仍只有3.21对比度。33bafd发现Vue把:global(.dark) .en-lab编译成单独.dark，变量被组件本地值覆盖。保留before-dark-selector-fix；先核编译器，再用.dark .en-lab得到正确的带scope后代选择器，继续同一限定检查。
