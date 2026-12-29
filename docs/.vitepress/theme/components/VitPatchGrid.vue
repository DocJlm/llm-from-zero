<script setup>
import { computed, ref } from 'vue'
import records from '../data/vit-patch-grid.json'
import { locate, intensity, atFraction } from '../utils/vit-patch-grid.mjs'

const id=ref('grid-224x224'), layer=ref('1')
const y=ref(6),x=ref(6)
const grid=computed(()=>records[id.value])
const cells=computed(()=>grid.value.layers[layer.value].slice(1).map((p,i)=>({
  x:i%grid.value.cols,y:Math.floor(i/grid.value.cols),shade:intensity(p)
})))
const chosen=computed(()=>locate(grid.value,layer.value,y.value,x.value))
function name(key,shape){
  if(key.includes('neutral'))return '编号图 224×224 · 置零'
  return (key.startsWith('grid')?'编号图':'色块图')+' '+(shape.rows*16)+'×'+(shape.cols*16)
}
function change(key){
  id.value=key
  y.value=Math.min(y.value,grid.value.rows-1)
  x.value=Math.min(x.value,grid.value.cols-1)
}
function point(e) {
  const box=e.currentTarget.getBoundingClientRect()
  x.value=atFraction((e.clientX-box.left)/box.width,grid.value.cols)
  y.value=atFraction((e.clientY-box.top)/box.height,grid.value.rows)
}
function move(e) {
  const offset={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key]
  if(!offset)return
  e.preventDefault()
  x.value=Math.max(0,Math.min(x.value+offset[0],grid.value.cols-1))
  y.value=Math.max(0,Math.min(y.value+offset[1],grid.value.rows-1))
}
function strongest(){
  const values=grid.value.layers[layer.value].slice(1)
  const i=values.indexOf(Math.max(...values))
  y.value=Math.floor(i/grid.value.cols)
  x.value=i%grid.value.cols
}
</script>

<template>
  <section class="study vit-grid" aria-label="ViT 实测的 CLS 注意力行">
    <strong>CLS 在第 0 个头里给每块多少权重？</strong>
    <label class="pick">图片和尺寸（高 × 宽）
      <select :value="id" @change="change($event.target.value)">
        <option v-for="(shape,key) in records" :key="key" :value="key">{{ name(key,shape) }}</option>
      </select>
    </label>
    <div class="tools">
      <button type="button" v-for="k in ['1','12']" :key="k" :aria-pressed="layer===k" @click="layer=k">第 {{ k }} 层</button>
      <button type="button" @click="strongest">找权重最大的块</button>
    </div>
    <div class="layout">
      <div>
        <div class="kv"><b class="shape">{{ grid.rows }} 行 × {{ grid.cols }} 列</b><span>不含 CLS</span></div>
        <svg class="map" :viewBox="'0 0 '+grid.cols+' '+grid.rows" :style="{aspectRatio:grid.cols+'/'+grid.rows}"
          tabindex="0" role="group" aria-label="图像块权重。点击网格或用方向键移动，也可直接选行列。"
          @click="point" @keydown="move">
          <rect v-for="(c,i) in cells" :key="i" :x="c.x+0.025" :y="c.y+0.025" width=".95" height=".95" fill="#00548a" :opacity="c.shade" />
          <rect :x="x+.05" :y="y+.05" width=".9" height=".9" fill="none" stroke="#112536" stroke-width=".18"/>
          <rect :x="x+.05" :y="y+.05" width=".9" height=".9" fill="none" stroke="#ffdc57" stroke-width=".1"/>
        </svg>
        <div class="quiet">浅 <span class="ramp"></span> 深　颜色越深，权重越大。所有图共用同一对数刻度。</div>
      </div>
      <div class="result">
        <div class="tools coords">
          <label>行<select v-model.number="y"><option v-for="r in grid.rows" :key="r" :value="r-1">{{ r-1 }}</option></select></label>
          <label>列<select v-model.number="x"><option v-for="c in grid.cols" :key="c" :value="c-1">{{ c-1 }}</option></select></label>
        </div>
        <div role="status" aria-atomic="true">
          <div class="formula">{{ y }} × {{ grid.cols }} + {{ x }} = {{ chosen.patch }}</div>
          <div class="token">序列位置 {{ chosen.position }}，总长 {{ chosen.length }}</div>
          <div class="bounds">输入图的像素范围<br>x ∈ [{{ chosen.x.join(', ') }})<br>y ∈ [{{ chosen.y.join(', ') }})</div>
          <div class="kv">当前块<b class="value">{{ chosen.value.toFixed(8) }}</b></div>
          <div class="kv">全部图像块<b class="sum">{{ chosen.sum.toFixed(6) }}</b></div>
          <div class="kv">CLS 自己<b class="self">{{ chosen.self.toFixed(6) }}</b></div>
        </div>
      </div>
    </div>
    <div class="quiet foot">点网格或用方向键移动。这里显示一次前向保存的一行概率。格子只对应缩放后的位置，不能据此判定分类理由。</div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.study { overflow-wrap:anywhere; }
.tools { gap:.45em; margin:.65em 0; }
.pick { display:block; margin-top:.6em; }
.pick select { display:block; width:100%; margin-top:.25em; }
select,.tools button { min-height:44px; }
.tools button { flex:auto; padding-inline:.5em; }
.tools button[aria-pressed=true] { color:white; background:#125d90; }
.layout { display:grid; gap:1em; grid-template-columns:minmax(0,1.15fr) minmax(0,1fr); align-items:start; }
.result { margin:0; }
.coords { margin:0 0 .55em; justify-content:space-between; }
.coords select { padding-inline:.3em; min-width:3.2em; }
.map { width:100%; display:block; background:#f1f8ff; cursor:crosshair; margin:.35em 0; }
.map:focus-visible { outline:3px solid var(--mark); outline-offset:2px; }
.ramp { display:inline-block; height:.72em; width:4em; background:linear-gradient(90deg,#f1f8ff,#00548a); }
.formula,.value { color:var(--mark); font-weight:600; }
.bounds { margin:.5em 0; color:var(--vp-c-text-2); font-size:.94em; }
.result .kv { border-top:1px solid var(--vp-c-divider); padding-block:.32em; }
.foot { margin-top:.8em; }
@container (max-width:35em) { .layout { grid-template-columns:1fr; } .map { max-width:20em; margin:.5em auto; } }
@container (max-width:17em) { .pick select { padding-inline:.15em; font-size:.9em; } .coords label { gap:.2em; } }
</style>
