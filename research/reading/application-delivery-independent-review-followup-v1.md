# Lab96 / 1514 独立复核补记 v1

日期：2026-10-06。结论：**原报告4项问题在本次源码及内存定点检查范围内均已修复，未确认新增P1/P2/P3问题；v7构建产物及46成员身份已独立核对，安装浏览器仅采用installed-v1的局部证据，installed-v2完成证据待补。** 这是修复复核，不是新版完整发行验收、模型验证或整书验收。

本轮唯一写入文件为本报告；原 `research/reading/application-delivery-independent-review.md` 保持原字节。没有修改正文、应用代码、作者检查器、冻结输入或旧结果，没有运行旧矩阵、模型、分词器、GPU、付费API、应用HTTP服务或浏览器，也没有commit/push/公开/部署或再派代理。

## 1. 对象身份与实际阅读范围

| 对象 | 本轮采用身份 |
|---|---|
| `labs/96-assistant-delivery/ui/src/StudyAssistant.vue` | 24014 B，307行，SHA-256 `558acbc0a899bf6693bf3907f4889aac85db53b90f805a5bcf9cd0b6e8b9692d` |
| `labs/96-assistant-delivery/src/llm_study_assistant/cli.py` | 12678 B，258行，SHA-256 `1bfb5bf836c88d619244e0e50fc448af19b64e3bd692daa654f483170bf2fabd` |
| `labs/96-assistant-delivery/ui/src/client.js` | 3003 B，39行，SHA-256 `356cc48dcd5dcf3108eb7c202b9428c15a92c31dc9f19a9abe24502abd23b29d` |
| 原独立报告 | 36098 B，SHA-256 `692e2a5b6914f144e5195faf82003652f8670a81caa0406f007ffba458f4a57f` |
| 正式1514正文 | 64323 B，SHA-256 `d237e0519138a1c9ccabf4652e6f06ecc8b81830832b98bcfccbcdd594199a56`；与首次审阅相同，本轮只核身份，不重复记八节六题通读 |

实际阅读：根AGENTS.md全文；StudyAssistant.vue按1–250、251–307分段全文；client.js 1–39全文；cli.py 208–257及与v6包内版本的完整差异。首次报告已完成的15模块全文阅读不重复计数。本轮按v6 wheel成员逐字节比较当前15个运行模块，仅cli.py变化；这个比较不是其余模块重新通读或重新运行。

复核期间发生CRLF→LF变化：首次读取的UI为24321 B / `96e90268a4962137637a3dfc58b449f7118c645b387369c399e7d5a35fb6aac2`，CLI为12936 B / `236e43b1f2fc7c4303bfca30f9b5c653336defa44e66e60e9457f7cd389bcbb3`。实际程序核对证实两者与上表采用版本仅换行编码不同。下面独立检查直接绑定上表LF字节，未用不同原始SHA假称字节相同。

作者补充检查器实际全文读取：`research/verify-application-review-ui.mjs` 1–83（6171 B，SHA `9f892ca8573d8c5acf9aa13a04f6df6d266c2c5bcbdbcbc09cfd99981a9310f5`）；`research/verify-application-review-cli.py` 1–32（2035 B，SHA `ae4802ecf2323cfd46ee990a192375bb3b0731cbb6fa4a8a51657ca6c2903666`）。未执行它们，避免向其它路径写结果。定位过程中另发现同前缀cleanup/inputs helper实际属于Lab94/95；未据其内容作本报告结论，不将截断输出计为已完成审阅。

作者结果全文读取：`research/application-review-fixes-v1/before/lab96-ui/report.json`、`before/lab96-cli/helper-error.json`、`after/lab96-ui/report.json`、`after/lab96-cli/report.json`。使用的旧实际输入限定为Lab96的`results/installed-browser-v2/UI-cancelled.json`中supported和cancelled的AttemptView、`after-revoke.json`中的redacted AttemptView、`results/distribution-v5/reader-results.json`中original_view及保存关联、`results/network-http-final/N38-raw.json`中的generation_response。没有通读其余旧转录、重复正文、actions或截图。

## 2. 原4项问题的复核判断

### 原P2-01：旧草稿撤下、保存身份绑定及迟到响应

**源码修复成立。** `StudyAssistant.vue:93–97`先递增selectionVersion，再清空view及编辑器后读取；`:20–22`同时核attempt_id、task_id、completed、draft和current；`:169`在实际保存入口再次核saveable，不能仅靠按钮隐藏。`:75–82`将迟到读取绑定到发起时的selectionVersion、task和选择ID；`:61–64`对历史分页也做版本检查。

