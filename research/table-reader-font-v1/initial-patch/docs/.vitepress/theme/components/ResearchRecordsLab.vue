<script setup>
import {computed,ref,useId} from 'vue'
import examples from '../data/research-records-examples.json'
import {integrityRecord,resourceRecord,timelinePosition as x} from '../utils/research-records.mjs'
const props=defineProps({mode:{type:String,default:'integrity'}}),uid=useId()
const mode=computed(()=>props.mode==='resources'?'resources':'integrity')
const packet=ref('unchanged'),basis=ref('internal_only'),resource=ref('unknown_end')
const integrity=computed(()=>integrityRecord(examples,{state:packet.value,basis:basis.value}))
const resources=computed(()=>resourceRecord(examples,resource.value))
const packetTitles={unchanged:'原包未改',changed_file:'只改inspection.json',changed_file_and_manifest:'改文件，也改包内清单'}
const resourceTitles={unknown_end:'C结束未知，只算已确认部分',authored_confirmed_end_170:'作者另设：C在170秒释放'}
const statusTitles={succeeded:'成功',failed:'失败',interrupted:'中断',planned:'未开始'}
const explanation=computed(()=>{
  if(packet.value==='changed_file')return '文件实际字节与包内清单不符。两种依据都会拒绝；原清单摘要没有改变。'
  if(packet.value==='changed_file_and_manifest'&&basis.value==='internal_only')return '文件与清单一起改后，内部仍可一致。通过只说明当前文件符合当前清单，不说明它还是原包。'
  if(packet.value==='changed_file_and_manifest')return '当前清单与先前单独保留的摘要不同，因此拒绝。预期值需要可信来历，不能从当前包现算再当作独立依据。'
  return basis.value==='internal_only'?'原文件符合当前包内清单。这次检查没有采用独立的清单身份。':'原文件符合清单，清单也符合先前保留的身份。该预期值由调用者另外提供，不自动认证作者或科学结论。'
})
const record=computed(()=>JSON.stringify({mode:mode.value,result:mode.value==='integrity'?integrity.value:resources.value,sources:examples.sources},null,2))
function reset(){packet.value='unchanged';basis.value='internal_only';resource.value='unknown_end'}
</script>

