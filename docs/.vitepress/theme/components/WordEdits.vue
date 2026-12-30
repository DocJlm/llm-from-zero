<script setup>
import { computed,ref } from 'vue'
import units from '../data/transcript-units.json'
import { alignWords } from '../utils/word-edits.mjs'
const props=defineProps({sample:{type:String,required:true},condition:{type:String,required:true}})
const engine=ref('whisper')
const onlyErrors=ref(true)
const words=computed(()=>units[props.sample+'/'+props.condition])
const result=computed(()=>alignWords(words.value.reference,words.value[engine.value]))
const shown=computed(()=>result.value.script.filter(v=>!onlyErrors.value||v.op!=='equal'))
const label={equal:'相同',substitute:'替换',delete:'删除',insert:'插入'}
</script>

<template>
  <section class="word-edits" aria-label="逐词核对标准化转写">
    <strong>词错误数是怎样加出来的？</strong>
    <div class="models" role="group" aria-label="要核对的转写">
      <button type="button" :aria-pressed="engine==='whisper'" @click="engine='whisper'">Whisper tiny</button>
      <button type="button" :aria-pressed="engine==='ctc'" @click="engine='ctc'">wav2vec 2.0 CTC</button>
    </div>
    <div class="result" role="status" aria-atomic="true">
      <div class="counts">替换 {{ result.S }} ＋ 删除 {{ result.D }} ＋ 插入 {{ result.I }} ＝ {{ result.distance }}</div>
      <b v-if="result.N" class="rate">{{ result.distance }} / {{ result.N }} 个参考词 · WER {{ (100*result.wer).toFixed(1) }}%</b>
      <b v-else class="rate">参考为空，只报插入 {{ result.I }} 个词。WER 无定义。</b>
    </div>
    <label class="filter"><input type="checkbox" v-model="onlyErrors">只看有差异的词</label>
    <div v-if="shown.length" class="edits">
      <div class="head"><span>参考词</span><span>转写词</span><span>操作</span></div>
      <div class="word" v-for="v in shown" :key="String(v.ri)+'/'+v.hj" :class="v.op">
        <span lang="en"><small v-if="v.ri!==null">{{ v.ri+1 }}</small>{{ v.ref??'—' }}</span>
        <span lang="en"><small v-if="v.hj!==null">{{ v.hj+1 }}</small>{{ v.hyp??'—' }}</span>
        <b>{{ label[v.op] }}</b>
      </div>
    </div>
    <p v-else class="empty">{{ result.N?'这段的标准化词序列完全相同。':'参考和转写都没有词。' }}</p>
    <p class="note">两边的小号数字各自从 1 数。横线表示这一边没有配对的词。这里只比较标准化后的词序，不推断发音时刻。并列时优先沿对角线回溯，再选删除、插入。</p>
  </section>
</template>

<style scoped>
.word-edits { border-block:1px solid var(--vp-c-divider); padding:1em 0; margin-block:1em; overflow-wrap:anywhere; }
.models { display:flex; gap:.55em; flex-wrap:wrap; margin:.7em 0; }
button { flex:auto; padding:.35em .6em; min-height:44px; border:1px solid var(--vp-c-divider); border-radius:.4em; font:inherit; color:inherit; background:var(--vp-c-bg); cursor:pointer; }
button[aria-pressed=true] { border-color:var(--vp-c-brand-1); background:var(--vp-c-brand-soft); color:var(--vp-c-brand-1); }
:is(button,input):focus-visible { outline:2px solid var(--vp-c-brand-1); outline-offset:2px; }
.result { background:var(--vp-c-bg-soft); padding:.7em; border-radius:.35em; font-variant-numeric:tabular-nums; }
.result b { display:block; margin-top:.25em; }
.filter { display:flex; align-items:center; gap:.55em; padding:.5em 0; min-height:44px; cursor:pointer; }
input { appearance:auto; width:1.1em; height:1.1em; }
.edits { max-height:21em; overflow:auto; }
.head,.word { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)) 2.6em; gap:.45em; padding:.4em .15em; border-bottom:1px solid var(--vp-c-divider); }
.head { position:sticky; top:0; font-weight:600; background:var(--vp-c-bg); }
.word small { display:inline-block; margin-right:.4em; color:var(--vp-c-text-2); }
.word b { color:var(--vp-c-brand-1); }
.equal b,.note { color:var(--vp-c-text-2); font-weight:400; }
.note { font-size:.9em; margin-bottom:0; }
</style>
