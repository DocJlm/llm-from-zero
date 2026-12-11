<script setup>
import { computed, ref } from 'vue'
import rows from '../../../../labs/77-affine-quantization/scale-cases.json'

const exponent = ref(10)
const row = computed(() => rows.find(r => r.power === exponent.value))
const overflow = computed(() => row.value.binary16.multiplier === 'inf')
</script>

<template>
  <section class="scale-range" aria-label="量化乘数的精度对照">
    <label>缩小到原来的
      <select v-model.number="exponent">
        <option v-for="r in rows" :key="r.power" :value="r.power">1 / {{ 2**r.power }}</option>
      </select>
    </label>
    <div aria-live="polite" aria-atomic="true">
      <div class="inputs">输入的三个数
        <b><span v-for="(value, i) in row.values" :key="i">{{ value }}{{ i + 1 < row.values.length ? '，' : '' }}</span></b>
      </div>
      <div class="paths">
        <div class="path" v-for="(key,i) in ['binary16','binary32']" :key="key" :data-format="key">
          <strong>{{ i===0 ? '半精度乘数' : '单精度乘数' }}</strong>
          <b class="multiplier" :class="{bad:i===0 && overflow}">{{ i===0 && overflow ? '＋∞（溢出）' : row[key].multiplier }}</b>
          <span>取整、限幅后的编号</span>
          <div class="codes"><b v-for="(c,j) in row[key].codes" :key="j">{{ c }}</b></div>
          <span>第一个数还原为</span>
          <b class="decoded">{{ row[key].decoded[0] }}</b>
        </div>
      </div>
      <div class="check">用精确步长 {{ row.step }} 计算，编号为 {{ row.exact.join('，') }}。</div>
      <div class="answer">{{ overflow
        ? '半精度这一路在取整前就超出了范围。三个有限编号再除以无穷，数值都回到零。'
        : '两路都能放下这个乘数。现在比较还原值和原值，编号相同仍然可能有舍入误差。' }}</div>
    </div>
  </section>
</template>

<style scoped>
.scale-range {
  container-type:inline-size; margin:1.25em 0; padding:.95em 0;
  border-block:1px solid var(--vp-c-divider);line-height:1.6;
  font-size:var(--ev-doc-font-size,16px);font-variant-numeric:tabular-nums;
}
label {display:flex;align-items:center;flex-wrap:wrap;gap:.55em;font-weight:600;}
select {
  font:inherit; appearance:auto; background:var(--vp-c-bg);color:var(--vp-c-text-1);
  padding:.3em .55em;border:1px solid var(--vp-c-divider);border-radius:.3em;
}
select:focus-visible {outline:2px solid var(--vp-c-brand-1);outline-offset:.16em;}
.inputs {padding:.55em 0;}
.inputs b {display:block;font-weight:500;}
.inputs b span {display:inline-block;max-width:100%;overflow-wrap:anywhere;}
.paths {display:grid;grid-template-columns:1fr 1fr;gap:.65em;}
.path {display:grid;gap:.28em;padding:.7em;border:1px solid var(--vp-c-divider);border-radius:.32em;}
.path span {color:var(--vp-c-text-2);font-size:.93em;}
.multiplier {font-size:1.16em;color:var(--vp-c-brand-1);}
.bad {color:var(--vp-c-red-1);}
.codes {display:grid;grid-template-columns:repeat(3,1fr);gap:.32em;}
.codes b {background:var(--vp-c-bg-soft);padding:.18em .1em;text-align:center;}
.check {margin:.75em 0 .45em;}
.answer {padding:.6em .7em;background:var(--vp-c-bg-soft);}
@container (max-width:32em) { .paths {grid-template-columns:1fr;} }
</style>
