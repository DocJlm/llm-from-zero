<script setup>
import { computed, ref } from 'vue'
import { tileOwner } from '../utils/tile-owner.mjs'

const program = ref(5)
const index = ref(2)
const tile = computed(() => tileOwner(program.value))
const lane = computed(() => tile.value.lanes[index.value])
</script>

<template>
  <section class="study tile-owner" aria-label="查看矩阵乘法的写回位置">
    <div class="kv"><strong>选择 program</strong><span>输出块 ({{ tile.row }}, {{ tile.col }})</span></div>
    <div class="programs" role="group" aria-label="程序编号">
      <button v-for="p in 6" :key="p" type="button" :aria-pressed="p-1===program" @click="program=p-1">{{ p-1 }}</button>
    </div>
    <p class="quiet">点一个位置，查看它读了哪一行、哪一列。灰底格子不写回，也可以点开。</p>
    <div class="lanes" role="group" aria-label="逻辑输出坐标">
      <button v-for="(r,i) in tile.lanes" :key="i" type="button" :aria-pressed="i===index"
              :class="{skip:!r.write}" @click="index=i">
        <span>({{ r.i }},{{ r.j }})</span><b>{{ r.write ? r.value : '不写' }}</b>
      </button>
    </div>
    <div role="status" aria-atomic="true">
      <p class="read">读 A 第 {{ lane.a }} 行，B 第 {{ lane.b }} 列</p>
      <div class="kv"><span>首轮乘积</span><b>{{ lane.terms[0] }} 和 {{ lane.terms[1] }}</b></div>
      <div class="kv"><span>末轮乘积</span><b>{{ lane.terms[2] }} 和 0</b></div>
      <div class="kv"><span>两轮合计</span><b>{{ lane.value }}</b></div>
      <div class="result" v-if="lane.write">
        写入 C 的 ({{ lane.i }},{{ lane.j }})。若误把 k = 3 绕回 0，结果会是 <b>{{ lane.wrong }}</b>。
        <span v-if="lane.wrong===lane.value">第一项恰好为零，这次无法从结果看出错误。</span>
      </div>
      <div class="result" v-else>
        不写入。坐标 ({{ lane.i }},{{ lane.j }}) 超出 C 的边界，读到的输入仅用于补齐块。
      </div>
    </div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.programs,.lanes { display:grid; gap:.38em; margin-top:.55em; grid-template-columns:repeat(6,minmax(0,1fr)); }
.lanes { grid-template-columns:repeat(4,minmax(0,1fr)); }
.study button { min-width:0; min-height:44px; padding:.25em .05em; }
.lanes button { display:grid; gap:.16em; }
.lanes span { font-size:.88em; font-weight:400; }
.lanes .skip { background:var(--tint); color:var(--vp-c-text-2); border-style:dashed; }
.lanes button[aria-pressed=true] { border:2px solid var(--mark); box-shadow:inset 0 0 0 1px var(--mark); }
.programs button[aria-pressed=true] { background:var(--vp-c-brand-3); color:var(--vp-c-white); }
.kv { padding:.12em 0; }
@container (max-width:21em) {
  .programs { grid-template-columns:repeat(3,minmax(0,1fr)); }
  .lanes { gap:.2em; }
  .lanes button { font-size:.88em; }
}
</style>
