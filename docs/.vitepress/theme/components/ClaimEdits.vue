<script setup>
import { ref, computed, watch } from 'vue'
import samples from '../data/claim-edits.json'
import { edits, labels, facts, feedback } from '../utils/claim-edits.mjs'
const choice=ref('wrong_text_number'), guess=ref('')
const record=computed(()=>samples.find(r=>r.example===choice.value))
const answer=computed(()=>guess.value?feedback(record.value,guess.value):null)
watch(choice,()=>{guess.value=''})
function reset(){ choice.value='wrong_text_number'; guess.value='' }
</script>

<template>
  <section class="claim-edits" aria-label="预测数值检查结果">
    <header><strong>改完以后，程序会怎么判？</strong><button type="button" @click="reset">复位</button></header>
    <label>选择一份对照记录
      <select v-model="choice">
        <option v-for="r in samples" :value="r.example" :key="r.example">{{ r.id }} · {{ edits[r.example][0] }}</option>
      </select>
    </label>
    <div class="sentence">{{ record.text }}</div>
    <div class="note">待辨错的作者例句。下面是程序实际收到的 {{ record.checks.length }} 项数值。</div>
    <div class="values" v-for="c in record.checks" :key="c.fact">
      <span>{{ facts[c.fact] }}</span><code>{{ JSON.stringify(c.expected) }}</code>
    </div>
    <div class="options" role="group" aria-label="预测程序的数值判断">
      <button v-for="(name,k) in labels" :key="k" type="button" :aria-pressed="guess===k"
        :data-guess="k" @click="guess=k">{{ name }}</button>
    </div>
    <div aria-live="polite">
      <div v-if="answer" class="feedback">
        <strong>{{ answer.same?'预测一致':'再看检查项' }} · {{ answer.status }}</strong>
        <div>{{ answer.reason }}</div>
        <div v-for="c in record.checks.filter(x=>!x.matched)" :key="c.fact" class="mismatch">
          {{ facts[c.fact] }}的记录值为 <code>{{ JSON.stringify(c.actual) }}</code>
        </div>
        <div class="note">这是保存的程序结果。中文部分由作者讲评。</div>
      </div>
      <div v-else class="note">选一个判断，查看这份副本的实测结果。</div>
    </div>
  </section>
</template>

<style scoped>
.claim-edits { --ink:#235d92; --tint:#ebf4fc; --edge:var(--vp-c-divider); margin:24px 0; padding:clamp(11px,3vw,22px); font-size:15px; line-height:1.8; container-type:inline-size; border:1px solid var(--edge); border-top:3px solid var(--ink); border-radius:6px; background:var(--vp-c-bg); }
.dark .claim-edits { --ink:#9ecbf8; --tint:#223548; }
header,.values { display:flex; align-items:center; justify-content:space-between; gap:8px; }
header strong { font-size:18px; }
button,select { min-height:44px; font:inherit; cursor:pointer; color:var(--vp-c-text-1); background:var(--vp-c-bg); border:1px solid var(--edge); border-radius:5px; padding:6px; }
header button { white-space:nowrap; color:var(--ink); }
label { display:block; margin:14px 0; font-weight:600; }
select { display:block; width:100%; margin-top:6px; font-weight:400; font-size:14px; appearance:auto; }
button:focus-visible,select:focus-visible { outline:3px solid var(--ink); outline-offset:2px; }
.sentence { padding:14px; border-left:3px solid var(--ink); background:var(--vp-c-bg-soft); overflow-wrap:anywhere; }
.note { color:var(--vp-c-text-2); margin-top:10px; font-size:14px; }
.values { padding:9px 0; border-bottom:1px solid var(--edge); flex-wrap:wrap; }
.claim-edits code { overflow-wrap:anywhere; white-space:normal; font-size:14px; }
.options { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:6px; margin:18px 0; }
.options button { padding:4px 1px; font-size:clamp(13px,4cqw,15px); }
.options button[aria-pressed=true] { color:var(--ink); border-color:var(--ink); background:var(--tint); font-weight:600; }
.feedback { padding:14px; background:var(--tint); }
.feedback strong { color:var(--ink); display:block; margin-bottom:6px; }
.mismatch { padding-top:10px; }
@container (max-width:360px) { .values { gap:2px; align-items:start; flex-direction:column; } }
</style>
