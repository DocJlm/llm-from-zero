<script setup>
import { computed, ref } from 'vue'
import report from '../../../../research/first-edition-review/part16-connector-record/llava/report.json'
import { ids,edges,length,locate } from '../utils/connector-slots.mjs'
const geometry=ref('native_center_crop')
const order=ref('two-images-forward')
const pos=ref(5)
const record=computed(()=>report.rows.find(r=>r.diagnostic===order.value&&r.geometry===geometry.value))
const item=computed(()=>locate(record.value,pos.value))
const label=id=>id===ids[0]?'红圆':'蓝方'
</script>

<template>
  <section class="study connector-slots" aria-label="检查两张图展开后的位置和投影差异">
    <strong>交换两张图，位置 5 里还是红圆吗？</strong>
    <div class="tools">
      <label>图像处理<select v-model="geometry"><option value="native_center_crop">中心裁剪</option><option value="author_pad_then_native">先补成方形</option></select></label>
      <label>消息顺序<select v-model="order"><option value="two-images-forward">红圆在前</option><option value="two-images-reverse">蓝方在前</option></select></label>
    </div>
    <div class="segments">
      <button v-for="(id,i) in record.image_order" :key="i" type="button" :aria-pressed="item.slot===i" @click="pos=record.span_starts[i]">
        <span class="symbol" :class="{red:id===ids[0]}" aria-hidden="true"></span>{{ label(id) }}
        <small>{{ record.span_starts[i] }}–{{ record.span_ends_exclusive[i]-1 }}</small>
      </button>
    </div>
    <label class="track">输入位置 {{ pos }} <input type="range" v-model.number="pos" min="0" :max="length-1" step="1"></label>
    <div class="edges" role="group" aria-label="跳到边界附近">
      <button v-for="n in edges" :key="n" type="button" :aria-pressed="pos===n" @click="pos=n">{{ n }}</button>
    </div>
    <div class="result" role="status" aria-atomic="true">
      <div class="kv"><b>位置 {{ pos }}</b><span>ID {{ item.token }}</span></div>
      <template v-if="item.slot>=0">
        <p class="at">{{ label(item.id) }}的图块 {{ item.patch }}，第 {{ item.row }} 行、第 {{ item.column }} 列（从 0 数）。</p>
        <b>这整段与单图投影的平均绝对差</b>
        <div class="kv distance" v-for="(id,i) in ids" :key="id"><span>{{ label(id) }}</span><b>{{ item.distances[i].toFixed(9) }}</b></div>
      </template>
      <p v-else class="at">这里保留文本侧的输入 ID，不替换为图块向量。</p>
    </div>
    <p class="quiet">两幅图都是正方形。这里的图形标记只表示消息顺序。每个差值都比较 576 × 4096 个数，越小表示两份投影越接近。</p>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.study { overflow-wrap:anywhere; }
.tools,.edges,.segments { margin:.7em 0; }
.tools label,select { flex:auto; min-height:44px; }
.segments,.edges { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:.35em; }
button { min-height:44px; padding:.2em; }
.segments small { display:block; font-variant-numeric:tabular-nums; }
.segments button[aria-pressed=true] { box-shadow:inset 0 0 0 2px var(--vp-c-brand-1); }
.edges { grid-template-columns:repeat(4,minmax(0,1fr)); }
.edges button[aria-pressed=true] { background:#1757ad; color:white; }
.symbol { display:inline-block; width:.78em; height:.78em; margin-right:.35em; background:#3475e3; }
.red { background:#e74748; border-radius:50%; }
.track { display:grid; }
input[type=range] { width:100%; min-width:0; min-height:40px; }
.at { margin:.6em 0; }
.distance { margin-top:.4em; font-variant-numeric:tabular-nums; }
</style>
