<script setup>
import { computed, ref, watch } from 'vue'
import plans from '../../../../labs/181-crop-coordinates/plans.json'

const planIndex = ref(0)
const attemptIndex = ref(1)
const stage = ref(0)
const rule = ref('half')

function trace(plan, attempt) {
  const frames = [[0, 0, ...plan.size]]
  for (const window of attempt.windows) {
    const [x, y, right, bottom] = frames.at(-1)
    const w = right - x, h = bottom - y
    frames.push([x + w*window[0]/1000, y + h*window[1]/1000,
                 x + w*window[2]/1000, y + h*window[3]/1000])
  }
  const [x, y, right, bottom] = frames.at(-1)
  return {frames, x:x + (right-x)*attempt.point[0]/1000, y:y + (bottom-y)*attempt.point[1]/1000}
}

const traces = plans.map(plan => plan.attempts.map(attempt => trace(plan,attempt)))
const plan = computed(() => plans[planIndex.value])
const attempt = computed(() => plan.value.attempts[attemptIndex.value])
const current = computed(() => traces[planIndex.value][attemptIndex.value])
const frame = computed(() => current.value.frames[stage.value])
watch([planIndex, attemptIndex], () => { stage.value = 0 }, {flush:'sync'})

function inside(target, point) {
  const [l,t,r,b] = target
  const {x,y} = point
  return x>=l && y>=t && (rule.value==='closed' ? x<=r && y<=b : x<r && y<b)
}
const counts = computed(() => plans.map((p,i) => traces[i].filter(hit => inside(p.target,hit)).length))
const totalHits = computed(() => counts.value.reduce((a,b) => a+b,0))
const covered = computed(() => counts.value.filter(n => n>0).length)
const attempts = plans.reduce((sum,p) => sum+p.attempts.length,0)
const number = n => Number(n.toFixed(8))
const pair = (x,y) => '(' + number(x) + ', ' + number(y) + ')'
const showBox = box => pair(box[0],box[1]) + ' 到 ' + pair(box[2],box[3])
function position(x,y,view) {
  return {left:(x-view[0])*100/(view[2]-view[0])+'%',top:(y-view[1])*100/(view[3]-view[1])+'%'}
}
function rectangle(box, view) {
  return {...position(box[0],box[1],view),width:(box[2]-box[0])*100/(view[2]-view[0])+'%',
          height:(box[3]-box[1])*100/(view[3]-view[1])+'%'}
}
const panels = computed(() => [
  {title:'原图',view:current.value.frames[0],outline:frame.value},
  {title:'当前视野',view:frame.value,outline:current.value.frames[stage.value+1]}
])
</script>

<template>
  <section class="crop-lab" aria-label="平面图裁切实验">
    <div class="crop-options">
      <label>平面图<select v-model.number="planIndex"><option v-for="(p,i) in plans" :key="p.name" :value="i">{{ p.name }}</option></select></label>
      <label>查看提交<select v-model.number="attemptIndex"><option v-for="(item,i) in plan.attempts" :key="i" :value="i">第 {{ i+1 }} 次 · 裁切 {{ item.windows.length }} 次</option></select></label>
      <label>目标框边界<select v-model="rule"><option value="half">含左、上边</option><option value="closed">含四条边</option></select></label>
    </div>
    <div class="crop-steps" role="group" aria-label="查看裁切步骤">
      <button v-for="(_,i) in current.frames" :key="i" type="button" :aria-pressed="stage===i" @click="stage=i">{{ i===0 ? '整张原图' : '第 '+i+' 次裁切后' }}</button>
    </div>
    <div class="crop-panels">
      <figure v-for="(panel,i) in panels" :key="panel.title">
        <figcaption>{{ panel.title }} <small>{{ number(panel.view[2]-panel.view[0]) }} × {{ number(panel.view[3]-panel.view[1]) }}</small></figcaption>
        <div class="crop-board" aria-hidden="true" :style="{aspectRatio:(panel.view[2]-panel.view[0])+'/'+(panel.view[3]-panel.view[1])}">
          <i v-if="panel.outline" class="crop-outline" :style="rectangle(panel.outline,panel.view)"></i>
          <i class="crop-target" :style="rectangle(plan.target,panel.view)"></i>
          <i class="crop-point" :style="position(current.x,current.y,panel.view)"></i>
        </div>
        <small>{{ i===0 ? '虚线标出当前视野' : panel.outline ? '虚线标出下一次裁切' : '已到提交时的视野' }}</small>
      </figure>
    </div>
    <p class="crop-key"><span>▧ 目标框</span><span>⊕ 提交点</span></p>
    <div class="crop-readout" aria-live="polite">
      <p>本步在原图上从 <strong>{{ showBox(frame) }}</strong>。</p>
      <p v-if="current.frames[stage+1]">下一步在当前视野按千分位从 {{ showBox(attempt.windows[stage]) }} 裁切。</p>
      <p class="crop-answer">最终提交的局部千分位 {{ pair(...attempt.point) }} 对应原图 {{ pair(current.x,current.y) }}，<strong>{{ inside(plan.target,current) ? '命中' : '未命中' }}</strong>。</p>
      <p class="crop-bounds">原图上的目标框从 {{ showBox(plan.target) }}。</p>
    </div>
    <p class="crop-summary">本图 {{ counts[planIndex] }}/{{ plan.attempts.length }} 次命中。全部提交中有 {{ totalHits }}/{{ attempts }} 次命中，有 {{ covered }}/{{ plans.length }} 张图至少命中一次。</p>
  </section>
