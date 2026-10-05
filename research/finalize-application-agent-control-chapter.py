"""Persist the verified 1511 checkpoint without changing historical handoff text."""
from pathlib import Path
import hashlib
import json

root = Path(__file__).resolve().parents[1]
def record(name):
    raw = (root / name).read_bytes()
    return {"path":name,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def save(name, value):
    (root / name).write_bytes((json.dumps(value,ensure_ascii=False,indent=2)+"\n").encode("utf-8"))
report = json.loads((root / "research/application-agent-control-browser.json").read_bytes())
assert report["status"] == "bounded_chapter_browser_passed" and report["session_list_empty"]
assert len(report["screenshots"]) == 9
for item in [report["formal"],report["build"],report["calls"],report["catalog"],*report["screenshots"]]:
    assert record(item["path"]) == item
integration_path = "research/application-agent-control-integration.json"
integration = json.loads((root / integration_path).read_bytes())
integration["browser_review"] = record("research/application-agent-control-browser-review.md")
save(integration_path,integration)
accept_path = "research/application-agent-control-source-acceptance.json"
acceptance = json.loads((root / accept_path).read_bytes())
acceptance["integration"] = record(integration_path)
acceptance["browser_review"] = integration["browser_review"]
save(accept_path,acceptance)

progress = """
## 2026-10-06：1511八节六解答、正式接入与限定网页验收

接续be09256，Lab93实现已先私有同步。正式正文59292B/SHA3b59a8785fee6d840a7bd6b24e1b60df68760a459b6b0634d6454c9f72ddfc4d，候选59716B/SHA9b2359a4310928634f9f733405afd291621abdf7e62933ceb1cd4e6a1152d990。87d25b/6c1345/9824f2/b17d47作者分段全文读，纠正预算前置条件、首次attempt解释、能力范围与记录ACL、控制器真实调用顺序及final前置范围。没有把作者审读登记为独立复核。

f35b27运行正文保存结果读取器，S12/S48/S67三行与原run一致；两条新内存预算变体S13 D=3和U=1符合手算，不重跑原70条正式结果或模型。2689a6最终候选静态，985bcd正式接入和静态通过：58公式/13显示式、八节六解答、16表/七围栏/六正文内链，一Mermaid组件。原42对象、179输入、639产物身份仍一致。1510仅加related回链，旧整文件验收对应修改前版本。

唯一生产构建21ba1c exit0，VitePress142.02秒、全命令146.206秒，222内容+7导航；原大chunk提示保留。189211浏览器启动成功；204条driver记录，桌面1440×1000/手机390×844均无根溢出，58公式正尺寸、六题Space展开、5/14超宽容器真实ArrowRight移动，SVG八节点与407字符文字定义核对通过。524字符Python完整复制、收藏刷新/取消、1300px和5%进度恢复、全标题搜索、1510及首页往返通过，九图亲看。e4514f关闭后复查无会话；End未横移与立即关闭列表短暂残留都真实保留。573707接收器通过。

维护证据见application-agent-control-{source-acceptance,integration,browser}.json、browser-review.md、reading/application-agent-control-course-author-review.md及chapter-checks.json。84ba88现查仓库PRIVATE。未公开、未运行模型/API/云GPU、未新增原文通读计数。独立复核1503–1511及全书其余门槛仍待，Goal active。下一步按curriculum-applications.md推进1512“一个任务跨几轮，靠什么接着做”，先核上下文/任务状态/长期记忆/恢复来源与实际采用代码，再闭合Lab94；不将摘要当原始证据、不盲目重放结果未知的操作。
"""
p = root / "research/application-agent-control-progress.md"
assert "1511八节六解答、正式接入与限定网页验收" not in p.read_text(encoding="utf-8")
p.write_bytes(p.read_bytes()+progress.encode("utf-8"))
log = """
### 2026-10-06：1511有限控制循环正式接入

Lab93先冻结179输入、再实现并保存70run/639非report产物；正文基于原始轨迹完成八节六解答、作者全文审校和两条新预算手算核对。正式59292B/SHA3b59a8785fee6d840a7bd6b24e1b60df68760a459b6b0634d6454c9f72ddfc4d，58公式/13显示式、一Mermaid图，站点222内容+7导航。21ba1c唯一生产构建成功142.02秒；573707接收204条浏览器记录，桌面/手机无根溢出、六解答、5/14横移容器、524字符复制、收藏/1300px阅读恢复、标题搜索和1510/首页往返通过。九截图亲看，最终会话关闭。具体过程与边界见application-agent-control-progress.md及browser-review.md；独立/全书/公开验收未完成，继续私有备份。下一章1512跨轮任务状态与记忆。
"""
p = root / "research/implementation-log.md"
p.write_bytes(p.read_bytes()+log.encode("utf-8"))
p = root / "HANDOFF.md"
raw = p.read_bytes()
start = raw.index("> **2026-10-06续作定位**".encode("utf-8"))
end = raw.index(b"\n",start)
intro = "> **2026-10-06续作定位**：1511《多走几步以后，怎样让过程停得下来》已正式接入，222内容+7导航。正式59292B/SHA3b59a8785fee6d840a7bd6b24e1b60df68760a459b6b0634d6454c9f72ddfc4d；八节六完整解答、58公式/13显示式、一Mermaid图。作者全文审校、静态、唯一生产构建21ba1c（142.02秒）及573707限定浏览器接收通过：桌面/手机全部解答/公式、5/14超宽容器横移、524字符复制、收藏/1300px及5%进度恢复、搜索/1510/首页导航；九图亲看，e4514f会话已关闭。Lab93此前be09256已私有同步，179冻结输入、70保存run/639非report产物不变；本批只读取原结果及新增两条小型内存预算变体，模型请求0。具体见research/application-agent-control-{progress.md,integration.json,source-acceptance.json,browser-review.md}。84ba88现查仓库PRIVATE；本批继续私有提交push，未公开。下一步按research/curriculum-applications.md研究1512“一个任务跨几轮，靠什么接着做”的上下文、状态、记忆与恢复，闭合Lab94后写作；尚无1512正文/实验。独立复核1503–1511及全书最终门槛仍待，Goal active。下方迁移正文保留历史断点。"
p.write_bytes(raw[:start]+intro.encode("utf-8")+b"\r"+raw[end:])
print("Recorded 1511 chapter/browser checkpoint; goal remains active and publication private.")