独立验证了：B读取失败后view=null、saveable=false；直接调用saveNote也不发POST；人工放入异task或异attempt视图不能保存；A→B→A第二次读取失败后，最早的A响应迟到不能把旧A恢复；旧A第二页事件迟到不能覆盖B；同task重新选择后，旧历史页不能覆盖新历史及游标；断连后迟到attempt不恢复正文。这里验证的是原函数的状态转移，未声称真实浏览器渲染已经完成。

### 原P2-02：跨任务笔记编辑及未知请求恢复

**源码修复成立。** `StudyAssistant.vue:190–198`依次调用chooseTask、note source、chooseAttempt，最后才设置targetNote/title/annotation；`:85–91`清旧query/mode/topK、history/historyCursor、view、raw和编辑器。任一读取失败均不会把旧A或半途取得的B编辑对象留作可保存结果。

新增pendingAsks为任务键的会话内Map：`:141–146`拒绝覆盖当前未知请求、保存其完整请求对象并检查重取的task；`:148`仅在得到accepted返回后删除本任务待确认项。独立检查中A、B分别出现受控未知响应；A重填问题后再次调用ask未产生第二个A POST；切到B不显示A的pending；回A后以**相同request_id、问题、mode、top_k和collections**重取，B的原请求仍保留。测试使用递增的不同ID，未依赖作者helper的固定`request-new`来证明跨任务隔离。

断连清空Map是当前会话语义（`:42`），本修复不是跨刷新持久化的请求恢复系统。未据此增加持久化保证。

### 原P2-03：CLI审核及保存状态

**源码修复成立。** `cli.py:221–222`使用存在时的review.overall，否则退回initial_review_state；`:228`改成查询原回执/笔记的中性提示，不再根据有draft就断言尚未保存。

独立调用AST提取的实际display函数：实际supported视图显示supported；实际已保存、review=null的摘录显示not_applicable；cancelled无草稿和redacted无草稿均不打印草稿/保存提示。还以明确构造的unsupported、partial、unknown、not_applicable审核变体核字段选择；JSON模式完整往返相等。没有改原笔记的saved_review_state，没有新增保存、数据库或模型操作。

### 原P3-01：BOM原件复制

**源码修复成立。** `StudyAssistant.vue:215`增加ignoreBOM:true，`:301`在首码点FEFF时提示其存在与保留；`:219`仅在clipboard promise成功后写复制成功提示。

独立执行showRaw及copyRaw，以已有N38真实580 B原件为输入、显式内存clipboard为接收端：复制后仍580 B，SHA仍为 `110998386eca41042cc44701b2c36c4045500f1a5cf019e6ea8a76a2b9dfbc33`，首码点FEFF。坏UTF-8另以审阅者构造的`fffe`验证Base64路径；redacted/null原件清空原件和文本；clipboard拒绝时保留580 B原文、出现clipboard_denied错误且没有成功提示。

这证明传给writeText的字符串在UTF-8往返中保持字节，不扩大成所有操作系统剪贴板/粘贴目标均不转换字符的保证。新版安装浏览器的实际复制验证仍待。

## 3. 本次独立检查：26项均通过

所有新检查在内存中运行、输出到工具stdout；没有新建脚本文件或结果目录。它们不是旧112/120矩阵的新覆盖，也不能与作者4+2项重复累计成产品验收位置。

