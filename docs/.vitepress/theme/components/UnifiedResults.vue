<script setup>
import { computed, nextTick, onMounted, ref, shallowRef, watch } from 'vue'
import { withBase } from 'vitepress'

const core = ref('shared'), rep = ref('brightness_blind'), seed = ref(11), mode = ref('full')
const data = shallowRef(null), board = ref(null), failed = ref(false)
const key = computed(() => [core.value,rep.value,seed.value,mode.value].join('|'))
const run = computed(() => data.value?.runs[key.value])
const labels = { color:'颜色', brightness:'亮度', position:'位置', pattern:'花纹' }
const words = { dim:'暗', bright:'亮', red:'红', green:'绿', blue:'蓝', solid:'纯色', checker:'格纹',
  top_left:'左上', top_right:'右上', bottom_left:'左下', bottom_right:'右下' }
const names = ['重建暗图','暗改亮','按文生成']
const conditions = { full:'完整条件', no_image:'移除源图', no_text:'移除文字条件' }
function reset () {
  core.value='shared'
  rep.value='brightness_blind'
  seed.value=11
  mode.value='full'
}
async function load () {
  failed.value=false
  try {
    const reply=await fetch(withBase('/labs/unified-results/index.json'))
    if (!reply.ok) throw Error('missing results')
    data.value=await reply.json()
  } catch { failed.value=true }
}
async function paint () {
  await nextTick()
  if (!run.value || !board.value) return
  for (const [n,canvas] of [...board.value.querySelectorAll('canvas')].entries()) {
    const ctx=canvas.getContext('2d')
    const img=ctx.createImageData(16,16)
    const bytes=atob(n<2 ? data.value.originals[n] : run.value.outputs[n-2].rgb)
    for(let i=0;i<256;i++) {
      for(let c=0;c<3;c++) img.data[4*i+c]=bytes.charCodeAt(i*3+c)
      img.data[4*i+3]=255
    }
    ctx.putImageData(img,0,0)
  }
}
watch(run,paint)
onMounted(load)
</script>

<template>
  <section class="uni-results" ref="board" aria-label="亮暗配对实测">
    <div class="top">
      <strong>同一个问题，两张原图</strong>
      <button type="button" @click="reset">复位</button>
    </div>
    <div class="choices">
      <label>主干<select v-model="core"><option value="shared">四任务共享</option><option value="separate">四份独立</option></select></label>
      <label>输入表示<select v-model="rep"><option value="full">原始亮度</option><option value="brightness_blind">消去亮度</option></select></label>
      <label>训练种子<select v-model.number="seed"><option v-for="s in [11,29,47]" :key="s" :value="s">{{ s }}</option></select></label>
      <label>推理条件<select v-model="mode"><option v-for="(s,k) in conditions" :key="k" :value="k">{{ s }}</option></select></label>
    </div>
    <div v-if="failed" role="alert">实测记录加载失败。<button type="button" @click="load">重试</button></div>
    <div v-else-if="!run" role="status">正在读取测试输出…</div>
    <div v-else class="record" :data-key="key" aria-live="polite">
      <div class="step">验证选定第 {{ run.step }} 步 · 测试背景 10 · 询问亮度</div>
      <div class="pair">
        <div v-for="(answer,i) in run.answers" :key="i">
          <span>{{ i ? '亮图' : '暗图' }} · 红通道 {{ i ? 200 : 100 }}</span>
          <canvas width="16" height="16" role="img" :aria-label="i ? '原始亮红方块' : '原始暗红方块'"></canvas>
          <b class="answer">答「{{ words[answer] }}」</b>
          <span :class="{ok:answer===(i?'bright':'dim')}">{{ answer===(i?'bright':'dim') ? '答对' : '答错' }}</span>
        </div>
      </div>
      <div class="explain">
        <template v-if="mode==='no_image'">两张原图只供核对。模型收到相同的空图标记和全零图块。</template>
        <template v-else-if="rep==='brightness_blind'">送入模型前，两个方块的红通道都变成 200，背景保持相同。</template>
        <template v-else>两个方块仍有亮度差异。能否用上差异，要看下方的答题统计。</template>
        <template v-if="mode==='no_text'">问题词已置空，评分仍按原问题进行。</template>
      </div>
      <div class="heading">每类 96 道题，答对多少道？</div>
      <div class="bar" v-for="(label,k) in labels" :key="k">
        <span>{{ label }}</span><div><i :style="{width:run.scores[k]/96*100+'%'}"></i></div>
        <b>{{ run.scores[k] }} / 96</b>
      </div>
      <div class="heading">换成画图任务，数一数前景像素</div>
      <div class="triplet">
        <div v-for="(item,i) in run.outputs" :key="i">
          <span>{{ names[i] }}</span>
          <canvas width="16" height="16" role="img" :aria-label="names[i]+'的实际输出，前景 '+item.area+' 像素'"></canvas>
          <b class="area">{{ item.area }} 像素</b>
          <span>{{ item.success ? '通过' : '未通过' }}</span>
        </div>
      </div>
      <div class="note">16 个前景像素才可能组成一个 4 × 4 方块。生成任务用采样种子 11，要求左上角有红色纯色方块，亮暗都行。</div>
    </div>
  </section>
</template>

<style scoped>
.uni-results{--ink:var(--vp-c-text-1);--accent:var(--vp-c-brand-1);margin:1.4rem 0;padding:clamp(12px,3vw,24px);border:1px solid var(--vp-c-divider);border-radius:14px;color:var(--ink);font-size:15px;line-height:1.6;font-variant-numeric:tabular-nums}
.top,.bar{display:flex;align-items:center;justify-content:space-between;gap:10px}
.top strong{font-size:1.09em}
button{color:var(--accent);min-height:42px;padding:0 8px;font-weight:600;white-space:nowrap}
.choices,.pair,.triplet{display:grid;gap:12px;grid-template-columns:repeat(2,minmax(0,1fr))}
.choices{margin:12px 0 20px}
.choices label,.step,.note{color:var(--vp-c-text-2);font-size:13px}
select{appearance:auto;width:100%;min-height:42px;border:1px solid var(--vp-c-divider);border-radius:6px;background:var(--vp-c-bg);font:inherit;font-size:14px;color:var(--ink);padding:5px;margin-top:4px}
button:focus-visible,select:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.pair,.triplet{text-align:center;gap:8px;margin:14px 0;font-size:14px}
.pair>div,.triplet>div{display:flex;flex-direction:column;align-items:center}
.pair>div>span:first-child{font-size:13px}
canvas{width:100%;max-width:144px;aspect-ratio:1;image-rendering:pixelated;margin:8px 0}
.ok{color:var(--accent);font-weight:600}
.explain{background:var(--vp-c-bg-soft);padding:10px 14px;border-inline-start:3px solid var(--accent);font-size:14px}
.heading{margin:20px 0 10px;font-weight:600}
.bar{font-size:14px;margin:5px 0}
.bar div{flex:1;background:var(--vp-c-bg-soft);height:9px}
.bar i{display:block;background:var(--accent);height:100%}
.bar b{min-width:62px;text-align:right}
.triplet{grid-template-columns:repeat(3,minmax(0,1fr))}
@media(min-width:1100px){.choices{grid-template-columns:repeat(4,minmax(0,1fr))}}
@media(max-width:420px){.choices{gap:8px}.triplet{font-size:13px}.top strong{font-size:15px}.pair>div>span:first-child{font-size:12px}}
</style>
