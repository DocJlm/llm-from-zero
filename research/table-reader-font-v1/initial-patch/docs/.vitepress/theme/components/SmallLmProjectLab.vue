<script setup>
import {computed,ref,useId,watch} from 'vue'
import examples from '../data/small-lm-project-examples.json'
import {materialRecord,generationRecord,tokenLabel,tokenHex,probabilityText} from '../utils/small-lm-project.mjs'
const props=defineProps({mode:{type:String,default:'materials'}}),uid=useId()
const mode=computed(()=>props.mode==='generation'?'generation':'materials')
const material=ref('author'),condition=ref('retain'),prompt=ref('empty'),step=ref(1)
const selectedMaterial=computed(()=>materialRecord(examples,material.value))
const selectedGeneration=computed(()=>generationRecord(examples,{condition:condition.value,prompt:prompt.value,step:step.value}))
const promptTitles={'empty':'空提示，只给BOS','tea':'清晨，阿宁','rain':'窗外的雨','long-note':'长记录提示 · 75字节'}
const conditionTitles={retain:'保留训练副本',dedup:'每份正文保留一份'}
const roles=['train-retain','train-dedup','validation','test']
const roleTitle=role=>({'train-retain':'训练：保留副本','train-dedup':'训练：每文一份',validation:'开发验证',test:selectedMaterial.value.test_role})[role]
const number=value=>new Intl.NumberFormat('zh-CN').format(value)
const sample=computed(()=>selectedGeneration.value.sample),current=computed(()=>selectedGeneration.value.current)
const record=computed(()=>JSON.stringify({mode:mode.value,record:mode.value==='materials'?selectedMaterial.value:{
  id:sample.value.id,condition:sample.value.condition,checkpoint_sha256:sample.value.checkpoint_sha256,
  current_step:current.value,full_output:{raw_hex:sample.value.raw_hex,sha256:sample.value.raw_sha256,
  bytes:sample.value.generated_byte_count,stop_reason:sample.value.stop_reason,utf8:sample.value.utf8}},
  sources:examples.sources},null,2))
watch([condition,prompt],()=>{step.value=1})
function reset(){material.value='author';condition.value='retain';prompt.value='empty';step.value=1}
</script>

