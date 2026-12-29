<script setup>
import { computed, ref } from 'vue'
import { columns,widths } from '../utils/sampling-columns.mjs'
const id=ref('G09')
const pos=ref(3)
const route=computed(()=>columns(id.value))
const row=computed(()=>route.value[pos.value])
const starts={G08:3,G09:3,G12:0}
</script>

<template>
  <section class="study sampling-columns" aria-label="最近邻取样逐列对照">
    <div class="tools" role="group" aria-label="选取缩放路线">
      <button type="button" v-for="(width,key) in widths" :key="key" :aria-pressed="id===key" @click="id=key;pos=starts[key]">{{ key }} · {{ key==='G12'?'先镜像，':'' }}宽 {{ width }}</button>
    </div>
    <div class="quiet">点一个输出列号。列号从 0 算，色块里的数字是第一行原图的像素编号，从 1 算。</div>
    <div class="strip" role="group" aria-label="选择内容区输出列">
      <button v-for="a in route" :key="a.x" type="button" :aria-pressed="pos===a.x" @click="pos=a.x"
        :aria-label="'输出列 '+a.x+'，原图像素 '+(a.original+1)+' 号'">
        <small>x={{ a.x }}</small><b :class="'col'+a.original">{{ a.original+1 }}</b>
      </button>
    </div>
    <div class="result" role="status" aria-atomic="true">
      <strong>第 {{ pos }} 列的中心落在哪里？</strong>
      <div class="kv"><span>按分数算</span><b class="fraction">{{ row.ratio }} → 列 {{ row.ideal }}</b></div>
      <div class="kv"><span>按浮点累加</span><b class="actual">{{ row.point }} → 列 {{ row.chosen }}</b></div>
      <div class="answer" v-if="row.different">分数恰好等于 2，累加却还差一点。取整数部分后落在列 1，结果是 2 号像素。</div>
      <div class="answer" v-else-if="id==='G12'">在镜像后的图上取列 {{ row.chosen }}。往回找，原图列号是 3 − {{ row.chosen }} = {{ row.original }}，即 {{ row.original+1 }} 号像素。</div>
      <div class="answer" v-else>两种算法都选到原图列 {{ row.original }}，即 {{ row.original+1 }} 号像素。</div>
    </div>
    <div class="quiet">只看缩放后的内容区，外侧的填充行不参与取样。</div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.study { overflow-wrap:anywhere; }
.tools button { flex:auto; padding-inline:.45em; min-height:44px; }
.tools button[aria-pressed=true] { color:white; background:#1757ad; }
.quiet,.answer { margin-top:.6em; }
.strip { display:flex; gap:.28em; margin:.7em 0; flex-wrap:wrap; }
.strip button { flex:1 1 2.5em; padding:.15em; min-width:0; }
.strip button[aria-pressed=true] { box-shadow:0 0 0 2px var(--mark); }
.strip b { display:block; padding:.18em; border-radius:.2em; color:#152333; }
.col0 { background:#afdbff; }
.col1 { background:#9fe4d8; }
.col2 { background:#ffdd97; }
.col3 { background:#ffbcad; }
.kv { padding:.4em 0; border-bottom:1px solid var(--vp-c-divider); }
@container (max-width:28em) {
  .strip { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); }
  .strip small { font-size:.78em; }
}
@container (max-width:19em) { .tools { display:grid;grid-template-columns:1fr; } }
</style>
