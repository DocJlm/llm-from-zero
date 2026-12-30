<script setup>
import { computed,ref } from 'vue'
import report from '../../../../research/first-edition-review/part16-playback-replay-20261230-pipe.json'
import script from '../../../../labs/106-speech-generation/training_pipe.py?raw'
import { windowState } from '../utils/pipe-window.mjs'
const selected=ref(1)
const row=computed(()=>report.windows[selected.value])
const status=computed(()=>windowState(row.value))
const download='data:text/plain;charset=utf-8,'+encodeURIComponent(script)
</script>
<template>
  <section class="pipe-window" aria-label="双进程 CPU 实验的两项分母">
    <strong>一个进程没有目标，另一个还要更新吗？</strong>
    <div class="tabs" role="group" aria-label="查看训练窗口">
      <button type="button" v-for="(w,i) in report.windows" :key="i" :aria-pressed="selected===i" @click="selected=i">第 {{ i+1 }} 窗</button>
    </div>
    <div class="rows" aria-live="polite" aria-atomic="true">
      <div v-for="(pair,i) in row.local_counts" :key="i" class="worker">
        <b>进程 {{ i }}</b>
        <span>主目标 {{ pair[0] }} · 残差目标 {{ pair[1] }}</span>
        <span>{{ status.workers[i] }}</span>
      </div>
      <div class="global">
        <span>合计</span>
        <b>主目标 {{ row.global_counts[0] }} · 残差目标 {{ row.global_counts[1] }}</b>
        <strong>{{ status.action }}</strong>
      </div>
    </div>
    <p class="outcome" v-if="row.skipped">这一窗没有计算新梯度。两边都没有调用优化器，更新次数仍为 {{ report.updates }}。</p>
    <p class="outcome" v-else>两个进程合并梯度，与单进程参考相比，最大绝对差为 {{ row.gradient_max_abs===0?'0':row.gradient_max_abs.toExponential(4) }}。</p>
    <p>把 <a :href="download" download="training_pipe.py">training_pipe.py</a> 存到语音生成实验包的 <code>labs/106-speech-generation</code> 目录。在装有 CPU 版 PyTorch 的环境中，进入该目录运行 <code>python -B training_pipe.py</code>。只用本地管道，脚本退出前会清理临时检查点。</p>
  </section>
</template>
<style scoped>
.pipe-window { margin:1.35em 0; padding:1em 0; border-block:1px solid var(--vp-c-divider); overflow-wrap:anywhere; }
.tabs,.rows { display:grid; gap:.5em; margin-top:.75em; }
.tabs { grid-template-columns:repeat(3,minmax(0,1fr)); }
button { min-height:44px; font:inherit; padding:.35em .15em; cursor:pointer; color:inherit; border:1px solid var(--vp-c-divider); border-radius:.4em; }
button[aria-pressed=true] { background:var(--vp-c-brand-soft); color:var(--vp-c-brand-1); border-color:var(--vp-c-brand-1); }
button:focus-visible { outline:2px solid var(--vp-c-brand-1); outline-offset:2px; }
.rows { grid-template-columns:repeat(auto-fit,minmax(min(13em,100%),1fr)); }
.worker,.global { display:flex; flex-direction:column; gap:.25em; padding:.75em; border-radius:.45em; background:var(--vp-c-bg-soft); }
.global { grid-column:1/-1; background:var(--vp-c-brand-soft); }
.global strong { color:var(--vp-c-brand-1); }
.pipe-window code { overflow-wrap:anywhere; white-space:normal; }
</style>
