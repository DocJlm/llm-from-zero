<script setup>
import { computed, ref } from 'vue'
import records from '../data/evidence-asr.json'

const clip = ref('B5')
const record = computed(() => records[clip.value])
const query = ref('6除以9')
const revealed = ref(false)
const samples = computed(() => clip.value==='B5' ? ['6除以9',record.value.quote,'6除以','6除以九'] : [record.value.quote,record.value.edited,'12','9'])
const matches = computed(() => {
  const chars=Array.from(record.value.transcript)
  const needle=Array.from(query.value)
  const positions=[]
  if (needle.length) {
    for(let i=0;i<=chars.length-needle.length;i++) {
      if(needle.every((ch,j)=>chars[i+j]===ch)) positions.push([i,i+needle.length])
    }
  }
  return positions
})
const fragments = computed(() => {
  const output=[]
  let end=0
  const text=Array.from(record.value.transcript)
  for (const [a,b] of matches.value) {
    if (a>end) output.push({hit:false,value:text.slice(end,a).join('')})
    output.push({hit:true,value:text.slice(Math.max(end,a),b).join('')})
    end=b
  }
  output.push({hit:false,value:text.slice(end).join('')})
  return output
})
function choose (key) {
  clip.value=key
  query.value=samples.value[0]
  revealed.value=false
}
</script>

<template>
  <section class="evidence-transcript" aria-label="逐字引用练习">
    <div class="header">
      <strong>这几个字，能证明什么？</strong>
      <button type="button" class="reset" @click="choose('B5')">复位</button>
    </div>
    <div class="tabs" role="group" aria-label="选择讲解">
      <button v-for="(label,key) in {B5:'原讲解',B6:'更正说明'}" :key="key" type="button" :aria-pressed="clip===key" @click="choose(key)">{{ label }}</button>
    </div>
    <label>在转写里逐字查找
      <input v-model="query" aria-label="查找引文" type="text" maxlength="90" autocomplete="off" spellcheck="false">
    </label>
    <div class="samples" role="group" aria-label="试试这些引文">
      <button v-for="example in samples" :key="example" type="button" :aria-pressed="query===example" @click="query=example">{{ example }}</button>
    </div>
    <div class="source">
      <div class="line"><b>Whisper tiny 原始转写</b><span>{{ (record.frames[1]/record.rate).toFixed(3) }} 秒</span></div>
      <div class="transcript" lang="zh-Hant"><template v-for="(item,i) in fragments" :key="i"><mark v-if="item.hit">{{ item.value }}</mark><span v-else>{{ item.value }}</span></template></div>
      <div class="matches" role="status">
        <template v-if="!query">输入一段文字再查找。</template>
        <template v-else-if="!matches.length">转写中没有这段原文。请再核对字形和上下文。</template>
        <template v-else>
          找到 {{ matches.length }} 处
          <span v-for="([a,b],i) in matches" :key="i">[{{ a }}, {{ b }})</span>
        </template>
      </div>
    </div>
    <button type="button" class="compare" :aria-expanded="revealed" @click="revealed=!revealed">
      {{ revealed ? '收起听核文字' : '对照整段听核文字' }}
    </button>
    <div v-if="revealed" class="reference">
      <b>人工对照原声确认的讲解</b>
      <div class="reference-text">{{ record.reference }}</div>
      <div class="tip">{{ clip==='B5' ? '留意 9 后面的两个字。缩短引文，可能刚好把错误藏起来。' : '更正的是有充分依据的回答数。看一看转写中“期”所在的位置。' }}</div>
    </div>
    <div class="basis">可回查的是整段录音 [0, {{ record.frames[1] }}) 采样帧。上面查到的位置按字符计，没有逐词时间。</div>
  </section>
</template>

<style scoped>
.evidence-transcript{margin:1.5rem 0;border:1px solid var(--vp-c-divider);border-radius:12px;padding:clamp(14px,3vw,24px);font-size:15px;line-height:1.65;overflow-wrap:anywhere;font-variant-numeric:tabular-nums}
.header,.line,.samples,.tabs,.matches{display:flex;align-items:center;flex-wrap:wrap;gap:6px}
.header,.line{justify-content:space-between}
.header strong{font-size:1.08em}
button,input{font:inherit;color:var(--vp-c-text-1)}
button{min-height:40px;padding:5px 10px;border:1px solid var(--vp-c-divider);border-radius:7px;font-size:14px}
button:focus-visible,input:focus-visible{outline:2px solid var(--vp-c-brand-1);outline-offset:3px}
button:hover{border-color:var(--vp-c-brand-1)}
.reset{color:var(--vp-c-brand-1);border:0;padding-right:0}
.tabs{margin:12px 0}
.tabs button{flex:1}
button[aria-pressed=true]{border-color:var(--vp-c-brand-1);color:var(--vp-c-brand-1);background:var(--vp-c-brand-soft);font-weight:600}
label,.basis,.line span{color:var(--vp-c-text-2);font-size:13px}
input{display:block;box-sizing:border-box;width:100%;font-size:16px;padding:8px 10px;margin:5px 0 10px;border-radius:6px;border:1px solid var(--vp-c-divider);background:var(--vp-c-bg)}
.samples button{min-height:36px;padding:4px 9px}
.source,.reference{margin:16px 0;padding:14px;background:var(--vp-c-bg-soft);border-radius:8px}
.transcript,.reference-text{font-size:16px;line-height:1.85;white-space:pre-wrap;margin:10px 0}
mark{background:#ffe19e;color:#4a3000;padding:2px 0;border-bottom:2px solid #be7800}
.matches,.tip{font-size:14px;padding-top:10px;border-top:1px solid var(--vp-c-divider)}
.matches span{font-family:var(--vp-font-family-mono);font-size:13px}
.compare{width:100%;color:var(--vp-c-brand-1);font-weight:600}
.basis{margin-top:14px}
</style>
