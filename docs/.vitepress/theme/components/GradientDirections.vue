<script setup>
import { computed, ref } from 'vue'
import net from '../../../../labs/193-microbatch-reduction/plan.json'
import { compareSteps } from '../utils/microbatch-directions.mjs'

const rate = 0.01
const start = [...net.first_weight.flat(), ...net.second_weight.flat()]
const examples = [
  ['原例', '11100011'], ['例甲', '01011101'], ['例乙', '11000100'],
  ['全选', '11111111'], ['清空', '00000000']
]
const bits = ref(examples[0][1])
const parameter = ref(3)
const methods = ['按位置', '按微批']
const labels = [net.first_weight, net.second_weight].flatMap((matrix, stage) =>
  matrix.flatMap((row,i) => row.map((_,j) => '第'+(stage+1)+'段 · 第'+(i+1)+'行第'+(j+1)+'列')))
const result = computed(() => compareSteps(net, bits.value, rate))
const magnitude = computed(() => Math.max(...result.value.gradients.map(g => Math.abs(g[parameter.value]))))
function toggle(i, event) {
  bits.value = bits.value.slice(0,i) + Number(event.target.checked) + bits.value.slice(i+1)
}
function bar(value) {
  const span = 49 * Math.abs(value) / (magnitude.value || 1)
  return { width:span+'%', left:(value<0 ? 50-span : 50)+'%' }
}
function signed(v) {
  return (v<0?'−':'+') + Math.abs(v).toFixed(6)
}
function fraction(slot,k) {
  const pair = result.value.divisors[slot]
  return pair ? '1/'+pair[k] : '—'
}
</script>

<template>
  <section class="direction" aria-label="八个位置的两种平均">
    <div class="presets">
      <button v-for="[title, pattern] in examples" :key="pattern" type="button"
              :aria-pressed="bits===pattern" @click="bits=pattern">{{ title }}</button>
    </div>
    <div class="ledger">
      <fieldset v-for="(_,i) in result.counts" :key="i">
        <legend>微批 {{ i }}</legend>
        <div class="pair">
          <label v-for="(j,side) in [2*i,2*i+1]" :key="j" :class="{kept:bits[j]==='1'}">
            <span class="pos">
              <input type="checkbox" :checked="bits[j]==='1'" @change="toggle(j,$event)"
                     :aria-label="'微批 '+i+(side?' 右侧':' 左侧')">{{ side?'右':'左' }}
            </span>
            <span v-for="(method,k) in methods" :key="k" class="share" :class="{batch:k}" :data-slot="j">
              <span class="sr">{{ method }}占</span>{{ fraction(j,k) }}
              <i v-if="result.divisors[j]" :style="{width:100/result.divisors[j][k]+'%'}"></i>
            </span>
          </label>
        </div>
      </fieldset>
    </div>
    <div class="key">
      <span>上行按位置</span><span>下行按微批</span>
    </div>
    <div aria-live="polite" class="status">
      <template v-if="result.total">
        <b>{{ result.total }}</b> 个有效位置，<b>{{ result.active }}</b> 个非空微批。
        12 个梯度分量中有 <b>{{ result.flip.length }}</b> 个变号。
      </template>
      <template v-else>没有有效位置，两种平均都没有定义。勾选任一位置再计算。</template>
    </div>
    <template v-if="result.total">
      <div class="probe">
        <label>查看权重
          <select v-model.number="parameter">
            <option v-for="(name,i) in labels" :key="name" :value="i">{{ name }}{{ result.flip.includes(i)?'（变号）':'' }}</option>
          </select>
        </label>
        <p class="description">新权重 = <strong class="initial">{{ start[parameter] }}</strong> − <span class="factor">{{ rate }} × 梯度</span></p>
        <div class="axis" aria-hidden="true"><span>梯度小于零</span><span>0</span><span>梯度大于零</span></div>
        <div v-for="(grad,k) in result.gradients" :key="k" class="grad" :class="{batch:k}">
          <div class="strip" aria-hidden="true"><i :style="bar(grad[parameter])"></i></div>
          <div class="reading">
            <b>{{ methods[k] }}</b>
            <span>梯度 <strong>{{ signed(grad[parameter]) }}</strong></span>
            <span>新权重 <strong>{{ result.updated[k][parameter].toFixed(6) }}</strong></span>
          </div>
        </div>
        <p class="description">两条色带共用一把尺，随所选权重缩放。完整梯度的夹角余弦为
          <strong class="cosine">{{ result.cosine.toFixed(5) }}</strong>。</p>
      </div>
      <p class="caption">从同一起点各走一步，步长 {{ rate }}</p>
      <div class="comparisons">
        <div v-for="(label,k) in methods" :key="label" class="objective" :class="{batch:k}">
          <b>{{ label }}算损失</b>
          <div><span>起点</span><strong>{{ result.before[k].toFixed(8) }}</strong></div>
          <div v-for="(row,i) in result.after" :key="i">
            <span>{{ methods[i] }}走</span>
            <strong :class="{rise:row[k]>result.before[k]}" :data-cell="i+'-'+k">
              <span class="sr">{{ row[k]>result.before[k]?'上升':'下降' }}</span><span aria-hidden="true">{{ row[k]>result.before[k]?'↑':'↓' }}</span>
              {{ row[k].toFixed(8) }}
            </strong>
          </div>
        </div>
      </div>
    </template>
  </section>