| 检查组 | 用例与实际观察 |
|---|---|
| UI 1 | failed_selection_save_guard：B读取失败，view=null、不可保存，主动调用saveNote后无POST |
| UI 2 | mismatched_task_and_attempt_guards：异任务/异尝试均不可保存，传输调用0 |
| UI 3 | late_A_after_A_B_A_failure：旧A迟到后仍view=null、不可保存 |
| UI 4 | late_paginated_attempt：旧A第二页迟到，当前仍B |
| UI 5 | late_same_task_history：旧同任务历史页迟到，新历史保留、cursor=null |
| UI 6 | cross_task_note_edit_success：B的历史/来源/编辑对象一致，query空、extract、topK=3，revision4保留 |
| UI 7–9 | edit_failure_history/source/detail：三个读取位置分别抛错，view/target均null、title/annotation空、不可保存；各错误分类保留 |
| UI 10 | pending_requests_two_tasks_exact_retry：实际替身收到A(request-1)、B(request-2)、原样A(request-1)三次POST；修改A输入不新增POST，确认A后B仍待确认 |
| UI 11 | actual_BOM_show_and_copy：580 B与原SHA完全相同 |
| UI 12 | invalid_UTF8_Base64_and_redacted_clear：复制`//4=`，随后null结果清空原件及文本 |
| UI 13 | clipboard_denied_no_success_message：错误可见，复制成功提示为空，原字节保留 |
| UI 14 | disconnect_late_attempt_suppressed：断连后旧响应不能恢复view |
| CLI 1–4 | 实际supported、已保存review=null、cancelled无草稿、redacted无草稿四份视图输出均正确，输入对象不被修改 |
| CLI 5–8 | 明确构造四种最新审核状态，均按当前状态显示 |
| CLI 9 | --json对应display模式解析回原对象，完全相等 |
| client 1 | 实际createClient遇旧成功响应在断连后返回connection_changed，不交付旧内容 |
| client 2 | 旧401在令牌变更后返回connection_changed，而非unauthorized，不会据旧令牌错误使新连接失效 |
| client 3 | 当前令牌下的queue_full错误及correlation原样保留 |

UI与client使用不同的显式替身：UI层直接替身api观察状态；client层保留真实createClient、以fetch替身返回有限响应检查连接边界。没有将HTTP替身、clipboard替身叫作真实传输或真实剪贴板。CLI四种附加verdict是构造变体，只有前四份实际视图来自旧运行记录。

## 4. 作者检查证据的独立判读

作者UI before报告的4项均失败，能对应旧问题；after报告4项均通过，涵盖失败选择、A→B→A迟到、跨任务编辑/pending恢复及BOM往返。after记录的UI SHA是`4cb5e5a58373d9a3c1268581504ad26102fd87f3753411bf409aa069c120bce2`，与本轮当前原始SHA不同，故只作为作者当时版本的历史证据；本轮14项UI检查单独绑定当前558acbc0版本。

作者CLI before/helper-error说明是检查器在display前对review:null调用.get的错误，不是应用CLI失败；不能写成应用“修复前2失败”。作者after的2项确实分别检查supported和已保存摘录。其236e43b1源码SHA与本轮1bfb5bf8已核仅CRLF/LF区别；本轮9项CLI检查仍直接执行当前LF源码提取的函数，而非借用作者结果。

作者检查器限于函数/状态与旧证据，不启动模型，这是合适的限定范围。原件、模型质量、安装和浏览器不能通过这些helper一并宣布通过。

## 5. 实际命令、方法与结果留存

阅读命令为PowerShell `Get-Content -LiteralPath ... -Encoding UTF8`配行号分段。比较使用Python标准库zipfile/tarfile/difflib读取v6归档，不在磁盘解包。所有Python检查使用`python -X utf8 -B -`，不会生成pyc；JavaScript检查使用`node --input-type=commonjs`接收PowerShell单引号here-string。没有执行任何作者helper的main，因此未写它们预设的输出目录。

### UI检查命令主体及独立控制

实际执行的加载/替身主体如下，后续依次调用本报告第3节的14个场景；业务函数体均取自当前源文件，未重新实现chooseTask/chooseAttempt/ask/saveNote/editNote/readAttempt/showRaw/copyRaw。

```javascript
const fs=require('node:fs'),vm=require('node:vm'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const path='labs/96-assistant-delivery/ui/src/StudyAssistant.vue';
const raw=fs.readFileSync(path);
const source=raw.toString('utf8').split('<script setup>')[1].split('</script>')[0].replace(/^import .*$/mg,'');
const checks=[];const fail=code=>Object.assign(Error(code),{code});
const v=(id,task='task-a',extra={})=>({attempt:{attempt_id:id,task_id:task,status:'completed'},draft:{draft_id:'draft-'+id,origin:'extract',answer:{claims:[]}},visibility:'current',events:[],events_complete:true,...extra});
function env(handler,clipFail=false){
 const calls=[],copied=[];let serial=0;
 const ctx=vm.createContext({ref:value=>({value}),computed:fn=>({get value(){return fn()}}),onBeforeUnmount:()=>{},
  createClient:()=>async (url,body)=>{calls.push({url,body:body===undefined?null:structuredClone(body)});return handler(url,body)},
  makeId:p=>p+'-'+(++serial),requestObject:(kind,fields)=>({schema_version:'lab96.v1',kind,...fields}),
  statusLabels:{},reviewLabels:{},TextEncoder,TextDecoder,Uint8Array,atob,setTimeout:()=>0,clearTimeout:()=>{},
  navigator:{clipboard:{writeText:async text=>{if(clipFail)throw fail('clipboard_denied');copied.push(text)}}}});
 vm.runInContext(source,ctx);
 return{ctx,calls,copied,run:x=>vm.runInContext(x,ctx)}
}
async function check(name,fn){
 try{checks.push({name,passed:true,result:await fn()})}
 catch(e){checks.push({name,passed:false,error:String(e)})}
}
```