<template>
  <section class="rr-lab" :data-record-mode="mode" :aria-labelledby="uid+'-title'">
    <header><span class="rr-kicker">{{mode==='integrity'?'02 / 检查依据放在哪里':'01 / 时间与占用分别看'}}</span><span class="rr-origin">{{mode==='integrity'?'实际文件校验 · 保存的六条结果':'作者设定 · 不是硬件测量'}}</span></header>
    <h3 :id="uid+'-title'">{{mode==='integrity'?'文件与清单都改了，还能发现吗？':'失败、并行与未知结束怎样入账？'}}</h3>
    <template v-if="mode==='integrity'">
      <p>三份包副本已实际校验。本页切换保存的结果，不在浏览器改文件或执行包内程序。原始Lab119程序也没有重跑。</p>
      <div class="rr-controls">
        <label :for="uid+'-packet'">包的状态<select :id="uid+'-packet'" v-model="packet"><option v-for="(title,id) in packetTitles" :key="id" :value="id">{{title}}</option></select></label>
        <label :for="uid+'-basis'">依据哪份清单身份<select :id="uid+'-basis'" v-model="basis"><option value="internal_only">只按当前包内清单</option><option value="prior_anchor">另用先前保留的清单摘要</option></select></label>
      </div>
      <div class="rr-verdict" :class="{'rr-rejected':!integrity.outcome.accepted}" aria-live="polite"><span>当前保存记录</span><strong>{{integrity.outcome.accepted?'文件检查通过':'文件检查拒绝'}}</strong><code v-if="!integrity.outcome.accepted">{{integrity.outcome.error}}</code></div>
      <p class="rr-explanation">{{explanation}}</p>
      <dl class="rr-identities">
        <div><dt>当前包内清单摘要</dt><dd><code>{{integrity.packet.manifest_sha256}}</code></dd></div>
        <div :class="{'rr-unused':basis==='internal_only'}"><dt>先前单独保留的清单摘要 <span>{{basis==='internal_only'?'本次未采用':'本次采用'}}</span></dt><dd><code>{{integrity.anchor}}</code></dd></div>
      </dl>
      <details class="rr-file"><summary>对照inspection.json的实际字节与清单条目</summary><dl class="rr-identities"><div><dt>实际文件 · {{integrity.packet.inspection.actual.bytes}}字节</dt><dd><code>{{integrity.packet.inspection.actual.sha256}}</code></dd></div><div><dt>清单记录 · {{integrity.packet.inspection.listed.bytes}}字节</dt><dd><code>{{integrity.packet.inspection.listed.sha256}}</code></dd></div></dl></details>
      <p class="rr-note">检查只确认字节关系。预期值本身是否可信、评分是否适当、结论是否成立，仍需各自证据；摘要不是作者签名。</p>
    </template>
    <template v-else>
      <p>统一作者时间轴，单位为秒。并行行假定使用不同分配，C-next另获分配；它开始了，不能证明旧C已释放。此表与归档Lab119的实际成本无关。</p>
      <label :for="uid+'-resource'">C的结束证据<select :id="uid+'-resource'" v-model="resource"><option v-for="(title,id) in resourceTitles" :key="id" :value="id">{{title}}</option></select></label>
      <p class="rr-scroll-hint">时间线与明细表在窄屏可横向滚动；下方分别给出数值。</p>
      <div class="rr-scroll rr-chart" tabindex="0" role="region" aria-label="作者分配时间线，窄屏可横向滚动">
        <svg viewBox="0 0 690 310" role="img" :aria-labelledby="uid+'-chart-title '+uid+'-chart-desc'">
          <title :id="uid+'-chart-title'">{{resourceTitles[resource]}}的六条已观察区间</title>
          <desc :id="uid+'-chart-desc'">横轴为同一作者时间轴的秒。条长表示区间历时，不表示设备数量或利用率。{{resource==='unknown_end'?'C的空心末端表示最后确认到150秒，之后仍未知。':'作者另设C在170秒释放，末端为已知结束标记；这不是新测量。'}}尚未开始的计划另列。</desc>
          <g v-for="(row,i) in resources.rows" :key="row.id" :class="row.status==='succeeded'?'rr-normal':'rr-warm'">
            <text x="8" :y="28+i*40" class="rr-row-label">{{row.attempt}}</text>
            <line :x1="x(row.start)" :x2="x(row.stop)" :y1="23+i*40" :y2="23+i*40" class="rr-bar"/>
            <circle v-if="row.lowerBound" :cx="x(row.stop)" :cy="23+i*40" r="5" class="rr-open"/>
            <line v-else :x1="x(row.stop)" :x2="x(row.stop)" :y1="17+i*40" :y2="29+i*40" class="rr-cap"/>
            <text :x="x(row.stop)+8" :y="27+i*40" class="rr-stop-label">{{row.lowerBound?'150后未知':row.stop}}</text>
          </g>
          <line x1="118" x2="612" y1="262" y2="262" class="rr-axis"/>
          <g v-for="v in [-20,0,60,120,180,240]" :key="v"><line :x1="x(v)" :x2="x(v)" y1="262" y2="268" class="rr-axis"/><text :x="x(v)" y="286" text-anchor="middle" class="rr-axis-label">{{v}}</text></g>
          <text x="650" y="286" class="rr-axis-label">秒</text>
        </svg>
      </div>
      <dl class="rr-devices" aria-live="polite"><div v-for="(value,name) in resources.summary.per_device_class" :key="name"><dt>{{name}} · {{name==='CPU-slot'?'槽位秒':'设备秒'}}</dt><dd>{{value.complete_for_observed_segments?'':'至少 '}}{{value.known_device_seconds}}</dd><small>{{value.complete_for_observed_segments?'本例已观察行结束完整':'仍有结束未知的分配'}}</small></div></dl>
      <dl class="rr-metrics"><div><dt>已观察区间并集</dt><dd>{{resources.summary.observed_union.seconds}}秒</dd></div><div><dt>最早至最晚观察包络</dt><dd>{{resources.summary.observed_envelope_seconds}}秒</dd></div><div><dt>各区间已观察历时之和</dt><dd>{{resources.summary.sum_segment_observed_seconds}}秒</dd></div><div><dt>包络内未被已知区间覆盖</dt><dd>{{resources.summary.uncovered_within_observed_envelope_seconds}}秒</dd></div></dl>
      <p class="rr-explanation">{{resource==='unknown_end'?'GPU-A的480包含失败B的60和中断C至少60设备秒。C结束未知，480不是完整总量；20秒未覆盖也不能断言设备空闲。':'作者另设C在170秒释放，GPU-A增加40设备秒到520，并集增加10秒到250。这是修改假设后的算术，未补到任何真实硬件测量。'}}</p>
      <div class="rr-scroll" tabindex="0" role="region" aria-label="作者资源明细，窄屏可横向滚动">
        <table><caption>六条已观察分配；状态和类别不合并</caption><thead><tr><th scope="col">尝试</th><th scope="col">状态</th><th scope="col">类别×数量</th><th scope="col">开始</th><th scope="col">结束依据</th></tr></thead><tbody><tr v-for="row in resources.rows" :key="row.id"><th scope="row">{{row.attempt}}</th><td>{{statusTitles[row.status]}}</td><td>{{row.device_class}} ×{{row.devices}}</td><td>{{row.start}}</td><td>{{row.lowerBound?'结束未知，确认到'+row.stop:row.stop}}</td></tr></tbody></table>
      </div>
      <p class="rr-plan">另有未开始计划：{{resources.planned[0].attempt}}，{{resources.planned[0].device_class}} ×{{resources.planned[0].devices}}。它未进入已观察占用。</p>
      <p class="rr-note">不同设备类别不换算成统一算力；区间条长不是忙算比例。钱、能耗、内存峰值仍未知；本例没有真实恢复或模型执行。</p>
    </template>
    <footer><span>读取已有证据，保持来源边界</span><button type="button" @click="reset">复位本例</button></footer>
    <details class="rr-record"><summary>查看完整记录与来源身份</summary><pre tabindex="0">{{record}}</pre></details>
  </section>
