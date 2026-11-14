<script setup>
import { computed, ref } from 'vue'
import recorded from '../../../../labs/167-seat-map-packing/reference.json'
import seatA from '../../../../labs/167-seat-map-packing/inputs/A.png'
import seatB from '../../../../labs/167-seat-map-packing/inputs/B.png'

const order = ref('AB')
const capacity = ref(32)
const occupied = ref(false)
const extra = ref(false)
const grids = { A: [[1,0,1,0],[0,1,1,0]], B: [[0,1],[0,0],[1,0],[1,1]] }
const pictures = { A: seatA, B: seatB }
const rows = computed(() => Array.from(order.value, name => ({
  name,
  seats: name === 'B' && occupied.value ? grids.B.map(row => row.map(() => 0)) : grids[name]
})))
const run = computed(() => recorded.rows.find(row =>
  row.order === order.value && row.window === capacity.value &&
  row.repaint_B === occupied.value && row.first_error === extra.value))
</script>

<template>
  <section class="seat-lab" aria-label="双图座位实验">
    <div class="seat-inputs">
      <label>图片顺序<select v-model="order"><option value="AB">A 在前</option><option value="BA">B 在前</option></select></label>
      <label>窗口位置<select v-model.number="capacity"><option v-for="n in [31,32,33]" :key="n" :value="n">{{ n }}</option></select></label>
      <label><input type="checkbox" v-model="occupied">B 全部占用</label>
      <label><input type="checkbox" v-model="extra">第一轮多报一个</label>
    </div>
    <div class="seat-maps">
      <figure v-for="grid in rows" :key="grid.name">
        <figcaption>图 {{ grid.name }} · {{ grid.seats.length }} 行</figcaption>
        <div class="seat-grid" role="img"
          :aria-label="'图 '+grid.name+'，每行空位数依次为 '+grid.seats.map(r=>r.reduce((a,b)=>a+b,0)).join('、')"
          :style="{gridTemplateColumns:'repeat('+grid.seats[0].length+',1fr)', backgroundImage:grid.name==='B' && occupied?'none':'url('+pictures[grid.name]+')'}">
          <template v-for="(line,r) in grid.seats" :key="r"><span v-for="(open,c) in line" :key="c" aria-hidden="true">{{open?'○':''}}</span></template>
        </div>
      </figure>
    </div>
    <output aria-live="polite" aria-atomic="true">
      <strong>{{ run.fits ? '窗口够用' : '窗口不足' }}</strong>
      <span>输入 28，预留 4，合计 32。当前窗口 {{ capacity }}。</span>
      <template v-if="run.fits">
        <span>第一轮回答 {{run.turns.first_reply}}，参考值 {{run.turns.reference[0]}}。</span>
        <span>第二轮用自己的历史得到 {{run.turns.second_from_own}}，用参考历史得到 {{run.turns.second_from_reference}}。</span>
        <span>A 分图平均 {{run.A_masked}}，混合两图平均 {{run.A_unmasked}}。</span>
      </template>
    </output>
  </section>
</template>

<style scoped>
.seat-lab { border: 1px solid var(--vp-c-divider); border-inline-start: 4px solid var(--vp-c-brand-1); border-radius: 6px; padding: clamp(.65rem,2vw,1.3rem); margin: 1.2em 0; }
.seat-inputs, .seat-maps { display: flex; flex-wrap: wrap; align-items: center; gap: .65em 1em; }
.seat-inputs label { display: flex; flex-wrap: wrap; align-items: center; gap: .35em; }
.seat-inputs select { font: inherit; appearance: auto; background: var(--vp-c-bg); color: var(--vp-c-text-1); border: 1px solid var(--vp-c-text-2); border-radius: 4px; padding: .2em; }
.seat-inputs input { appearance: auto; width: 1em; height: 1em; }
.seat-inputs :is(select,input):focus-visible { outline: 3px solid var(--vp-c-brand-1); outline-offset: 2px; }
.seat-maps { align-items: flex-start; margin: 1em 0; }
.seat-maps figure { margin: 0; }
.seat-grid { display: inline-grid; background-color: #1a3f69; background-size: 100% 100%; image-rendering: pixelated; }
.seat-grid span { box-sizing: border-box; width: 1.25em; height: 1.25em; border: 1px solid #8799a8; text-align: center; line-height: 1.15em; font-weight: 700; color: #242012; }
.seat-lab output { display: grid; gap: .25em; background: var(--vp-c-bg-soft); padding: .6em; }
</style>
