<script setup>
import {computed,ref,useId} from 'vue'
import {klExample,showNumber} from '../utils/translation-lab.mjs'
const uid=useId(),percent=ref(98),direction=ref('reverse'),result=computed(()=>klExample(percent.value))
const value=computed(()=>direction.value==='reverse'?result.value.reverse:result.value.forward)
const labels=['候选词甲','候选词乙','候选词丙']
</script>
<template>
 <section class="branch-lab translation-kl" data-translation-kl :aria-labelledby="uid+'-title'">
  <header><span>02 / 固定前缀，改变下一词概率</span><small>三候选算术 · 自然对数</small></header>
  <h3 :id="uid+'-title'">学生只学一种译法，会付出多大代价</h3>
  <p>教师给甲和乙各49%、丙2%。学生始终给丙1%，你来分配其余99%。这只比较一个固定前缀；学生是否访问这个前缀，是另一个问题。</p>
  <div class="branch-controls"><label :for="uid+'-p'">学生给甲的概率：{{percent}}%<input :id="uid+'-p'" v-model.number="percent" data-control="kl-probability" type="range" min="1" max="98" step="1"></label><label :for="uid+'-direction'">选择加权方向<select :id="uid+'-direction'" v-model="direction" data-control="kl-direction"><option value="reverse">学生加权：KL(S‖T)</option><option value="forward">教师加权：KL(T‖S)</option></select></label></div>
  <div class="distribution-rows" role="img" :aria-label="`教师49%、49%、2%；学生${percent}%、${99-percent}%、1%`">
   <div v-for="(label,i) in labels" :key="label"><b>{{label}}</b><div class="prob-row"><span>教师 {{Math.round(result.teacher[i]*100)}}%</span><i class="teacher" :style="{width:result.teacher[i]*100+'%'}"></i></div><div class="prob-row"><span>学生 {{Math.round(result.student[i]*100)}}%</span><i class="student" :style="{width:result.student[i]*100+'%'}"></i></div></div>
  </div>
  <dl class="kl-metrics" aria-live="polite"><div :class="{chosen:direction==='reverse'}"><dt>KL(S‖T)</dt><dd data-value="kl-reverse">{{showNumber(result.reverse)}}</dd></div><div :class="{chosen:direction==='forward'}"><dt>KL(T‖S)</dt><dd data-value="kl-forward">{{showNumber(result.forward)}}</dd></div></dl>
  <p class="branch-condition" aria-live="polite" data-value="kl-explanation">当前代价{{showNumber(value)}} nats。{{direction==='reverse'?'学生概率作权重：常生成而教师不认可的词，代价更大。':'教师概率作权重：教师认可而学生几乎忽略的词，惩罚更突出。'}}</p>
  <p class="branch-note">甲98%时，学生几乎忽略教师同样认可的乙，两个方向分别约0.6334与1.5812。滑块不产生训练曲线，也不能证明哪种方向普遍更好；这里不使用零概率，以便直接读有限数值。</p>
  <div class="branch-actions"><button @click="percent=98;direction='reverse'">学生几乎只选甲</button><button @click="percent=49;direction='forward'">学生保留甲和乙</button></div>
 </section>
</template>
<style scoped>
.translation-kl{border-top:3px solid #a26a32}.distribution-rows{display:grid;gap:1rem;margin:1rem 0}.distribution-rows>div{background:var(--vp-c-bg);padding:.75rem;border-radius:7px}.distribution-rows b{font-size:.85rem}.prob-row{position:relative;min-height:28px;margin-top:.35rem;background:var(--vp-c-bg-soft);isolation:isolate}.prob-row span{position:relative;z-index:1;font-size:.76rem;line-height:28px;padding-left:.4rem}.prob-row i{position:absolute;inset:0 auto 0 0;z-index:0;opacity:.23;min-width:2px}.teacher{background:#267b80}.student{background:#bd783a}.kl-metrics{display:grid;grid-template-columns:1fr 1fr;gap:.7rem;margin:1rem 0}.kl-metrics>div{padding:.8rem;border:1px solid var(--vp-c-divider);border-radius:8px;background:var(--vp-c-bg)}.kl-metrics .chosen{border-color:var(--vp-c-brand-1);box-shadow:inset 0 -3px var(--vp-c-brand-1)}.kl-metrics dt{font-size:.85rem}.kl-metrics dd{margin:.5rem 0 0;font-size:1.5rem;font-variant-numeric:tabular-nums}
</style>
