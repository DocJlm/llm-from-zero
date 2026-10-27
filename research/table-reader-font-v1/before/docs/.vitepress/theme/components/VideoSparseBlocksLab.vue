<script setup>
import { computed, ref, useId } from 'vue'
import { mergeBlocks } from '../utils/video-conditions.mjs'
const uid = useId(), query = ref(1), width = ref(3), selected = ref([1,3,5]), rule = ref('union')
const s = computed(() => mergeBlocks(query.value, width.value, selected.value))
const chosen = computed(() => s.value[rule.value])
const list = xs => xs.length ? `{${xs.join(', ')}}` : '∅（空集）'
function toggle(i) { selected.value = selected.value.includes(i) ? selected.value.filter(x => x!==i) : [...selected.value,i] }
function reset() { query.value=1;width.value=3;selected.value=[1,3,5];rule.value='union' }
</script>
<template>
 <section class="branch-lab video-sparse" data-video-sparse :aria-labelledby="uid+'-title'">
  <header><span>02 / 数清可读的块</span><small>手选集合 · 一维切片</small></header>
  <h3 :id="uid+'-title'">“附近”与“选中”，取并集还是交集？</h3>
  <p>把9个视频块排成一行。动态集合D由你点选；局部窗口W跟随查询块。观察两种合并规则留下哪些键。</p>
  <div class="branch-controls"><label :for="uid+'-query'">当前查询块：{{query}}<input :id="uid+'-query'" data-control="query" v-model.number="query" type="range" min="0" max="8" step="1"></label><label :for="uid+'-width'">局部窗口大小<select :id="uid+'-width'" data-control="width" v-model.number="width"><option v-for="n in [1,3,5]" :key="n" :value="n">{{n}} 个块</option></select></label><label :for="uid+'-rule'">展示的合并规则<select :id="uid+'-rule'" data-control="rule" v-model="rule"><option value="union">代码：D ∪ W，并集</option><option value="intersection">论文第20行：D ∩ W，交集</option></select></label></div>
  <div class="block-line"><b>动态集合 D（可点选）</b><div class="blocks" role="group" aria-label="动态选择的键块"><button v-for="n in 9" :key="n" :data-block="n-1" :aria-pressed="selected.includes(n-1)" @click="toggle(n-1)">{{n-1}}</button></div></div>
  <div class="block-line"><b>局部窗口 W</b><div class="blocks" aria-label="局部窗口块"><span v-for="n in 9" :key="n" :class="{window:s.window.includes(n-1)}">{{n-1}}<small>{{s.window.includes(n-1)?'窗口':'—'}}</small></span></div></div>
  <div class="block-line"><b>当前可读取的键</b><div class="blocks" aria-label="合并结果"><span v-for="n in 9" :key="n" :class="{chosen:chosen.includes(n-1)}">{{n-1}}<small>{{chosen.includes(n-1)?'可读':'禁止'}}</small></span></div></div>
  <div class="branch-metrics" aria-live="polite"><div><span>并集保留</span><strong data-value="union-count">{{s.union.length}} / 9</strong></div><div><span>交集保留</span><strong data-value="intersection-count">{{s.intersection.length}} / 9</strong></div><div><span>当前规则</span><strong>{{rule==='union'?'代码 OR':'论文 AND'}}</strong></div></div>
  <p class="branch-condition" aria-live="polite">D = <b data-value="dynamic">{{list(s.dynamic)}}</b><br>W = <b data-value="window">{{list(s.window)}}</b><br>当前可读 = <b data-value="allowed">{{list(chosen)}}</b></p>
  <p>把查询拖到0或8。窗口会向内部移，仍保留{{width}}个块；它没有在边缘被截成半个窗口。清空D后，并集仍保留W，交集则为空。</p>
  <p class="branch-note">固定源码使用OR，论文Algorithm 1第20行写AND。这是证据差异，不将其中一条悄悄改写成另一条。此处窗口已与固定源码的一维特例核对；动态集合是手选的，没有计算QK重要性、文字/padding块或GPU稀疏内核，也不能据保留数量推断速度。</p>
  <div class="branch-actions"><button @click="selected=[]">清空动态集合</button><button @click="reset">恢复这页的起点</button></div>
 </section>
</template>
<style scoped>
.video-sparse{--ink:#8a511e;border-top:3px solid var(--ink)}.dark .video-sparse{--ink:#f0ba87}.block-line{margin:1rem 0}.block-line>b{font-size:.85rem}.blocks{display:grid;grid-template-columns:repeat(9,minmax(0,1fr));gap:.3rem;margin-top:.5rem}.blocks>span,.blocks>button{padding:.5rem .1rem;text-align:center;background:var(--vp-c-bg);border:1px solid var(--vp-c-divider);border-radius:5px;font-size:.9rem;min-width:0}.blocks small{display:block;font-size:.65rem;line-height:1.8}.blocks .window{border:2px dashed var(--ink)}.blocks .chosen{background:var(--vp-c-brand-soft);border:2px solid var(--ink);font-weight:700}.video-sparse .branch-condition{font-family:var(--vp-font-family-mono);font-size:.85rem}@media(max-width:500px){.blocks{gap:.15rem}.blocks>span,.blocks>button{font-size:.78rem}.blocks small{font-size:.58rem;writing-mode:vertical-rl;margin:.25rem auto 0}}
</style>