</template>

<style scoped>
.rr-lab{--rr-ink:#225e94;--rr-warm:#8b4f21;margin:32px 0;padding:26px;min-width:0;border:1px solid var(--vp-c-divider);border-top:3px solid var(--rr-ink);border-radius:4px;background:var(--vp-c-bg-soft);color:var(--vp-c-text-1)}.rr-lab header,.rr-lab footer{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:12px}.rr-kicker{font:600 12px/1.6 var(--vp-font-family-mono);color:var(--rr-ink)}.rr-origin,.rr-lab footer>span{font-size:12px;color:var(--vp-c-text-2)}.rr-lab h3{font-size:23px;line-height:1.5;margin:12px 0 20px}.rr-lab p{font-size:14px;line-height:1.9;margin:16px 0}.rr-controls{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}.rr-lab label{display:block;font-size:13px;font-weight:600;min-width:0}.rr-lab select{display:block;width:100%;min-height:44px;padding:10px;margin-top:8px;border:1px solid var(--vp-c-divider);border-radius:3px;background:var(--vp-c-bg);color:inherit;font:inherit}.rr-lab button{min-height:44px;padding:9px 14px;font:600 13px/1.4 var(--vp-font-family-base);border:1px solid var(--vp-c-divider);border-radius:3px;background:var(--vp-c-bg);color:var(--rr-ink);cursor:pointer}.rr-lab :is(select,button,summary,pre,.rr-scroll):focus-visible{outline:3px solid var(--rr-ink);outline-offset:3px}.rr-verdict{padding:18px;margin:22px 0;background:var(--vp-c-bg);border-left:3px solid var(--rr-ink);display:flex;flex-direction:column;gap:10px}.rr-verdict>span{font-size:12px;color:var(--vp-c-text-2)}.rr-verdict strong{font-size:21px;line-height:1.5;color:var(--rr-ink)}.rr-rejected{border-left-color:var(--rr-warm)}.rr-rejected strong{color:var(--rr-warm)}.rr-lab code{font:12px/1.8 var(--vp-font-family-mono);white-space:normal;overflow-wrap:anywhere;color:var(--vp-c-text-1)}.rr-identities{margin:20px 0;display:grid;gap:14px}.rr-identities>div{padding:14px;background:var(--vp-c-bg);border:1px solid var(--vp-c-divider);min-width:0}.rr-identities dt{font-size:13px;line-height:1.8}.rr-identities dt span{display:block;color:var(--rr-warm);font-size:12px}.rr-identities dd{margin:8px 0 0}.rr-identities .rr-unused{border-style:dashed}.rr-explanation{border-left:2px solid var(--rr-warm);padding-left:14px}.rr-scroll{max-width:100%;overflow-x:auto;margin:22px 0}.rr-lab .rr-scroll-hint{font-size:12px;color:var(--vp-c-text-2);margin-bottom:0}.rr-chart svg{display:block;width:100%;min-width:620px;height:auto}.rr-normal{color:var(--rr-ink)}.rr-warm{color:var(--rr-warm)}.rr-bar{stroke:currentColor;stroke-width:7}.rr-cap{stroke:currentColor;stroke-width:2}.rr-open{stroke:currentColor;stroke-width:2;fill:var(--vp-c-bg-soft)}.rr-row-label{font:600 12px var(--vp-font-family-mono);fill:var(--vp-c-text-1)}.rr-stop-label{font:11px var(--vp-font-family-base);fill:currentColor}.rr-axis{stroke:var(--vp-c-text-2)}.rr-axis-label{font:12px var(--vp-font-family-base);fill:var(--vp-c-text-2)}.rr-devices{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}.rr-devices>div{padding:14px;background:var(--vp-c-bg);border-left:2px solid var(--rr-ink);min-width:0}.rr-devices dt,.rr-metrics dt{font-size:12px;line-height:1.8;color:var(--vp-c-text-2)}.rr-devices dd{font:600 24px/1.5 var(--vp-font-family-mono);color:var(--rr-ink);margin:8px 0}.rr-devices small{display:block;font-size:12px;line-height:1.7;color:var(--vp-c-text-2)}.rr-metrics{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;margin:22px 0}.rr-metrics>div{padding:10px 0;border-bottom:1px solid var(--vp-c-divider)}.rr-metrics dd{font:600 20px/1.5 var(--vp-font-family-mono);color:var(--rr-ink);margin:8px 0}.rr-scroll table{display:table;min-width:590px;width:100%;margin:0;font-size:calc(var(--ev-table-unit) * 12);border-collapse:collapse;white-space:nowrap}.rr-scroll caption{font-size:calc(var(--ev-table-unit) * 12);text-align:left;white-space:normal;color:var(--vp-c-text-2);padding-bottom:10px}.rr-scroll :is(th,td){padding:9px 8px;border:1px solid var(--vp-c-divider);background:var(--vp-c-bg);color:var(--vp-c-text-1)}.rr-plan{padding:12px;background:var(--vp-c-bg);border:1px dashed var(--vp-c-divider);overflow-wrap:anywhere}.rr-lab .rr-note{font-size:12px;color:var(--vp-c-text-2)}.rr-lab footer{margin-top:24px;border-top:1px solid var(--vp-c-divider);padding-top:18px}.rr-lab summary{min-height:44px;font-size:13px;line-height:1.8;padding:10px 0;cursor:pointer}.rr-record{margin-top:14px}.rr-record pre{padding:16px;max-height:320px;overflow:auto;white-space:pre;background:var(--vp-c-bg);font-size:12px}
.dark .rr-lab{--rr-ink:#9cc9ed;--rr-warm:#f1bf88}
@media(max-width:620px){.rr-lab{padding:18px 14px}.rr-lab h3{font-size:21px}.rr-origin{width:100%}.rr-controls,.rr-devices{grid-template-columns:1fr}.rr-metrics{grid-template-columns:1fr}.rr-verdict{padding:16px}}
</style>
