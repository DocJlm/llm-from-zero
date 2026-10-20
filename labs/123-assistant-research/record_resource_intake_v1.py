"""Preserve maintenance history and bind the resource/report/chapter-draft batch."""
import subprocess
from common_v1 import LAB, ROOT, canonical, identity, new_output, read, require, sha, verify_manifest, write


def record():
    output = new_output(LAB / "results/resource-maintenance-v1")
    paths = [ROOT/"HANDOFF.md", ROOT/"research/curriculum-independent-research.md", ROOT/"research/implementation-log.md", LAB/"README.md"]
    before = {p:p.read_bytes() for p in paths}
    for p,raw in before.items():
        (output/(p.name+".before")).write_bytes(raw)
    marker="下方保留历史迁移记录。".encode()
    history=before[paths[0]].split(marker,1)[1]
    require(len(history)==12558 and sha(history)=="1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2","history identity")
    handoff="""
> **最新续作定位（1709指南/综合报告/八节制作稿）**：2026-10-21，Goal active，父3a978239。完整RESOURCE-GUIDE-V1.md和RESEARCH-REPORT-V1.md已写，八节六答案制作稿在research/assistant-research-resource-intake-v1/candidate-first-draft.md，尚未接正式站。见reading/assistant-research-resource-intake-v1.md及assistant-research-resource-acceptance-v1.json。正式仍262+7。
>
> **直接下一步**：将1709制作稿做成docs/zh-cn课程页与Lab123页，接两个以真实选择/状态记录驱动的互动，准备可迁移读者包及来源/许可，再必要Node/构建/仓库外CLI/桌面手机浏览器验收。当前执行仍plan-v4，936科学条件/旧结果不改。只为具体缺口修执行代码，不重跑原矩阵。然后1710及家族/原文/Datawhale/全书公开继续。
>
> **本批实际证据**：resource-design-v1因metadata误取bytes在Torch导入前失败，原源/错误留存；v2固定Torch2.9.1+cpu/Transformers4.57.3只构造meta，729唯一参数张量合2208985600（语言1543714304、视觉665271296），共享lm_head/嵌入同参数。独立无Torch算式audit通过；FP32/BF16元素8835942400/4417971200B，1390位置KV79708160/39854080B，均非RAM/VRAM实测。0预训练权重/模型前向/分词/ASR/训练/GPU。
>
> **切分与验证范围**：参数覆盖/共享头同卡核过的双卡map在resource-design-audit-v1/proposed-shard-map.json，两卡1085836288/1123149312参数；仍设计，无dispatch/buffer/通信/生成实测，不进入936主轨。64d1dd站点同Markdown/KaTeX引擎、链接/前置ID及八节六答案静态检查通过（11+1公式），无build/browser/移动端验收，无待poll。
>
> **边界与来源**：四官方版本文档指定段读取；880780B HTML存ignored.references/assistant-resource-docs-v1，manifest有URL/SHA，不计论文/Datawhale全文。指南明确全局吞吐窗、prepare/save独立采样、加载前显存峰值与TF32冻结仍未实现/实测，给完整测量规范，旧字段不补造。无依赖/权重下载、代理、云费、公开站；B听核沿用，TTS/词时间与Inter大chunk总审保留。历史首LF/12558B固定SHA/课程前置/日志追加保持，持续私有同步。
>

""".encode()
    first,rest=before[paths[0]].split(b"\n",1)
    paths[0].write_bytes(first+b"\n"+handoff+rest)
    curriculum="""
> **1709完整指南与制作稿**：2026-10-21，父3a978239。资源指南/综合报告及八节六答案制作稿完成；meta参数2208985600与独立闭式算式一致，双卡提案仅参数覆盖/共享绑定通过，无实际模型。64d1dd静态Markdown/KaTeX/链接/前置ID通过，正式仍262+7。见reading/assistant-research-resource-intake-v1.md。直接课程/实验正式页、两个真实证据互动、可迁移读者包和站点验收，再其余全目标；现有plan-v4和所有原矩阵保留。

""".encode()
    first,rest=before[paths[1]].split(b"\n",1)
    paths[1].write_bytes(first+b"\n"+curriculum+rest)
    log="""
## 2026-10-21 — 1709完整资源指南、综合报告与八节六答案制作稿

父3a978239，Goal active。先核clean/head/HANDOFF和研究冻结/实际结果，再读四官方版本文档指定meta/CUDA内存/TF32/device-map/cache段；9459d5四HTML880780B入ignored.references，URL/status/SHA入manifest，不计论文或Datawhale全文。原固定Qwen代码构造/共享/缓存与旧adapter生成段指定范围复读，截断处不冒充全文。

0a6ffe首次资源脚本metadata误取bytes，在Torch导入前KeyError；失败源与错误保留resource-design-v1。9483eb/5bfeb7修后v2只meta构造，729唯一张量/2208985600参数，语言1543714304、视觉665271296，lm_head共享嵌入。4/2字节算式8835942400/4417971200B，后者与固定checkpoint索引一致；无真实权重或forward，64.794秒含导入/结构/计数，非推理速度。49607d独立无Torch公式audit0，KV/score数组/源码SHA核回；两卡参数覆盖和共享绑定提案1085836288/1123149312，未实现dispatch/模型切分运行。

RESOURCE-GUIDE-V1八节覆盖CPU机制/完整CPU模型/单GPUFP32BF16/2与4完整副本/单模型切分，固定条件/运行命令/参数KV算式/完整测量规范/失败恢复/资料迁移。RESEARCH-REPORT-V1整合真实材料、14/18与16/18/32/36局部反例、预处理/状态/进程机制、资源与所有失败，模型质量空缺如实保留。1709八节六题完整答案稿存research/assistant-research-resource-intake-v1/candidate-first-draft.md，未接正式站。64d1dd同站Markdown/KaTeX（指南11、稿1）、链接/前置ID、八节六答案静态通过；269目录项仍262+7。

本批0新分词/权重/模型forward/ASR/训练/GPU、无依赖安装/代理/云费/公开部署，无build/browser，原60processor/状态/检索/模型矩阵不重跑。原plan-v4执行源与936条件不改。下一步正式课程/Lab页、真实选择与状态互动、可迁移读者包与来源许可、必要站点/仓库外CLI/桌面移动端验收，再1710及其余全目标。B听核不重问，发布前TTS/词窗与Inter大chunk保留。首LF/历史/课程前置/日志追加核后私有commit/push，Goal active。
""".encode()
    paths[2].write_bytes(before[paths[2]]+log.rstrip(b"\n")+b"\n")
    old="制作仍在进行：下一阶段完成CPU至多GPU完整指南、资源测量边界、综合报告、完整1709、互动与读者包。当前后端仅支持Windows；尚无全机GPU排他锁/统一吞吐窗，准备与保存未独立CPU/内存采样。正式网站尚未新增本章。".encode()
    new="完整[CPU至多GPU资源指南](RESOURCE-GUIDE-V1.md)和[综合研究报告](RESEARCH-REPORT-V1.md)已完成。固定meta结构2208985600参数与独立闭式算式核回；双卡提案核了参数覆盖/共享绑定，尚无实际切分模型运行。[1709八节六答案制作稿](../../research/assistant-research-resource-intake-v1/candidate-first-draft.md)已通过Markdown/KaTeX与链接/前置静态检查，等待正式课程/实验页、互动和读者包接入。\n\n当前后端仅支持Windows；尚无全机GPU排他锁/统一吞吐窗，准备与保存未独立CPU/内存采样。指南明确后续测量规范，未填造模型性能。正式网站尚未新增本章，当前执行仍research-plan-v4，旧源与原运行保留。".encode()
    require(before[paths[3]].count(old)==1,"README target")
    paths[3].write_bytes(before[paths[3]].replace(old,new))
    require(paths[0].read_bytes().split(marker,1)[1]==history,"history changed")
    require(paths[0].read_bytes().split(b"\n",1)[0]==before[paths[0]].split(b"\n",1)[0],"first LF")
    require(paths[1].read_bytes().endswith(before[paths[1]].split(b"\n",1)[1]),"curriculum suffix")
    require(paths[2].read_bytes().startswith(before[paths[2]]),"append log")
    invariants=dict(history_bytes=12558,history_sha256=sha(history),first_LF_prepend=True,curriculum_prepend=True,log_append=True,
                    before=[dict(path=p.relative_to(ROOT).as_posix(),bytes=len(raw),sha256=sha(raw)) for p,raw in before.items()])
    write(output/"invariants.json",invariants)
    from batch_common_v1 import load_plan
    plan=load_plan(LAB/"research-plan-v4/plan.json")
    for folder in ("resource-design-v1","resource-design-v2","resource-design-audit-v1"):
        verify_manifest(LAB/"results"/folder)
    static=read(ROOT/"research/assistant-research-resource-draft-static-v1/report.json")
    require(static["passed"] and static["formal_catalog_pages"]==269,"draft static")
    changed={p for p in subprocess.check_output(["git","diff","--name-only","-z"],cwd=ROOT).decode().split("\0") if p}
    require(changed=={p.relative_to(ROOT).as_posix() for p in paths},"unintended old file change")
    fresh={p for p in subprocess.check_output(["git","ls-files","--others","--exclude-standard","-z"],cwd=ROOT).decode().split("\0") if p}
    allowed=("labs/123-assistant-research/","research/assistant-research-resource-","research/check-assistant-resource-",
             "research/reading/assistant-research-resource-","research/manifests/assistant-resource-docs-")
    require(all(p.startswith(allowed) for p in fresh),"unexpected new scope")
    payload=sorted(changed|fresh)
    receipt=dict(schema="assistant-research-resource-acceptance-v1",date="2026-10-21",goal_status="active",
                 parent_commit=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),
                 stage_status="progress: full resource guide, integrated report and eight-section chapter draft; formal chapter pending",
                 formal_content_pages=262,navigation_pages=7,draft_sections=8,complete_answers=6,
                 current_execution_plan_sha256=plan["plan_sha256"],execution_sources_unchanged=True,
                 meta_parameter_tensors=729,unique_parameters=2208985600,meta_constructions=1,
                 pretrained_weights_loaded=False,model_forward_calls=0,new_tokenization_calls=0,ASR_calls=0,training_updates=0,GPU_operations=0,
                 failed_pre_meta_probe="results/resource-design-v1",arithmetic_audit=identity(LAB/"results/resource-design-audit-v1/report.json"),
                 primary_docs=identity(ROOT/"research/manifests/assistant-resource-docs-v1.json"),html_upstream_bytes=880780,
                 new_full_paper_or_Datawhale_credit=False,source_snapshots_committed=False,
                 static_check=identity(ROOT/"research/assistant-research-resource-draft-static-v1/report.json"),
                 production_build=False,browser_visual_check=False,no_publication=True,invariants=invariants,
                 next="formal1709 course/lab, two evidence-backed interactions, portable reader package with licenses, necessary site/CLI/browser acceptance; remaining full goal continues",
                 files=[identity(ROOT/p) for p in payload])
    write(ROOT/"research/assistant-research-resource-acceptance-v1.json",receipt)
    print(canonical(dict(files=len(payload),bytes=sum(x["bytes"] for x in receipt["files"]),history_sha256=sha(history),goal_status="active")).decode())


if __name__=="__main__":
    record()