<template>
  <section class="slm-lab" :data-small-lm-mode="mode" :aria-labelledby="uid+'-title'">
    <header><span class="slm-kicker">{{mode==='materials'?'01 / 两种材料，各自证明什么':'02 / 回看模型实际看到的编号'}}</span><span class="slm-origin">保存结果查看器 · 不执行模型</span></header>
    <h3 :id="uid+'-title'">{{mode==='materials'?'去重以后，训练条件真的不同吗？':'这一步看到了什么，又选出了什么？'}}</h3>
    <template v-if="mode==='materials'">
      <p>两个集合都已独立重建。切换材料，看原始记录、最终角色与研究决定；检查通过不等于已经得到质量结论。</p>
      <label :for="uid+'-material'">选择材料<select :id="uid+'-material'" v-model="material"><option value="author">原创工程材料</option><option value="public">固定公开子集</option></select></label>
      <div class="slm-decision" :class="{'slm-stopped':selectedMaterial.arms_identical}" aria-live="polite">
        <span>这份材料的实际决定</span><strong>{{selectedMaterial.decision}}</strong>
        <p>{{selectedMaterial.scope}}</p>
      </div>
      <dl class="slm-ledger">
        <div><dt>原始记录</dt><dd>{{number(selectedMaterial.raw_records)}}</dd></div>
        <div><dt>去重训练少了几份副本</dt><dd>{{number(selectedMaterial.copies_removed)}}</dd></div>
        <div><dt>跨角色精确冲突暂存</dt><dd>{{selectedMaterial.cross_split_quarantined_ids.length}}</dd></div>
      </dl>
      <p class="slm-scroll-hint">正文大小按UTF-8字节计算；流位置另含边界编号。窄屏表格可横向滚动。</p>
      <div class="slm-scroll" tabindex="0" role="region" aria-label="材料角色与目标计数，窄屏可横向滚动">
        <table><caption>{{selectedMaterial.title}}的四套准备结果</caption><thead><tr><th scope="col">角色</th><th scope="col">文档</th><th scope="col">正文字节</th><th scope="col">流位置</th><th scope="col">文档EOS</th></tr></thead>
          <tbody><tr v-for="role in roles" :key="role"><th scope="row">{{roleTitle(role)}}</th>
            <td>{{number(selectedMaterial.statistics[role].documents)}}</td><td>{{number(selectedMaterial.statistics[role].normalized_bytes)}}</td>
            <td>{{number(selectedMaterial.statistics[role].stream_tokens)}}</td><td>{{number(selectedMaterial.statistics[role].document_eos_targets)}}</td>
          </tr></tbody>
        </table>
      </div>
      <div class="slm-equality"><span>两条训练流是否逐字节相同</span><strong>{{selectedMaterial.arms_identical?'相同':'不同'}}</strong><p>{{selectedMaterial.arms_identical?'未形成去重处理差异，所以没有启动六次公开效果训练；这不等于“去重无效”。':'故意副本使两条流不同，但作者写过并见过全部材料，test仍只是工程角色。'}}</p></div>
      <details><summary>查看材料的清单身份与精确组</summary>
        <p class="slm-note">清单身份来自已保存的准备与独立重建记录。没有检测到精确重复，不代表近重复和来源关联已解决。</p>
        <code class="slm-digest">{{selectedMaterial.prepared_manifest_sha256}}</code>
        <p v-if="selectedMaterial.exact_groups.length===0">该集合检测到的精确重复组：0。</p>
        <ul v-else><li v-for="group in selectedMaterial.exact_groups" :key="group.sha256"><span>{{group.ids.join('、')}}</span></li></ul>
      </details>
    </template>
    <template v-else>
      <p>四个提示在两份既有检查点上全部执行。本页只回看八份原记录；每个提示固定采样seed，温度1，最多32次采样。</p>
      <div class="slm-controls">
        <label :for="uid+'-condition'">训练条件<select :id="uid+'-condition'" v-model="condition"><option v-for="(title,id) in conditionTitles" :key="id" :value="id">{{title}}</option></select></label>
        <label :for="uid+'-prompt'">固定提示<select :id="uid+'-prompt'" v-model="prompt"><option v-for="id in examples.prompt_order" :key="id" :value="id">{{promptTitles[id]}}</option></select></label>
      </div>
      <div class="slm-prompt"><span>完整规范提示 · {{sample.prompt_bytes}}字节 · seed {{sample.sampling_seed}}</span><p>{{sample.normalized_prompt||'（空提示）'}}</p></div>
      <div class="slm-step-control">
        <label :for="uid+'-step'">选择保存的采样步骤 <output :for="uid+'-step'">第{{step}} / {{selectedGeneration.totalSteps}}步</output></label>
        <input :id="uid+'-step'" v-model.number="step" type="range" min="1" :max="selectedGeneration.totalSteps" step="1" :aria-valuetext="'第'+step+'步，共'+selectedGeneration.totalSteps+'步'" />
        <div class="slm-step-buttons"><button type="button" :disabled="step===1" @click="step--">上一步</button><button type="button" :disabled="step===selectedGeneration.totalSteps" @click="step++">下一步</button></div>
      </div>
      <div class="slm-step-status" aria-live="polite"><strong>第{{step}}步 · 输入{{current.input_ids.length}}个编号</strong><span>此前完整历史裁去{{current.dropped_history_tokens}}个编号</span></div>
      <p class="slm-note">下面按“窗口内位置 / ID”显示实际输入。BOS为256；位置从0重新编号，不代表完整历史的位置。</p>
      <ol class="slm-window" aria-label="本步实际输入编号">
        <li v-for="(id,index) in current.input_ids" :key="index" :class="{'slm-special':id>=256}" :aria-label="'窗口位置'+index+'，编号'+id+'，'+tokenLabel(id)"><small>{{index}}</small><strong>{{tokenLabel(id)}}</strong></li>
      </ol>
      <div class="slm-selected"><span>本步实际选中</span><strong>ID {{current.sampled_id}} <em>十六进制 {{tokenHex(current.sampled_id)}}</em></strong></div>
      <dl class="slm-probabilities"><div><dt>完整259类模型概率</dt><dd>{{probabilityText(current.unrestricted_model_probability)}}</dd></div><div><dt>此次采样概率</dt><dd>{{probabilityText(current.sampling_probability)}}</dd></div></dl>
      <p class="slm-note">采样屏蔽BOS/PAD后重新归一化，所以两种概率不同。此处显示八位小数；折叠记录保留原精度。</p>
      <div class="slm-full-output">
        <h4>完整输出：{{sample.generated_byte_count}}字节，严格UTF-8失败</h4>
        <p>以下是整份输出，与上方选中的单步不同。32步用尽后停止，没有选到EOS；所有八份结果都保留。</p>
        <ol class="slm-bytes" aria-label="完整输出的十六进制字节，标注严格解码首次报错">
          <li v-for="byte in selectedGeneration.fullOutput" :key="byte.index" :class="{'slm-byte-error':byte.firstError}" :aria-label="'字节'+byte.index+'，十六进制'+byte.hex+(byte.firstError?'，严格解码首次报错位置':'')"><small>{{byte.index}}</small><code>{{byte.hex}}</code></li>
        </ol>
        <p class="slm-error">首次报错：字节{{sample.utf8.decode_error.start}}至{{sample.utf8.decode_error.end-1}}（从0计数）。<code>{{sample.utf8.decode_error.reason}}</code></p>
        <p class="slm-note">只标注第一次报错；其余字节不能据此判为合法。这里不删除错误字节，也不把替换字符预览当作原生成文字。</p>
        <details><summary>查看本份完整输出与检查点身份</summary><dl class="slm-identities"><div><dt>32字节输出的SHA256</dt><dd><code>{{sample.raw_sha256}}</code></dd></div><div><dt>采用的检查点SHA256</dt><dd><code>{{sample.checkpoint_sha256}}</code></dd></div></dl></details>
      </div>
    </template>
    <footer><span>只回看既有证据，不改变原结果</span><button type="button" @click="reset">复位本例</button></footer>
    <details class="slm-record"><summary>查看当前记录与来源身份</summary><pre tabindex="0">{{record}}</pre></details>
  </section>
