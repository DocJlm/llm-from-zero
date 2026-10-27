<script setup>
import {computed,ref,useId} from 'vue'
import {PATTERNS,VALUES,reuse} from '../utils/index-reuse.mjs'
const uid=useId(),pattern=ref('FSFSFSFS'),result=computed(()=>reuse(pattern.value))
function toggle(i){const chars=[...pattern.value];chars[i]=chars[i]==='F'?'S':'F';pattern.value=chars.join('')}
const n=x=>x.toFixed(6)
</script>

<template>
  <section class="index-lab" data-index-reuse :aria-labelledby="uid+'-title'">
    <header><span>索引复用工作台</span><small>8层、4个历史位置的原创示意</small></header>
    <h3 :id="uid+'-title'">这层沿用谁选的两个位置？</h3>
    <p>F层重新选位置，S层沿用最近的F层。各层原本想选的位置由示意表给定；本层仍用自己的注意力权重计算输出，不是复用上一层的输出。</p>
    <div class="index-presets"><button v-for="item in PATTERNS" :key="item.id" type="button" :data-pattern="item.id" @click="pattern=item.pattern">{{item.label}}</button></div>
    <div class="index-switches" role="group" aria-label="逐层切换是否计算索引"><button v-for="(kind,i) in pattern" :key="i" type="button" :disabled="i===0" :aria-pressed="kind==='F'" :aria-label="'第'+(i+1)+'层：'+(kind==='F'?'计算索引':'复用索引')" @click="toggle(i)"><span>{{i+1}}</span><b>{{kind}}</b></button></div>
    <p class="index-note">第1层固定为F，先产生可复用的索引。四个位置的V值分别是[{{VALUES.join(', ')}}]；只是标量例子，不是GLM激活值。</p>
    <div class="index-metrics" aria-live="polite"><div><span>实际计算索引</span><strong><b data-value="full">{{result.full}}</b> / 8层</strong></div><div><span>局部输出改变</span><strong><b data-value="changed">{{result.changed}}</b> / 8层</strong></div></div>
    <div class="index-scroll" role="region" tabindex="0" aria-label="八层索引来源和局部输出对照，可横向滚动"><table><caption>位置从0编号，层从1编号；这里只比较每层给定输入的局部输出，不推算真实模型任务分数。</caption><thead><tr><th scope="col">层</th><th scope="col">索引来源</th><th scope="col">原选位置</th><th scope="col">实际位置</th><th scope="col">原局部输出</th><th scope="col">复用后输出</th></tr></thead><tbody><tr v-for="r in result.rows" :key="r.layer" :data-layer="r.layer"><th scope="row">{{r.layer+1}} · {{r.kind}}</th><td data-col="anchor">第{{r.anchor+1}}层</td><td data-col="own">[{{r.own.join(', ')}}]</td><td data-col="indices">[{{r.indices.join(', ')}}]</td><td data-col="baseline">{{n(r.baseline)}}</td><td data-col="actual">{{n(r.actual)}}</td></tr></tbody></table></div>
    <p class="index-condition" data-value="condition">{{result.changed===0?'本例这些层恰好选中相同位置，所以能省索引且局部输出不变；不是所有模型都如此。':'复用范围跨过了选择变化的位置，局部输出随之改变。少算索引不自动保证质量相同。'}} 最大局部差 <strong data-value="max-error">{{n(result.maxError)}}</strong>。</p>
    <p class="index-note">注意：不同层之间的输出本来就可不同。这里核的是“同一层原来怎样算，与改用索引后怎样算”。真实模型中，上游改动还会传到下游，需要校准损失和任务评测。</p>
    <button type="button" @click="pattern='FSFSFSFS'">恢复相邻两层共享</button>
  </section>
</template>

<style scoped>
.index-lab{margin:2rem 0;padding:1.25rem;border:1px solid var(--vp-c-divider);border-radius:16px;background:var(--vp-c-bg-soft);color:var(--vp-c-text-1);min-width:0}.index-lab header{display:flex;justify-content:space-between;gap:.6rem;flex-wrap:wrap;font-size:.8rem;color:var(--vp-c-text-2)}.index-lab header span{font-weight:700;letter-spacing:.08em}.index-lab h3{margin:.8rem 0!important;font-size:1.35rem}.index-lab p{line-height:1.75}.index-presets{display:flex;gap:.4rem;flex-wrap:wrap;margin:1rem 0}.index-lab button{font:inherit;font-size:.85rem;color:var(--vp-c-text-1);border:1px solid var(--vp-c-divider);border-radius:7px;background:var(--vp-c-bg);padding:.45rem .65rem;cursor:pointer}.index-lab button:hover:enabled{border-color:var(--vp-c-brand-1)}.index-switches{display:grid;grid-template-columns:repeat(8,minmax(0,1fr));gap:.35rem}.index-switches button{padding:.3rem}.index-switches button[aria-pressed=true]{background:var(--vp-c-brand-soft);border-color:var(--vp-c-brand-1)}.index-switches button:disabled{cursor:default}.index-switches span,.index-switches b{display:block}.index-switches span{font-size:.7rem;color:var(--vp-c-text-2)}.index-switches b{font-size:1.1rem}.index-lab :is(button,.index-scroll):focus-visible{outline:3px solid var(--vp-c-brand-1);outline-offset:3px}.index-note{font-size:.8rem;color:var(--vp-c-text-2)}.index-metrics{display:grid;grid-template-columns:1fr 1fr;gap:.6rem;margin:1rem 0}.index-metrics>div{padding:.75rem;border-radius:8px;background:var(--vp-c-bg)}.index-metrics span,.index-metrics strong{display:block}.index-metrics span{font-size:.8rem;color:var(--vp-c-text-2)}.index-metrics strong{margin-top:.35rem;font-size:1.15rem}.index-scroll{max-width:100%;overflow:auto;border:1px solid var(--vp-c-divider);border-radius:8px}.index-scroll table{display:table;width:100%;min-width:520px;margin:0;font-size:calc(var(--ev-table-unit) * 12.8);border-collapse:collapse}.index-scroll caption{padding:.65rem;text-align:left;line-height:1.6;color:var(--vp-c-text-2)}.index-scroll td,.index-scroll th{min-width:0;white-space:nowrap;padding:.55rem .45rem;text-align:right;font-variant-numeric:tabular-nums}.index-scroll th:first-child{text-align:left}.index-condition{border-left:3px solid var(--vp-c-brand-1);background:var(--vp-c-bg);padding:.75rem;overflow-wrap:anywhere}@media(max-width:600px){.index-lab{padding:.8rem}.index-switches{grid-template-columns:repeat(4,minmax(0,1fr))}.index-metrics{grid-template-columns:1fr}}
</style>
