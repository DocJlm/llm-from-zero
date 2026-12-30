<script setup>
import { computed, ref } from 'vue'
import saved from '../data/vq-positions.json'
import script from '../../../../labs/109-latent-image-generation/b_vq_positions.py?raw'
import { compareCodes } from '../utils/vq-positions.mjs'

const code = ref(55)
const cursor = ref(9)
const trial = ref(1)
const grid = computed(() => compareCodes(saved.grids, code.value))
const selected = computed(() => grid.value.cells[cursor.value])
const swap = computed(() => saved.trials[trial.value])
const symbols = ['·','甲','乙','双']
const download = 'data:text/plain;charset=utf-8,'+encodeURIComponent(script)
function move(event, i) {
  const offset = {ArrowUp:-8,ArrowDown:8,ArrowLeft:-1,ArrowRight:1}[event.key]
  if (!offset) return
  event.preventDefault()
  const to = i + offset
  if (to < 0 || to >= 64 || (Math.abs(offset) === 1 && (i >> 3) !== (to >> 3))) return
  cursor.value = to
  event.currentTarget.parentElement.children[to].focus()
}
</script>

<template>
  <section class="vq-positions" aria-label="两张图中相同编号的位置">
    <label>查找码本编号
      <select v-model.number="code">
        <option v-for="n in 64" :key="n" :value="n-1">{{ n-1 }}</option>
      </select>
    </label>
    <button type="button" class="reset" @click="code=55;cursor=9">回到 55</button>
    <div class="comparison">
      <div class="cells" role="group" aria-label="逐格查看甲乙两图的编号，可用方向键移动">
        <button v-for="(c,i) in grid.cells" :key="i" type="button" :data-mark="c.kind"
          :aria-label="'第 '+c.y+' 行第 '+c.x+' 列，甲 '+c.a+'，乙 '+c.b"
          :tabindex="cursor===i?0:-1" :aria-pressed="i===cursor"
          @click="cursor=i" @keydown="move($event,i)">{{ symbols[c.kind] }}</button>
      </div>
      <div>
        <p>甲是第一张图，乙是第二张图。双表示两图在这里都用了所选编号，点表示两图都没用。</p>
        <p class="counts" aria-live="polite">编号 {{ code }} 在甲图出现 {{ grid.first }} 次，在乙图出现 {{ grid.second }} 次。</p>
        <dl>
          <div v-for="(name,i) in ['都没用','只有甲','只有乙','两图都有']" :key="name">
            <dt>{{ name }}</dt><dd>{{ grid.counts[i] }}</dd>
          </div>
        </dl>
      </div>
    </div>
    <p role="status" class="detail">第 {{ selected.y }} 行第 {{ selected.x }} 列，甲图是 {{ selected.a }}，乙图是 {{ selected.b }}。行和列都从 0 数起。</p>
    <div class="decoder">
      <strong>只换甲图的两个位置</strong>
      <div class="swaps" role="group" aria-label="选择对照">
        <button v-for="(row,i) in saved.trials" :key="i" type="button" @click="trial=i" :aria-pressed="trial===i">55 和 {{ row.code }} 互换</button>
      </div>
      <p aria-live="polite" class="result">固定第 1 行第 1 列，和第 {{ swap.other[0] }} 行第 {{ swap.other[1] }} 列交换。{{ swap.changes }} 个格子的编号改变，解码输出的平均绝对差为 <b>{{ swap.mae.toFixed(6) }}</b>，最大绝对差为 <b>{{ swap.maximum.toFixed(6) }}</b>。</p>
      <details>
        <summary>用实验包复算这两次交换</summary>
        <p>解压上面的实验包，把 <a :href="download" download="b_vq_positions.py">b_vq_positions.py</a> 存入 <code>labs/109-latent-image-generation</code>。按包内说明安装 CPU 依赖，进入这个目录运行 <code>python -B b_vq_positions.py</code>。输出的 grids 是两张编号表，trials 是两次交换的记录。</p>
      </details>
    </div>
  </section>
</template>

<style scoped>
.vq-positions { margin:1.5rem 0; padding:clamp(.55rem,2vw,1rem); border:1px solid var(--vp-c-divider); border-radius:12px; font-variant-numeric:tabular-nums; overflow-wrap:anywhere; }
.vq-positions :is(select,button) { border:1px solid var(--vp-c-divider); border-radius:6px; background:var(--vp-c-bg); color:var(--vp-c-text-1); min-height:44px; font-size:1rem; padding:.3rem .75rem; }
.vq-positions select { background:var(--vp-c-bg-soft); }
.vq-positions :focus-visible { outline:2px solid var(--vp-c-brand-1); outline-offset:2px; }
.reset { margin:.3em 0 .3em .35em; }
.comparison { display:grid; gap:1rem; margin:1rem 0; align-items:center; }
.cells { display:grid; grid-template-columns:repeat(8,minmax(0,1fr)); gap:3px; max-width:23rem; width:100%; margin:auto; }
.cells button { min-height:0; aspect-ratio:1; font:600 clamp(13px,3vw,16px)/1 sans-serif; padding:0; }
.cells [data-mark="1"] { background:var(--vp-c-warning-soft);color:var(--vp-c-warning-1); }
.cells [data-mark="2"] { background:var(--vp-c-tip-soft);color:var(--vp-c-tip-1); }
.cells [data-mark="3"],.swaps [aria-pressed="true"] { background:var(--vp-c-brand-soft); color:var(--vp-c-brand-1); }
.cells [aria-pressed="true"],.swaps [aria-pressed="true"] { box-shadow:inset 0 0 0 2px currentColor; }
.vq-positions p { margin:.5rem 0; }
dl { margin:0; }
dl div { display:flex; justify-content:space-between; border-bottom:1px solid var(--vp-c-divider); }
dd { margin:0; font-weight:bold; }
.detail,.decoder { background:var(--vp-c-bg-soft); padding:.75rem; border-radius:8px; }
.swaps { display:flex; gap:.45rem; flex-wrap:wrap; margin:.7rem 0; }
.swaps button { flex:auto; }
summary { cursor:pointer; }
@media(min-width:735px){ .comparison { grid-template-columns:1.2fr 1fr; } }
</style>
