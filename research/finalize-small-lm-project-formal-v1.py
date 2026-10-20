from pathlib import Path
import hashlib
import json
import subprocess

ROOT = Path(__file__).resolve().parents[1]
BASE = "research/small-lm-project-formal-v1/"
QA = "output/playwright/smalllm1707-formal/"
DEST = "research/small-lm-project-formal-acceptance-v1.json"
NOTE = "research/reading/small-lm-project-formal-v1.md"
PARENT = "e5f65fbb109256fba4b4d4afe88eb5479637fcaf"


def raw(path):
    return (ROOT / path).read_bytes()


def sha(value):
    return hashlib.sha256(value).hexdigest()


def obj(path):
    return json.loads(raw(path).decode("utf-8-sig"))


def identity(path):
    b = raw(path)
    return {"path": path, "bytes": len(b), "sha256": sha(b)}


def write_new(path, value):
    with (ROOT / path).open("xb") as f:
        f.write(value.encode("utf-8"))


def json_new(path, value):
    write_new(path, json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


assert git("rev-parse", "HEAD").decode().strip() == PARENT
assert not (ROOT / DEST).exists() and not (ROOT / NOTE).exists()
assert git("diff", "--name-only", PARENT, "--", "labs/121-small-lm-project") == b""
static = obj("research/small-lm-project-formal-static-v1.json")
assert static["passed"] and static["site_content"] == 260 and static["navigation"] == 7
for row in [static["candidate"], *static["checked"]]:
    assert identity(row["path"]) == {k: row[k] for k in ("path", "bytes", "sha256")}
assert raw(static["candidate"]["path"]) == raw(BASE + "candidate-before.md")
for row in obj("research/small-lm-project-build-v1/inputs.json"):
    assert sha(raw(row["path"])) == row["sha256"]
build = obj("research/small-lm-project-build-v1/report.json")
assert [r["exit_code"] for r in build] == [0, 0]
assert b"# tests 215" in raw("research/small-lm-project-build-v1/tests.stdout")
assert b"# pass 215" in raw("research/small-lm-project-build-v1/tests.stdout")
assert b"# fail 0" in raw("research/small-lm-project-build-v1/tests.stdout")
assert raw("research/small-lm-project-build-v1/tests.stderr") == b""
package = obj("research/small-lm-project-package-v1/validation.json")
assert package["passed"] and package["members"] == 239
assert [r["exit_code"] for r in package["commands"]] == [0, 0, 0]
assert package["prepared_files_match_reference"] == 15
assert package["generated_files_match_reference"] == 10
assert package["old_prepared_reference_unchanged"] and package["temp_cleanup_verified"]
for row in obj(BASE + "downloads.json"):
    p = "docs/public" + row["site"]
    assert len(raw(p)) == row["bytes"] and sha(raw(p)) == row["sha256"]
provenance = obj(BASE + "ui-provenance-v2.json")
assert len(provenance["sources"]) == 26
for row in provenance["sources"]:
    assert sha(raw(row["path"])) == row["sha256"]
assert identity(provenance["ui"]["path"]) == provenance["ui"]
assert sha(raw(BASE + "first-ui-data.json")) == provenance["before_sha256"]
first = obj(BASE + "first-ui-data.json")
current = obj(provenance["ui"]["path"])
assert {k: v for k, v in first.items() if k != "sources"} == {
    k: v for k, v in current.items() if k != "sources"
}
phases = [
    "init", "materials", "generation-retain", "generation-dedup",
    "reading", "search", "navigation", "downloads", "connections",
    "surface", "desktop-visual", "finish",
]
browser = {}
for phase in phases:
    row = obj(QA + phase + ".json")
    assert row["passed"] and row["cli_exit_code"] == 0
    assert all(not values for values in row["diagnostics"].values()), phase
    browser[phase] = {
        "report": QA + phase + ".json",
        "checks": len(row.get("checks", [])),
        "seconds": row["seconds"],
    }
for phase in ["generation-retain", "generation-dedup"]:
    rows = obj(QA + phase + ".json")["checks"]
    assert len(rows) == 4
    assert all(len(r["steps"]) == 32 and r["completeOutputUnchanged"] and r["identities"] for r in rows)
surface = obj(QA + "surface.json")
assert len(surface["checks"]) == 57
contrasts = [v["ratio"] for c in surface["checks"] if c["kind"] == "record-and-contrast"
             for v in c["contrasts"]]
assert len(contrasts) == 10 and min(contrasts) >= 4.5
assert obj(QA + "finish.json")["fonts"]["status"] == "loaded"
closed = obj(BASE + "runtime-closed.json")
assert closed["port"] == 4196 and not closed["listeners"] and not closed["browserProcess"]

# These are actual visual observations made through view_image, not image classifiers.
observations = {
    "course-desktop.png": "桌面标题、侧栏与右侧目录可读；长标题正常换行。",
    "material-author.png": "原创22/16文档、六副本及清单可读；首次元素截图带有固定导航覆盖，保留并另拍clean版本。",
    "material-public.png": "公开15902同流、零副本和停止结论可读；首次元素截图带固定导航覆盖，另拍clean版本。",
    "generation-retain-empty-1.png": "BOS、59号采样、两概率及完整输出首错8可辨；早期截图的导航叠层以clean版复核。",
    "generation-retain-rain-13.png": "第13步25输入、ID133/85、首次错误0均可辨；保留早期截图并另拍clean。",
    "generation-retain-long-note-1.png": "长提示32输入、初始裁44、ID67及首次错误2可辨；另拍无导航覆盖clean。",
    "generation-dedup-rain-13.png": "第13步ID3/03、完整原字节和首次错误0可辨；另拍clean。",
    "generation-dedup-long-note-32.png": "末步裁75、ID36、下一步禁用与完整输出可辨；另拍clean。",
    "mobile-reading-settings.png": "390宽22px阅读设置弹层位于视口内；标题与设置无横向越界。",
    "search-body.png": "正文搜索定位5.5小节，查询和结果文字清楚。",
    "lab-desktop-top.png": "实验标题、下载与命令入口层级清楚。",
    "lab-mobile-top.png": "390宽标题自然换行；正文及行内路径换行，无页面越界。",
    "lab-mobile-command.png": "命令在局部横向滚动区内，正文继续正常换行；不是截短命令的替代。",
    "material-390-light.png": "浅色材料表滚到最后两列，计数右对齐；同流停止结论和SHA折行清楚。",
    "generation-390-window.png": "第32步、末步禁用及输入位置/编号格可辨，焦点框可见。",
    "generation-390-full-output.png": "32字节四列，错误字节2有边框和文字，完整输出与单步区分清楚。",
    "material-320-dark.png": "320暗色表格最后列可见，同流停止结论、折叠块与清单折行可读。",
    "generation-320-window.png": "320暗色输入格四列，滑块焦点和末步状态可见；截图窗口下方需正常纵向滚动。",
    "generation-320-full-output.png": "320暗色完整输出四列，错误边框和UTF-8失败标题对比清楚。",
    "generation-320-identities.png": "错误说明、完整输出与检查点SHA均可折行，身份区不撑宽页面。",
    "clean-material-author.png": "完整组件无固定导航覆盖；30原件、22/16、6副本、四套计数和两精确组均可读。",
    "clean-material-public.png": "完整组件无固定导航覆盖；22000原件、15902/4098/2000、零副本与停止范围清楚。",
    "clean-generation-retain-empty-1.png": "完整组件无导航覆盖；BOS起始、两概率、八列完整输出、首次错误8与复位可读。",
    "clean-generation-retain-rain-13.png": "完整组件无导航覆盖；25输入、ID133/85、两概率和完整hex清楚。",
    "clean-generation-dedup-rain-13.png": "完整组件无导航覆盖；ID3/03与retain差异可对照，未清理控制字节。",
    "clean-generation-retain-long-note-1.png": "完整组件无导航覆盖；75字节提示、初始裁44、32输入、完整输出区分清楚。",
    "clean-generation-dedup-long-note-32.png": "完整组件无导航覆盖；第32步裁75、ID36、末步按钮及32字节输出清楚。",
}
images = sorted(p.name for p in (ROOT / QA).glob("*.png"))
assert images == sorted(observations) and len(images) == 27
json_new(BASE + "visual-review.json", {
    "method": "assistant actually viewed every listed image with view_image; author visual review, not independent review",
    "passed": True,
    "capture_note": "Initial seven component captures included the fixed site navigation; all retained. Seven clean retakes used a taller viewport and visible bounding boxes; no product CSS or data changed after build.",
    "images": [{**identity(QA + name), "observation": observations[name]} for name in images],
})

marker = "下方保留历史迁移记录。".encode()
tail = raw("HANDOFF.md").split(marker, 1)[1]
assert len(tail) == 12558 and sha(tail) == "1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2"
write_new(NOTE, f"""# 1707与Lab121正式接入验收

2026-10-20，父{PARENT}，Goal active。此记录只确认本批正式页、保存证据互动与读者包接入；不是整书验收或新的独立审阅。既有1503—1514授权不扩大成新的代理任务。

## 正文与来源

正式1707八节36正文小节、48公式（10显示）、六题六来源，两个组件另产生两个h3。正文35418B，SHA `{static['checked'][0]['sha256']}`；原候选35476B及其SHA保持，静态检查逆向移除新增组件/related/草稿状态差异后与候选正文相同。Lab121七节六个PowerShell命令块，12600B，SHA `{static['checked'][1]['sha256']}`，7d3ed3已完整作者读回。

课程/实验目录、README、1706、困惑度、训练恢复与Pythia家族/带读互链更新；目录267页=260内容+7导航。Pythia只读元数据以核互链，不增加论文或Datawhale全文阅读信用。frontend-design和playwright技能用于既有书籍风格与真实浏览器检查，未改框架、品牌、字体或部署方式。

## 两项证据互动

材料组件对照原创30原件、retain22/dedup16、六副本、验证/test各4，以及公开22000原件、训练15902/验证4098/确认2000、精确副本0与两条流相同。公开效果研究停止是原协议结论，不显示虚构收益。

生成组件回看两条件各四个固定提示的原32步轨迹，显示实际窗口内编号、裁去历史、所选ID、完整模型概率与屏蔽BOS/PAD后的采样概率。显示保留八位小数，折叠记录保留原精度。完整32字节输出不随所选步改变，UTF-8首次错误只定位首错，不把其余字节判为合法，不删除控制字节或用替换字符冒充原文字。

首次导出25项来源，之后补公开准备摘要形成26项，first-ui-data与两版provenance全部保存；断言除sources以外所有数据相同。最终UI197329B/SHA `{provenance['ui']['sha256']}`。七项Node检查覆盖真实来源SHA、材料值、字节/错误、全部256步投影、非法控制、实例隔离及特殊编号。ac76c7完整作者回读组件源。

## 实际运行

0262bb严格KaTeX48、正文保持、元数据与下载检查通过。108220七个新增Node检查通过；完整npm test实际215通过，0失败/取消/跳过。1a03b3启动、85a0ef确认生产构建终止，外部计时275.94855秒；构建输入SHA仍相同。构建保留大于500kB的chunk提示，未宣称全站性能已验收。

原创包4445413B，SHA `{package['archive_sha256']}`，239成员；包含原创资料、代码、真实工程结果、保留失败版本和许可，排除上游全文/公开派生语料、依赖、虚拟环境。ff4d2e在仓库外新目录解压，全部成员核对，实际-I准备、-I独立重建、既有retain检查点四提示生成三条CLI退出0。15准备文件与10生成文件逐字节吻合旧参考，旧参考未改，临时目录已验证清理。这里确实做了四样例包内推理验证，没有重新训练、22k公开转换或全八样例矩阵。

真实生产预览4196与指定Playwright CLI会话，初始DOM快照先观察后操作。12阶段全部通过，详见output/playwright/smalllm1707-formal/*.json。两个材料状态、八样例全部256步、重置/边界/身份、六答案、22px阅读设置、6000位置书签与收藏/书库、搜索标题/无结果/正文锚点及过滤、1706顺序导航、Lab目录/返回、Pythia两个专题往返均检查。六项下载实际HTTP200且字节/SHA一致。

390浅色与320暗色检查两材料与八样例的1/16/32步，共48个生成状态；表末列、原记录和宽公式可键盘滚动，无文档或组件越界。57项surface检查中10处文字对比最小{min(contrasts):.6f}。27截图全部实际查看，早期七组件图带固定导航覆盖属于截图问题；保留原图，另以高视口重拍七张，未改产品源码。visual-review.json逐图给出观察和SHA。

6e41f0最终诊断0 JS错误/0控制台消息/0失败请求/0坏响应，字体loaded。历史批次Inter预加载提示仍留待全站性能审校，本轮零提示不代表已修根因。acfd22专用浏览器关闭；bf360d预览Ctrl+C终止（退出1是主动终止），f459a9核4196无监听且浏览器PID20992不再存在。无待poll。

## 下一步与边界

直接1708“改进一种能力，同时检查代价”：固定基座与可判任务，由问题选择必要的SFT/参数高效适配/可验证奖励比较，检查旧能力、拒答、资源与多seed，给完整CPU至多GPU方案。先调查与冻结问题/证据，再实现，不能只交调用脚本。不重做1707或重复旧CPU/公开语料/生成矩阵。

全目标仍active，1708—1710、家族、原文/Datawhale与整书最终验收、完整公开均保留。真实Gloo失败与CUDA尚无实跑证据的边界沿用，不虚构通信通过，不强制购卡。本轮无新代理、依赖、预训练权重、优化器更新、GPU或云费用，网站未公开。B完整听核沿用用户确认，短窗/词时间/TTS再分项收束。持续私有commit/push，首LF前缀、历史12558B、课程前缀/日志追加与旧1607保持。
""")


def prepend(path, text):
    b = raw(path)
    i = b.index(b"\n") + 1
    (ROOT / path).write_bytes(b[:i] + b"\n" + text.encode() + b[i:])


prepend("HANDOFF.md", """> **最新续作定位（1707与Lab121正式接入）**：2026-10-20，Goal active，父e5f65fbb。八节36正文小节/48公式10显示/六题六来源、两保存证据互动与Lab121七节六命令、239成员原创包已完成本批验收，正式260内容+7导航。见research/reading/small-lm-project-formal-v1.md及formal-acceptance-v1.json。
>
> **实际检查**：新增七Node检查、全站215测试、生产构建275.95秒通过；仓库外包三CLI、15准备/10生成文件字节一致，实际四样例推理无优化。浏览器两材料、八样例256步、阅读/书签/收藏/搜索/互链/六下载、390浅色与320暗色48生成状态通过；27图实看，早期导航截图覆盖保留并七张重拍。构建后产品源码未改。
>
> **直接下一步1708**：固定基座和可判任务，按问题选必要SFT/参数高效适配/可验证奖励比较；旧能力、拒答、资源、多seed与完整CPU至多GPU项目设计。不要重做1707、CPU36步、22k公开转换或八生成矩阵；真实Gloo失败/未实跑CUDA仍如实保留，不强制购卡。1708—1710/家族/原文/Datawhale/整书完整公开范围保持。
>
> **诊断与运行**：本批0JS错误/控制台消息/失败请求/坏响应，字体loaded；历史Inter预加载与大chunk仍待全站性能审校，不称已修。专用浏览器及4196预览已关，无待poll。无新全文阅读信用/代理/依赖/权重/优化训练/GPU/云费/公开站。B完整听核沿用，短窗/词时间/TTS另核。持续私有同步，首LF/历史12558B/课程前缀/日志追加/旧1607保持。
>

""")
prepend("research/curriculum-independent-research.md", """> **1707正式接入进展**：2026-10-20，父e5f65fbb。八节六题两证据互动、Lab121七节/六命令及239成员包完成本批验收；215测试、生产构建、仓库外三CLI、浏览器256步与48手机状态/六下载通过，27图实看，正式260+7。见reading/small-lm-project-formal-v1.md。直接1708固定基座的能力改进与代价检查完整项目；其余整书范围保持。

""")
with (ROOT / "research/implementation-log.md").open("ab") as f:
    f.write("""
## 2026-10-20 — 1707与Lab121正式页、证据互动和读者包验收

父e5f65fbb，Goal active。材料与生成互动只回看原证据，两集合实际计数/公开研究停止、八份原字节/全部256步输入和两概率、UTF-8首次错误均保留。来源由25项补到26，旧导出与两版provenance保留、显示数据不变。正式课程35418B、8/36节、48公式10显示、六题六来源，Lab12600B七节六命令，目录260+7；Pythia只metadata互链，不新增全文信用。

0262bb严格静态通过，108220七新增Node检查通过；85a0ef全站215测试及生产构建终止通过（275.94855秒）。ff4d2e仓库外239成员包逐字节核验、三CLI退出0，15准备/10生成文件与参考一致，实际四提示推理无优化，临时目录清理。材料/两生成/reading/search/navigation/downloads/connections/surface/desktop-visual等12阶段浏览器通过，256步原记录、390浅色与320暗色48生成状态、表/公式键盘滚动、六下载HTTP/SHA与互链正常。27图实看；七早期组件截图带固定导航覆盖，原图保留及七clean重拍，未改构建后产品文件。

6e41f0最终0JS/控制台/失败请求/坏响应，字体loaded；大chunk提示保留，历史Inter根因未修。acfd22/bf360d关专用浏览器和4196预览，f459a9确认无监听/PID。ac76c7完整组件作者回读；无新的独立审阅、论文/Datawhale全文信用、代理/依赖/预训练权重/优化器更新/GPU/云费/公开站。直接1708固定基座/可判任务/能力改进代价完整项目，不重跑1707旧矩阵；全目标/公开门槛、B听核分项边界、历史/前缀/追加及旧1607保持，持续私有commit/push。
""".encode())
assert raw("HANDOFF.md").split(marker, 1)[1] == tail
for path in ["HANDOFF.md", "research/curriculum-independent-research.md"]:
    old = git("show", PARENT + ":" + path)
    assert raw(path).endswith(old[old.index(b"\n") + 1:])
assert raw("research/implementation-log.md").startswith(git("show", PARENT + ":research/implementation-log.md"))
paths = set()
for args in [("diff", "--name-only", "-z"), ("ls-files", "--others", "--exclude-standard", "-z")]:
    paths.update(p for p in git(*args).decode().split("\0") if p)
allowed_exact = {
    "HANDOFF.md", "README.md", "docs/.vitepress/theme/index.js",
    "docs/.vitepress/theme/data/catalog.json",
    "docs/.vitepress/theme/components/SmallLmProjectLab.vue",
    "docs/.vitepress/theme/data/small-lm-project-examples.json",
    "docs/.vitepress/theme/utils/small-lm-project.mjs",
    "docs/zh-cn/course/05-text-language/perplexity.md",
    "docs/zh-cn/course/12-training-systems/training-plan-and-recovery.md",
    "docs/zh-cn/course/17-independent-research/linking-results-runs-and-resources.md",
    "docs/zh-cn/course/17-independent-research/small-language-model-project.md",
    "docs/zh-cn/course/index.md", "docs/zh-cn/labs/index.md",
    "docs/zh-cn/labs/small-lm-project.md", "docs/zh-cn/models/pythia.md",
    "docs/zh-cn/papers/pythia.md", "tests/small-lm-project.test.mjs",
}
assert all(p in allowed_exact or p.startswith(("research/", QA, "docs/public/labs/121-small-lm-project/")) for p in paths)
assert all("1607" not in p and "__pycache__" not in p and ".references" not in p for p in paths)
json_new(DEST, {
    "parent": PARENT, "scope": "1707/Lab121 formal-site batch acceptance, not whole-book completion",
    "goal_status": "active", "formal_content": 260, "navigation": 7,
    "static": static, "unit_tests": 215, "new_unit_tests": 7, "build": build,
    "package": package, "browser": browser, "visual_review": BASE + "visual-review.json",
    "screenshots_actually_viewed": 27, "mobile_generation_states": 48,
    "source_identities": 26, "minimum_measured_text_contrast": min(contrasts),
    "diagnostic_counts": {"errors": 0, "console": 0, "failedRequests": 0, "badResponses": 0},
    "new_optimizer_updates": 0, "reader_package_inference_samples": 4,
    "public_effect_estimated": False, "runtime_closed": closed,
    "retained_limitations": ["Large chunk warning", "Historical Inter preload issue unresolved",
                             "No CUDA or successful real DDP run", "Author review, no new independent review"],
    "history_suffix_bytes": len(tail), "history_suffix_sha256": sha(tail),
    "files": [identity(p) for p in sorted(paths)],
})
print(json.dumps({"files_before_receipt": len(paths), "tests": 215, "browser_phases": 12,
                  "screenshots": 27, "formal_content": 260, "goal": "active"}))