</template>

<style scoped>
.direction {
  --ink: #096556; --other:#6346ac; --warning:#ac3e17;
  --line:var(--vp-c-divider);
  container-type:inline-size;
  margin:1.4em 0; padding:clamp(10px,2vw,20px); border:1px solid var(--line);
  border-radius:10px; font-variant-numeric:tabular-nums; line-height:1.55;
}
.dark .direction { --ink:#70dec1; --other:#c1adff; --warning:#ffac84; }
.direction .batch { --tone:var(--other); }
.presets,.key,.reading { display:flex; flex-wrap:wrap; gap:.4em .8em; align-items:center; }
.presets { gap:.42em; }
.presets button {
  color:var(--vp-c-text-1); border:1px solid var(--line); padding:.28em .7em;
  border-radius:5px; background:var(--vp-c-bg); min-height:38px; font:inherit;
}
.presets button[aria-pressed="true"] { background:var(--vp-c-text-1); color:var(--vp-c-bg); }
.direction :is(input,button,select):focus-visible { outline:3px solid var(--vp-c-brand-1); outline-offset:2px; }
.presets button:hover { border-color:var(--ink); }
.ledger { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:.6em; margin-top:1em; }
.direction fieldset { padding:0; margin:0; border:none; min-width:0; }
.direction legend { margin:0; padding:0 0 .25em; font-size:.88em; font-weight:650; }
.pair { display:grid; grid-template-columns:1fr 1fr; gap:3px; }
.pair label { min-width:0; text-align:center; cursor:pointer; padding:.3em 0; border-radius:4px; background:var(--vp-c-bg-soft); }
.pair label.kept { background:color-mix(in srgb,var(--ink) 8%,var(--vp-c-bg)); }
.pos { display:flex; align-items:center; justify-content:center; gap:.18em; font-size:.85em; min-height:1.85em; }
.pos input { margin:0; width:1em; height:1em; appearance:auto; cursor:pointer; accent-color:var(--ink); }
.share { display:block; position:relative; font-size:.88em; color:var(--tone,var(--ink)); font-weight:650; padding:.16em 0; }
.share i { position:absolute; left:0; bottom:0; height:3px; background:currentColor; }
.key { font-size:.9em; padding-top:.75em; }
.key span:first-child { color:var(--ink); }
.key span:last-child { color:var(--other); }
.key span::before { content:''; display:inline-block; width:1.25em; height:3px; background:currentColor; margin-right:.35em; vertical-align:middle; }
.status { margin-top:.45em; }
.probe { border-block:1px solid var(--line); padding:.9em 0; margin:1em 0 .75em; }
.probe label { display:flex; flex-wrap:wrap; align-items:center; gap:.4em .8em; font-weight:600; }
.probe select { min-width:0; max-width:100%; padding:.35em .4em; font:inherit; font-size:.9em;
  appearance:auto; color:inherit; background:var(--vp-c-bg); border:1px solid var(--line); border-radius:4px; }
.axis { display:grid; grid-template-columns:1fr auto 1fr; color:var(--vp-c-text-2); margin-top:1em; font-size:.82em; }
.axis span:last-child { text-align:right; }
.grad { margin:.5em 0 .75em; }
.strip { height:.7em; position:relative; background:var(--vp-c-bg-soft); }
.strip::after { content:''; position:absolute; left:50%; top:-3px; bottom:-3px; width:1px; background:var(--vp-c-text-2); }
.strip i { display:block; position:absolute; top:0; bottom:0; background:var(--tone,var(--ink)); }
.reading { margin-top:.35em; font-size:.9em; }
.reading b,.objective b { color:var(--tone,var(--ink)); }
.reading span,.direction strong,.factor { white-space:nowrap; }
.direction .description { margin:.5em 0 0; color:var(--vp-c-text-2); }
.direction .caption { margin:0 0 .6em; font-weight:650; }
.comparisons { display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,15em),1fr)); gap:1em; }
.objective { border-top:3px solid var(--tone,var(--ink)); padding-top:.4em; }
.objective div { display:flex; gap:.1em .5em; justify-content:space-between; flex-wrap:wrap; padding-top:.28em; }
.objective .rise { color:var(--warning); }
.sr { position:absolute; clip-path:inset(50%); width:1px; height:1px; overflow:hidden; white-space:nowrap; }
@container (max-width: 31em) {
  .ledger { grid-template-columns:repeat(2,minmax(0,1fr)); }
  .reading { display:grid; grid-template-columns:auto 1fr; gap:.14em .5em; }
  .reading span { grid-column:2; }
  .reading b { grid-column:1; grid-row:1; }
}
@container (max-width: 21em) {
  .presets { display:grid; grid-template-columns:repeat(5,1fr); gap:.25em; }
  .presets button { padding:.3em .1em; }
}
@container (max-width: 13.5em) {
  .presets { grid-template-columns:repeat(3,1fr); }
  .reading { display:flex; gap:.1em; flex-direction:column; align-items:flex-start; }
  .probe select {font-size:.8em;}
  .objective div { display:grid; gap:0; }
  .objective div > span { font-size:.87em; color:var(--vp-c-text-2); }
}
@container (max-width: 9.5em) {
  .ledger { grid-template-columns:1fr; }
}
</style>