时序检查使用尚未resolve的Promise明确控制旧响应在新选择之后到达，不用等待时长猜测竞争。场景数据中的task-a/task-b、a/b和受控错误是审阅者构造值，未伪造成运行日志。日志中generate仅是模式字段，替身只记录调用，不连接任何模型。

CLI命令主体实际从`cli.py` AST中选取唯一名为display的FunctionDef，以`{'json':json}`命名空间执行；`contextlib.redirect_stdout(io.StringIO())`取得输出；对旧视图调用前后以排序JSON比较，确认未改输入；JSON模式用`json.loads`精确比较。没有导入Runtime、创建工作库或读取模型。

client命令实际读取`client.js`，只移除顶层export关键字，在vm中保留原createClient；fetch返回手动释放Promise；用`assert.rejects`分别核connection_changed、connection_changed及queue_full/correlation。受控fetch不发网络请求。

以下保留本次stdout原观察；命令均退出0。这里“通过”仅指上述具体断言成立。


### UI检查 stdout（14项）

```json
{
  "source_bytes": 24014,
  "source_sha256": "558acbc0a899bf6693bf3907f4889aac85db53b90f805a5bcf9cd0b6e8b9692d",
  "checks": [
    {
      "name": "failed_selection_save_guard",
      "passed": true,
      "result": {
        "view": null,
        "selected": "b",
        "saveable": false,
        "error": "请先加载当前任务的完整草稿。"
      }
    },
    {
      "name": "mismatched_task_and_attempt_guards",
      "passed": true,
      "result": {
        "write_calls": 0
      }
    },
    {
      "name": "late_A_after_A_B_A_failure",
      "passed": true,
      "result": {
        "displayed": null,
        "saveable": false
      }
    },
    {
      "name": "late_paginated_attempt",
      "passed": true,
      "result": {
        "displayed": "b"
      }
    },
    {
      "name": "late_same_task_history",
      "passed": true,
      "result": {
        "history": "new",
        "cursor": null
      }
    },
    {
      "name": "cross_task_note_edit_success",
      "passed": true,
      "result": {
        "task": "task-b",
        "query": "",
        "mode": "extract",
        "topK": 3,
        "history": [
          {
            "attempt_id": "b"
          }
        ],
        "cursor": null,
        "target": {
          "note_id": "note-b",
          "revision": 4
        },
        "title": "B",
        "saveable": true
      }
    },
    {
      "name": "edit_failure_history",
      "passed": true,
      "result": {
        "view": null,
        "target": null,
        "title": "",
        "annotation": "",
        "saveable": false,
        "error": "controlled_history"
      }
    },
    {
      "name": "edit_failure_source",
      "passed": true,
      "result": {
        "view": null,
        "target": null,
        "title": "",
        "annotation": "",
        "saveable": false,
        "error": "controlled_source"
      }
    },
    {
      "name": "edit_failure_detail",
      "passed": true,
      "result": {
        "view": null,
        "target": null,
        "title": "",
        "annotation": "",
        "saveable": false,
        "error": "controlled_detail"
      }
    },
    {
      "name": "pending_requests_two_tasks_exact_retry",
      "passed": true,
      "result": {
        "posts": [
          {
            "url": "/api/asks",
            "body": {
              "schema_version": "lab96.v1",
              "kind": "ask",
              "request_id": "request-1",
              "task_id": "task-a",
              "query": "original A",
              "collections": [
                "course"
              ],
              "top_k": 5,
              "mode": "generate"
            }
          },
          {
            "url": "/api/asks",
            "body": {
              "schema_version": "lab96.v1",
              "kind": "ask",
              "request_id": "request-2",
              "task_id": "task-b",
              "query": "original B",
              "collections": [
                "course"
              ],
              "top_k": 3,
              "mode": "extract"
            }
          },
          {
            "url": "/api/asks",
            "body": {
              "schema_version": "lab96.v1",
              "kind": "ask",
              "request_id": "request-1",
              "task_id": "task-a",
              "query": "original A",
              "collections": [
                "course"
              ],
              "top_k": 5,
              "mode": "generate"
            }
          }
        ],
        "b_request_preserved": true
      }
    },
    {
      "name": "actual_BOM_show_and_copy",
      "passed": true,
      "result": {
        "bytes": 580,
        "sha256": "110998386eca41042cc44701b2c36c4045500f1a5cf019e6ea8a76a2b9dfbc33"
      }
    },
    {
      "name": "invalid_UTF8_Base64_and_redacted_clear",
      "passed": true,
      "result": {
        "copied_base64": "//4=",
        "redacted_cleared": true
      }
    },
    {
      "name": "clipboard_denied_no_success_message",
      "passed": true,
      "result": {
        "error": "clipboard_denied",
        "raw_bytes": 580
      }
    },
    {
      "name": "disconnect_late_attempt_suppressed",
      "passed": true,
      "result": {
        "displayed": null
      }
    }
  ],
  "passed": true
}
```

