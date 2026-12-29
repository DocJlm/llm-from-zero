<script setup>
import { computed, ref } from 'vue'
import { settings, inputs, actions, clampThird, tracePaths } from '../utils/feature-circuit.mjs'

defineProps({ coefficients: Boolean })
const c = ref(10)
const keep = ref(true)
const clamp = computed(() => clampThird(c.value,keep.value))
const input = ref(100)
const action = ref(0)
const flow = computed(() => tracePaths(input.value,action.value))
</script>

<template>
  <section v-if="coefficients" class="study coefficient-lab" aria-label="夹持第三项，再编码">
    <strong>把第三项设成 c</strong>
    <div class="choices" role="group" aria-label="第三项的目标值">
      <button v-for="n in settings" :key="n" type="button" :aria-pressed="c===n" @click="c=n">{{ n/100 }}</button>
    </div>
    <div class="choices" role="group" aria-label="是否保留原重建误差">
      <button v-for="flag in [true,false]" :key="String(flag)" type="button" :aria-pressed="keep===flag" @click="keep=flag">{{ flag?'加回误差':'只传重建' }}</button>
    </div>
    <div role="status" aria-atomic="true">
      <div class="quiet">合成时用的三项为 (0.5, 0, {{ c/100 }})。</div>
      <div class="result">
        <div class="kv">写回向量 <b>({{ clamp.written.join(', ') }})</b></div>
        <div class="kv">相对原输入的变化 <b>({{ clamp.change.join(', ') }})</b></div>
        <div class="kv">重新编码 <b>({{ clamp.encoded.join(', ') }})</b></div>
      </div>
      <div class="quiet">{{ keep?'加回 (0.44, −0.08)，沿第三根方向从原输入出发。':'省去误差，起点移到了 (0.56, 0.08)。' }}{{ c<0?'末项经过 ReLU 回到 0。':'' }}</div>
    </div>
  </section>
  <section v-else class="study circuit-lab" aria-label="分开追踪两条路径">
    <strong>选定原输入 q</strong>
    <div class="choices" role="group" aria-label="原输入">
      <button v-for="n in inputs" :key="n" type="button" :aria-pressed="input===n" @click="input=n">{{ n/100 }}</button>
    </div>
    <div class="choices" role="group" aria-label="只改变一处">
      <button v-for="(name,i) in actions" :key="name" type="button" :aria-pressed="action===i" @click="action=i">{{ name }}</button>
    </div>
    <div role="status" aria-atomic="true">
      <div class="source">实际起点 q = <b>{{ flow.q }}</b></div>
      <div class="paths">
        <div>
          <strong>间接路径</strong>
          <div>乘 2 → a = <b>{{ flow.a }}</b></div>
          <div>减 1，过 ReLU</div>
          <div>b = <b>{{ flow.b }}</b></div>
          <div :class="{ cut:action===2 }">送到加号 <b>{{ flow.add }}</b></div>
        </div>
        <div>
          <strong>直接路径</strong>
          <div>沿用起点的 q</div>
          <div :class="{ cut:action===1 }">送到减号 <b>{{ flow.sub }}</b></div>
        </div>
      </div>
      <div class="sum">y = {{ flow.add }} − {{ flow.sub }} = <b>{{ flow.y }}</b></div>
      <div class="quiet" v-if="action===0">若把减项固定为 1，结果变为 <b>{{ flow.compensated }}</b>。试试 1 和 0.75，哪次能对上？</div>
      <div class="quiet" v-else-if="action===3">两路都从 0 重算。选回原图可以恢复上面选定的输入。</div>
      <div class="quiet" v-else>仅将送到{{ action===1?'减':'加' }}号的值换成 0，起点和算出的 b 都不变。</div>
    </div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.choices { display:flex; flex-wrap:wrap; gap:.35em; margin:.5em 0; }
.study button { flex:auto; min-height:44px; padding:.33em .5em; }
.study button[aria-pressed=true] { background:var(--vp-c-brand-3); color:var(--vp-c-white); }
.quiet { margin-top:.55em; }
.paths { display:grid; grid-template-columns:1fr 1fr; gap:.5em; margin:.4em 0; }
.paths>div { display:flex; flex-direction:column; padding:.55em .65em; background:var(--tint); border-top:3px solid var(--mark); }
.paths>div+div { border-color:var(--alt); }
.paths>div>div:last-child { margin-top:auto; padding-top:.4em; font-weight:600; }
.cut { text-decoration:underline double; }
.source,.sum { text-align:center; padding:.2em 0; }
.sum { font-weight:600; color:var(--mark); border-bottom:1px solid var(--vp-c-divider); }
@container (max-width:20em) {
  .paths { grid-template-columns:1fr; }
  .paths>div { display:block; }
  .paths>div>div:last-child { padding-top:0; }
}
</style>