</template>

<style scoped>
.slm-lab{--slm-ink:#225e94;--slm-warm:#8b4f21;margin:32px 0;padding:26px;min-width:0;border:1px solid var(--vp-c-divider);border-top:3px solid var(--slm-ink);border-radius:4px;background:var(--vp-c-bg-soft);color:var(--vp-c-text-1)}
.slm-lab header,.slm-lab footer{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:12px}.slm-kicker{font:600 12px/1.6 var(--vp-font-family-mono);color:var(--slm-ink)}.slm-origin,.slm-lab footer>span{font-size:12px;color:var(--vp-c-text-2)}
.slm-lab h3{font-size:23px;line-height:1.5;margin:12px 0 20px}.slm-lab p{font-size:14px;line-height:1.9;margin:16px 0;overflow-wrap:anywhere}.slm-lab label{display:block;min-width:0;font-size:13px;font-weight:600}.slm-lab select{display:block;width:100%;min-height:44px;padding:10px;margin-top:8px;border:1px solid var(--vp-c-divider);border-radius:3px;background:var(--vp-c-bg);color:inherit;font:inherit}
.slm-controls{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}.slm-lab button{min-height:44px;padding:9px 14px;border:1px solid var(--vp-c-divider);border-radius:3px;background:var(--vp-c-bg);color:var(--slm-ink);font:600 13px/1.4 var(--vp-font-family-base);cursor:pointer}.slm-lab button:disabled{opacity:.5;cursor:default}.slm-lab :is(select,input,button,summary,pre,.slm-scroll):focus-visible{outline:3px solid var(--slm-ink);outline-offset:3px}
.slm-decision{padding:18px;margin:22px 0;background:var(--vp-c-bg);border-left:3px solid var(--slm-ink)}.slm-decision>span,.slm-selected>span,.slm-equality>span{display:block;font-size:12px;color:var(--vp-c-text-2)}.slm-decision strong{display:block;margin-top:8px;font-size:21px;line-height:1.5;color:var(--slm-ink)}.slm-decision p{margin-bottom:0}.slm-stopped{border-left-color:var(--slm-warm)}.slm-stopped strong{color:var(--slm-warm)}
.slm-ledger{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px}.slm-ledger>div{padding:12px 0;border-bottom:1px solid var(--vp-c-divider);min-width:0}.slm-ledger dt{font-size:12px;line-height:1.8;color:var(--vp-c-text-2)}.slm-ledger dd{margin:8px 0;font:600 25px/1.4 var(--vp-font-family-mono);color:var(--slm-ink)}
.slm-scroll{max-width:100%;overflow-x:auto;margin:20px 0}.slm-lab .slm-scroll-hint{margin-bottom:0;font-size:12px;color:var(--vp-c-text-2)}.slm-scroll table{display:table;width:100%;min-width:610px;margin:0;border-collapse:collapse;white-space:nowrap;font-size:calc(var(--ev-table-unit) * 12)}.slm-scroll caption{text-align:left;font-size:calc(var(--ev-table-unit) * 12);white-space:normal;color:var(--vp-c-text-2);padding-bottom:10px}.slm-scroll :is(th,td){padding:9px 8px;border:1px solid var(--vp-c-divider);background:var(--vp-c-bg);color:var(--vp-c-text-1)}.slm-scroll td{font-family:var(--vp-font-family-mono);text-align:right}
.slm-equality{padding:16px 0;border-top:1px solid var(--vp-c-divider)}.slm-equality strong{display:block;margin-top:8px;color:var(--slm-ink);font-size:20px}.slm-lab code{font:12px/1.8 var(--vp-font-family-mono);white-space:normal;overflow-wrap:anywhere;color:var(--vp-c-text-1)}.slm-digest{display:block;padding:12px;background:var(--vp-c-bg)}.slm-lab ul{overflow-wrap:anywhere;font-size:12px}.slm-prompt{margin:20px 0;padding:16px;background:var(--vp-c-bg);border-left:2px solid var(--slm-ink)}.slm-prompt>span{font-size:12px;color:var(--vp-c-text-2)}.slm-prompt p{margin:8px 0 0}
.slm-step-control{padding:16px 0;border-block:1px solid var(--vp-c-divider)}.slm-step-control label{display:flex;justify-content:space-between;flex-wrap:wrap;gap:8px}.slm-step-control output{font-family:var(--vp-font-family-mono);color:var(--slm-ink)}.slm-step-control input{display:block;width:100%;height:44px;margin:6px 0;accent-color:var(--slm-ink)}.slm-step-buttons{display:flex;gap:10px}.slm-step-status{margin:20px 0 12px;display:flex;flex-wrap:wrap;gap:8px 18px}.slm-step-status strong{font-size:15px;color:var(--slm-ink)}.slm-step-status span{font-size:12px;color:var(--vp-c-text-2)}
.slm-lab ol.slm-window,.slm-lab ol.slm-bytes{list-style:none;display:grid;grid-template-columns:repeat(auto-fill,minmax(42px,1fr));gap:6px;margin:12px 0 20px;padding:0}.slm-lab .slm-window li,.slm-lab .slm-bytes li{margin:0;padding:5px 3px;min-width:0;border:1px solid var(--vp-c-divider);background:var(--vp-c-bg);text-align:center;line-height:1.5}.slm-window small,.slm-bytes small{display:block;font:10px/1.6 var(--vp-font-family-mono);color:var(--vp-c-text-2)}.slm-window strong{font:600 13px/1.6 var(--vp-font-family-mono)}.slm-window .slm-special{border-bottom:2px solid var(--slm-ink)}.slm-bytes code{font-size:13px;background:transparent;padding:0}.slm-lab .slm-bytes .slm-byte-error{border:2px solid var(--slm-warm);padding:4px 2px}.slm-byte-error code{color:var(--slm-warm);font-weight:700}
.slm-lab ol.slm-bytes{grid-template-columns:repeat(8,minmax(0,1fr))}
.slm-selected{padding:16px;border-left:3px solid var(--slm-ink);background:var(--vp-c-bg)}.slm-selected strong{display:block;margin-top:6px;font:600 22px/1.5 var(--vp-font-family-mono);color:var(--slm-ink)}.slm-selected em{display:block;font:400 12px/1.8 var(--vp-font-family-base);color:var(--vp-c-text-2)}.slm-probabilities{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px;margin:20px 0}.slm-probabilities>div{min-width:0;padding-bottom:10px;border-bottom:1px solid var(--vp-c-divider)}.slm-probabilities dt{font-size:12px;line-height:1.8;color:var(--vp-c-text-2)}.slm-probabilities dd{margin:6px 0 0;font:600 19px/1.6 var(--vp-font-family-mono);color:var(--slm-ink);overflow-wrap:anywhere}
.slm-full-output{margin-top:26px;padding-top:22px;border-top:2px solid var(--slm-warm)}.slm-full-output h4{margin:0;font-size:17px;line-height:1.7;color:var(--slm-warm)}.slm-lab .slm-error{border-left:2px solid var(--slm-warm);padding-left:12px;color:var(--slm-warm);font-size:13px}.slm-error code{display:block;color:var(--slm-warm)}.slm-lab .slm-note{font-size:12px;color:var(--vp-c-text-2)}.slm-identities{display:grid;gap:14px}.slm-identities dt{font-size:12px;color:var(--vp-c-text-2)}.slm-identities dd{margin:8px 0 0}
.slm-lab summary{min-height:44px;font-size:13px;line-height:1.8;padding:10px 0;cursor:pointer}.slm-lab footer{margin-top:24px;padding-top:18px;border-top:1px solid var(--vp-c-divider)}.slm-record{margin-top:12px}.slm-record pre{max-height:320px;overflow:auto;padding:16px;background:var(--vp-c-bg);white-space:pre;font-size:12px}
.dark .slm-lab{--slm-ink:#9cc9ed;--slm-warm:#f1bf88}
@media(max-width:620px){.slm-lab{padding:18px 14px}.slm-lab h3{font-size:21px}.slm-origin{width:100%}.slm-controls,.slm-ledger,.slm-probabilities{grid-template-columns:1fr}.slm-decision{padding:16px}.slm-step-buttons button{flex:1}.slm-lab ol.slm-bytes{grid-template-columns:repeat(4,minmax(0,1fr))}}
</style>