### CLI检查 stdout（9项及运行模块差异）

```text
{
  "source_bytes": 12678,
  "source_sha256": "1bfb5bf836c88d619244e0e50fc448af19b64e3bd692daa654f483170bf2fabd",
  "checks": [
    {
      "name": "actual_supported",
      "passed": true,
      "status": "completed",
      "visibility": "current",
      "lines": [
        "草稿：draft-e5c0ba8720354fd88808206ff9275c8d；审核：supported",
        "保存是单独操作；是否已提交，请查询对应操作回执或笔记。"
      ]
    },
    {
      "name": "actual_saved_null_review",
      "passed": true,
      "status": "completed",
      "visibility": "current",
      "lines": [
        "草稿：draft-949a59e88a1b418480acef674867de62；审核：not_applicable",
        "保存是单独操作；是否已提交，请查询对应操作回执或笔记。"
      ]
    },
    {
      "name": "actual_cancelled_no_draft",
      "passed": true,
      "status": "cancelled",
      "visibility": "current",
      "lines": []
    },
    {
      "name": "actual_revoked_no_draft",
      "passed": true,
      "status": "completed",
      "visibility": "redacted",
      "lines": []
    },
    {
      "name": "constructed_current_review_unsupported",
      "passed": true
    },
    {
      "name": "constructed_current_review_partial",
      "passed": true
    },
    {
      "name": "constructed_current_review_unknown",
      "passed": true
    },
    {
      "name": "constructed_current_review_not_applicable",
      "passed": true
    },
    {
      "name": "JSON_output_unchanged",
      "passed": true
    }
  ],
  "passed": true,
  "scope": "AST display only; four actual old views, four explicitly constructed verdict variants, JSON roundtrip; no runtime or model"
}
changed_runtime_modules ['cli.py']
```

### client检查及换行身份核对 stdout（3项）

```text
{
  "source_sha256": "356cc48dcd5dcf3108eb7c202b9428c15a92c31dc9f19a9abe24502abd23b29d",
  "checks": [
    {
      "name": "old_success_after_disconnect_rejected",
      "passed": true
    },
    {
      "name": "old_401_does_not_invalidate_new_token",
      "passed": true
    },
    {
      "name": "current_HTTP_error_preserved",
      "passed": true
    }
  ],
  "passed": true
}
{"path": "labs/96-assistant-delivery/ui/src/StudyAssistant.vue", "bytes": 24014, "sha256": "558acbc0a899bf6693bf3907f4889aac85db53b90f805a5bcf9cd0b6e8b9692d", "lines": 307, "initial_bytes_differ_only_by_CRLF": true}
{"path": "labs/96-assistant-delivery/src/llm_study_assistant/cli.py", "bytes": 12678, "sha256": "1bfb5bf836c88d619244e0e50fc448af19b64e3bd692daa654f483170bf2fabd", "lines": 258, "initial_bytes_differ_only_by_CRLF": true}
```

## 6. 后补v7身份与installed-v1证据

用户在本轮进行中补充v7构建和安装检查状态。本审阅随后执行独立只读归档核对，没有重建、重装或启动浏览器。

