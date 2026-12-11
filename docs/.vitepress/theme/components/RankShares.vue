<script setup>
import { computed, ref } from 'vue'
import records from '../data/rank-shares.json'

const titles = [
  '一端全空', '三对一', '三对二', '两对三', '末批都空', '全部有效', '两端全空'
]
const methods = ['按位置', '按微批', '按进程']
const selected = ref(0)
const rule = ref(2)
const example = computed(() => records[selected.value])
const row = computed(() => example.value.rows[rule.value])
const number = x => (x < 0 ? '−' : '') + Math.abs(x).toFixed(8)
const fraction = s => {
  const [a,b=1] = s.split('/').map(Number)
  return a/b
}
const unused = computed(() => rule.value === 2 && example.value.counts.includes(0))
</script>

<template>
  <section class="shares" aria-label="两份副本怎样分到权重">
    <div class="controls">
      <label>有效目标分布
        <select v-model.number="selected">
          <option v-for="(r,i) in records" :key="r.bits" :value="i">{{ titles[i] }}（{{ r.counts.join('、') }}）</option>
        </select>
      </label>
      <label>怎样平均
        <select v-model.number="rule">
          <option v-for="(s,i) in methods" :key="s" :value="i">{{ s }}</option>
        </select>
      </label>
    </div>
    <div class="lanes">
      <div v-for="(n,r) in example.counts" :key="r" class="lane" :class="{second:r}">
        <div class="caption"><b>进程 {{ r }}</b><span>{{ n }} 个有效</span></div>
        <div class="pairs">
          <div v-for="j in [2*r,2*r+1]" :key="j">
            <span>微批 {{ j }}</span>
            <div class="slots">
              <span v-for="k in [2*j,2*j+1]" :key="k" class="slot" :class="{on:example.bits[k]==='1'}">
                {{ row?.divisors[k] ? '1/'+row.divisors[k] : '—' }}
              </span>
            </div>
          </div>
        </div>
        <div class="sub" v-if="row">合计 <strong>{{ row.shares[r] }}</strong></div>
      </div>
    </div>
    <div aria-live="polite">
      <template v-if="row">
        <div class="bar" aria-hidden="true">
          <i v-for="(share,i) in row.shares" :key="i" :style="{width:100*fraction(share)+'%'}"></i>
        </div>
        <p v-if="unused" class="hint">斜纹的一半分给了没有目标的进程。它贡献零，这一半没有转给另一端。</p>
        <p v-else class="hint">有颜色的部分合起来正好是一整份。横线表示该位置不计分。</p>
        <div class="times">
          <div>
            <b>第一次反向后</b>
            <span v-for="(v,i) in row.early" :key="i">进程 {{ i }} <strong class="early">{{ number(v) }}</strong></span>
          </div>
          <div>
            <b>第二次反向并同步后</b>
            <span>两端相同</span>
            <strong class="final">{{ number(row.first) }}</strong>
          </div>
        </div>
        <p class="hint">读数取第一段的第一项梯度。第一次只在本地累积，第二次还加入了各自的后一批。</p>
      </template>
      <p v-else class="empty">两端共同数出零个有效目标。这一轮跳过反向，没有可报告的平均梯度。</p>
    </div>
  </section>
</template>

<style scoped>
.shares {
  --left:#006b60; --right:#6847a5;
  border-block:2px solid var(--vp-c-divider); margin:1.5em 0; padding:1em 0;
  font-variant-numeric:tabular-nums; line-height:1.55; container-type:inline-size;
}
.dark .shares { --left:#73dfc8; --right:#c3acff; }
.controls,.lanes,.times { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:1em; }
.controls label { display:grid; gap:.25em; font-weight:600; min-width:0; }
.controls select {
  width:100%; min-width:0; font:inherit; padding:.35em; color:inherit; border-radius:5px;
  background:var(--vp-c-bg); appearance:auto; border:1px solid var(--vp-c-divider);
}
.controls select:focus-visible { outline:3px solid var(--vp-c-brand-1); outline-offset:2px; }
.lanes { margin-top:1.1em; }
.lane { --tone:var(--left); border-top:3px solid var(--tone); padding-top:.4em; }
.lane.second { --tone:var(--right); }
.caption,.sub,.times span { display:flex; flex-wrap:wrap; justify-content:space-between; align-items:baseline; gap:.25em; }
.caption b,.sub strong { color:var(--tone); }
.caption span,.pairs,.hint { color:var(--vp-c-text-2); font-size:.91em; }
.pairs { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:.65em; margin:.5em 0; text-align:center; }
.slots { display:grid; grid-template-columns:1fr 1fr; gap:3px; margin-top:.25em; }
.slot { padding:.48em 0; background:var(--vp-c-bg-soft); border-radius:3px; }
.slot.on { background:color-mix(in srgb,var(--tone) 11%,var(--vp-c-bg)); color:var(--tone); font-weight:700; }
.bar { display:flex; height:14px; margin-top:.7em; border-radius:3px; overflow:hidden;
  background:repeating-linear-gradient(-45deg,var(--vp-c-divider) 0 3px,transparent 3px 7px); }
.bar i:first-child { background:var(--left); }
.bar i:last-child { background:var(--right); }
.shares .hint { margin:.5em 0 0; }
.times { margin-top:1em; padding:.8em; background:var(--vp-c-bg-soft); }
.times div { display:grid; gap:.12em; min-width:0; }
.times strong { white-space:nowrap; }
.times div:last-child { border-left:1px solid var(--vp-c-divider); padding-left:1em; }
.times .final { font-size:1.15em; }
.shares .empty { margin:.75em 0 0; }
@container (max-width: 29em) {
  .controls,.lanes,.times { grid-template-columns:minmax(0,1fr); gap:.75em; }
  .times div:last-child { border-left:none; border-top:1px solid var(--vp-c-divider); padding:.65em 0 0; }
}
@container (max-width: 13em) {
  .controls select { font-size:.86em; }
  .pairs { font-size:.85em; gap:.4em; }
}
</style>