</template>

<style scoped>
.crop-lab { --board:#e9f1ed; --grid:#bdd2c9; --ink:#184f50; --accent:#993711; padding:clamp(.65rem,2vw,1.35rem); border:1px solid var(--vp-c-divider); border-radius:.55rem; }
.dark .crop-lab { --board:#1b2e30; --grid:#335353; --ink:#a1dad0; --accent:#ffb287; }
.crop-options,.crop-panels { display:grid; gap:.7rem; grid-template-columns:repeat(auto-fit,minmax(min(100%,10rem),1fr)); }
.crop-options label { display:grid; gap:.2em; font-weight:600; }
.crop-options select { min-width:0; font:inherit; font-weight:400; padding:.25em; color:inherit; background:var(--vp-c-bg); border:1px solid var(--vp-c-divider); border-radius:.25rem; }
.crop-steps,.crop-key { display:flex; flex-wrap:wrap; gap:.5rem; }
.crop-steps { margin:1rem 0; }
.crop-steps button { font:inherit; border:1px solid var(--vp-c-divider); border-radius:.25rem; padding:.15em .45em; }
.crop-steps button[aria-pressed=true] { color:var(--vp-c-bg); background:var(--vp-c-text-1); }
.crop-panels { align-items:start; }
.crop-panels figure { min-width:0; margin:0; }
.crop-panels figcaption { font-weight:650; }
.crop-panels figcaption small { display:block; white-space:nowrap; }
.crop-panels small { font-size:.83em; color:var(--vp-c-text-2); }
.crop-board { position:relative; overflow:hidden; margin:.25em 0; width:100%; background-color:var(--board); background-image:linear-gradient(var(--grid) 1px,transparent 1px),linear-gradient(90deg,var(--grid) 1px,transparent 1px); background-size:10% 10%; box-shadow:inset 0 0 0 1px var(--grid); }
.crop-board i { position:absolute; pointer-events:none; box-sizing:border-box; }
.crop-outline { border:2px dashed var(--ink); }
.crop-target { border:1px solid var(--ink); background:repeating-linear-gradient(135deg,transparent 0 3px,var(--ink) 3px 4px); }
.crop-point { width:13px; height:13px; border:2px solid var(--accent); border-radius:50%; transform:translate(-50%,-50%); background:radial-gradient(circle,var(--accent) 0 2px,transparent 2px); box-shadow:0 0 0 1px var(--board); }
.crop-key span:first-child { color:var(--ink); }
.crop-key span:last-child { color:var(--accent); }
.crop-readout { border-left:3px solid var(--grid); padding-left:.75rem; overflow-wrap:anywhere; }
.crop-lab p { margin:.5em 0; }
.crop-lab .crop-summary { border-top:1px solid var(--vp-c-divider); padding-top:.65em; margin-bottom:0; }
@media(max-width:460px){ .crop-panels {grid-template-columns:1fr 1fr;} }
</style>