| v7对象 | 本次实际核对 |
|---|---|
| wheel | 140517 B，SHA-256 `0d82e3cc827d95a06899b5409d361751c01f4fefdc0e1a649611a934bffb4a06` |
| package-manifest | SHA-256 `160ec52b3a87fed735981427cf9c30b5d88b2141547e1efa916a0d1bf9b9517f` |
| 清单46成员 | 每项bytes/SHA与wheel成员相符，且全部与当前`src/llm_study_assistant`对应文件逐字节相同 |
| sdist | 292394 B，SHA-256 `ca210184c75b50ce6fcf4b1070e07005b6a7f9bd258a7cd0f5a57749902ba39c` |
| sdist→wheel对应 | 全47个包内文件（含清单自身）逐字节相同；sdist的StudyAssistant.vue、client.js也与本轮实际审阅/检查源码相同 |
| 构建记录 | `results/release-build-v7/report.json`的passed=true、isolated_stage=true、wheel_built_from_sdist=true、installed=false；node/npm版本、npm ci、npm run build、python -m build共5项记录退出0 |

读取构建报告时只展开上述元数据和commands的argv/exit_code，没有通读全部构建stdout/stderr，也没有将installed=false的构建报告写成安装证明。

installed-v1新增读取：`results/independent-review-installed-v1/helper-failure.json` 1–11、`input-identity.json` 1–6、`setup.json` 1–25、`actions.jsonl` 1–23全文，以及`installed-cli-display.txt`全文。另完整读取当前修正后的`research/application-review-installed-session.py` 1–92，仅分析，未执行；它不是v1当时原driver字节的替代品。

可采用的事实：

- setup实际新建独立venv并安装指定v7 wheel，两项退出0；actions第1行module位于该venv的site-packages，package_manifest为160ec52b，匹配本次归档核验。
- installed-cli-display文本显示原实际supported视图为supported；同一v1会话新建并保存的B摘录显示not_applicable和中性保存说明。当前driver的63–64行表明这是**安装包display函数调用**，不是重新从源码AST提取，也不是声称新跑过完整console-script参数解析。
- actions第17–20行记录实际浏览器中一次受控fetch失败：选择另一历史项后attemptPanel=false、saveForm=false，出现读取连接中断提示；随后恢复原fetch。它支持安装版P2-01的这个局部场景，不支持全部异常路径或其它三项浏览器检查已完成。
- actions第22行确实使用不存在的`#query`，退出1；实际组件文本框为`StudyAssistant.vue:278`的`#question`。该故障属于检查动作，不是产品缺少问题输入框。
- helper-failure记录后续checkpoint调用`store.all(notes)`错误；此前审阅的Store将notes定义为指针表，而all只接TABLES。当前修正driver在42行用app.notes()，且81–89行确保关闭流程；不能倒用修正后的driver声称v1原收尾已全部验证。v1有browser close退出0，service_close_called_before_checkpoint_error仅按失败说明的限定记录。
- v1没有完整通过报告。两张截图仅定位文件，未在本轮打开查看；没有把已有截图文件当作本审阅亲自视觉验收。

截至本次取样，`results/independent-review-installed-v2/report.json`尚不存在，目录已有setup、input-identity、actions、installed-cli-display、installed-connect截图。按用户说明该会话仍在进行；本报告不据这些半途文件宣布v2成功或失败，也不读取正在增长的动作流来猜完成状态。**v2后续完成证据仍待补审。**

## 7. 未完成项与交接

1. 原四项可以在“源码修复＋独立内存定点检查”层关闭；P2-01另有v7安装版浏览器局部佐证。新版完整产品/浏览器验收仍待installed-v2完成后核其具体操作、原请求恢复、笔记编辑/保存回执、BOM复制与收尾证据；不能用本报告26项替代。
2. 本次没有重新通读1514八节六题或15模块。原章身份未变，原报告完整阅读结论保留；本补记仅追加修复及异常路径复核。没有重复旧矩阵、旧页面验收或扩展到其它章节/Lab。
3. 真实模型、tokenizer/vLLM ABI、多平台、真实操作系统剪贴板、所有网络故障和所有界面竞争均未穷尽测试。没有得到的新证据仍留待验证，不填造成功。
4. 本次独立26项检查全部通过，没有确认新增需按P1/P2/P3列出的缺陷。这个结论只覆盖明确对象、身份和场景；不等于整个产品没有任何缺陷。
5. 唯一新增本文件；原独立报告不改，源码/冻结输入/既有结果不改，未commit/push/公开/部署。报告自身最终字节数与SHA放在交接回复，不写入自身形成循环。


