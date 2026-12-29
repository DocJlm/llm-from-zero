<script setup>
import { computed, ref } from 'vue'
import evidence from '../data/span-trail.json'
import { sample, readSpan, inspectChunk } from '../utils/span-trail.mjs'
defineProps({ small:Boolean })

const left=ref(5), right=ref(6)
const smallPiece=computed(()=>readSpan(sample,left.value,right.value))
const phase=ref(0), item=ref(10), part=ref(0)
const items=computed(()=>evidence.snapshots[phase.value])
const chunk=computed(()=>items.value[item.value])
const view=computed(()=>inspectChunk(evidence.raw[chunk.value.file],chunk.value))
const current=computed(()=>view.value.spans[part.value])
function swapStage(i) {
  const earlier=chunk.value
  const index=evidence.snapshots[i].findIndex(x=>x.doc===earlier.doc && x.pieces[0][1]===earlier.pieces[0][1])
  phase.value=i
  item.value=Math.max(0,index)
  part.value=0
}
function shift(from) {
  left.value=from
  right.value=Math.max(from+1,right.value)
}
function visible(value) {
  return value.replaceAll('\r','␍').replaceAll('\n','␊')
}
const access=computed(()=>chunk.value.allow.map(x=>x==='teacher'?'教师':'学习者').join('、') || '无')
</script>

<template>
  <section v-if="small" class="study byte-trail" aria-label="从码点找到原始字节">
    <strong>选取归一后的码点</strong>
    <div class="units" aria-hidden="true">
      <div v-for="(name,i) in ['中','A','🙂','e','◌́','LF','尾']" :key="i" :class="{hit:left<=i&&i<right}">
        <small>{{ i }}</small><span>{{ name }}</span>
      </div>
    </div>
    <div class="tools">
      <label>从 <select :value="left" @change="shift(Number($event.target.value))"><option v-for="i in 7" :value="i-1" :key="i">{{ i-1 }}</option></select> 开始</label>
      <label>在 <select v-model.number="right"><option v-for="i in 7-left" :key="left+i" :value="left+i">{{ left+i }}</option></select> 前停止</label>
    </div>
    <div role="status" aria-atomic="true" class="result">
      <div class="kv">归一码点 <b>[{{ left }}, {{ right }})</b></div>
      <div class="kv">原始字节 <b>[{{ smallPiece.start }}, {{ smallPiece.end }})</b></div>
      <div>原件写法 <samp>{{ JSON.stringify(smallPiece.raw) }}</samp></div>
      <div>十六进制 <samp>{{ smallPiece.hex }}</samp></div>
    </div>
    <div class="quiet">虚线圆只标出组合重音的位置。LF 表示归一后的换行。</div>
  </section>
  <section v-else class="study span-trail" aria-label="核对 Lab87 的片段来源">
    <strong>在历史快照中查原件</strong>
    <div class="tools stages" role="group" aria-label="快照">
      <button v-for="i in 4" :key="i" type="button" :aria-pressed="phase===i-1" @click="swapStage(i-1)">S{{ i-1 }}</button>
    </div>
    <label>片段（共 {{ items.length }} 条）
      <select :value="item" @change="part=0; item=Number($event.target.value)">
        <option v-for="(row,i) in items" :key="i" :value="i">{{ i+1 }} · {{ row.doc }} · 正文从 {{ row.pieces[0][1] }} 开始</option>
      </select>
    </label>
    <div class="tools parts" role="group" aria-label="选择来源">
      <button v-for="(p,i) in view.spans" :key="i" type="button" :aria-pressed="i===part" @click="part=i">{{ p.name }}</button>
    </div>
    <div role="status" aria-atomic="true">
      <div class="file">{{ chunk.file }}</div>
      <pre tabindex="0">{{ visible(current.raw) }}</pre>
      <div class="quiet">␍ 表示 CR，␊ 表示 LF。符号用来显出行尾。</div>
      <div class="result">
        <div class="kv">归一码点 <b>[{{ current.from }}, {{ current.to }})</b></div>
        <div class="kv">原始字节 <b>[{{ current.start }}, {{ current.end }})</b></div>
        <div class="kv">本段码点数 <b>{{ current.to-current.from }}</b></div>
        <div class="kv">本段字节数 <b>{{ current.end-current.start }}</b></div>
        <div class="kv">可进入谁的候选集 <b>{{ access }}</b></div>
      </div>
      <div class="formula">检索文本共 {{ view.size }} 个码点</div>
      <div>正文 {{ view.spans[0].to-view.spans[0].from }}，附加内容 {{ view.size-view.joined-(view.spans[0].to-view.spans[0].from) }}，另加 {{ view.joined }} 个 LF。</div>
    </div>
    <details>
      <summary>看拼接后的检索文本</summary>
      <pre tabindex="0">{{ view.search }}</pre>
    </details>
    <div class="quiet">切换阶段会查找同名资料中起点相同的正文。找不到时显示该阶段第一条。这里用的是公开练习数据。</div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.study { overflow-wrap:anywhere; }
.units { display:grid; grid-template-columns:repeat(7,minmax(0,1fr)); background:var(--tint); }
.units>div { display:grid; justify-items:center; align-content:start; padding:.35em 0; }
.units small { font-size:.75em; }
.hit,.study button[aria-pressed=true] { color:var(--vp-c-white); background:var(--vp-c-brand-3); }
.study button,.study select { min-height:44px; }
.units,.tools,.quiet,.formula,details { margin:.65em 0; }
.stages,.parts { gap:.3em; }
.tools button { flex:auto; padding:.32em .44em; }
.span-trail select { width:100%; text-overflow:ellipsis; }
.file,.formula { font-weight:600; color:var(--mark); }
samp,pre { font:.91em/1.65 var(--vp-font-family-mono); }
pre { white-space:pre-wrap; overflow-wrap:anywhere; background:var(--tint); padding:.5em; margin:.5em 0; }
summary { cursor:pointer; }
pre:focus-visible,summary:focus-visible { outline:2px solid var(--mark); outline-offset:2px; }
</style>
