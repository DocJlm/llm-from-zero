<script setup>
import { computed, ref } from 'vue'
import { blockHistory } from '../utils/block-ownership.mjs'

const rows = blockHistory()
const step = ref(5)
const page = ref(2)
const now = computed(()=>rows[step.value])
const chosen = computed(()=>now.value.blocks[page.value])
</script>

<template>
  <section class="study block-ownership" aria-label="四块缓存池的八步回放">
    <div class="route" role="group" aria-label="选择第几步">
      <button v-for="(r,i) in rows" type="button" :key="i" :aria-label="'第 '+(i+1)+' 步，'+r.title"
              :aria-pressed="step===i" @click="step=i">{{ i+1 }}</button>
    </div>
    <div role="status" aria-atomic="true">
      <strong>第 {{ step+1 }} 步 · {{ now.title }}</strong>
      <div>{{ now.description }}</div>
      <div class="requests">
        <div v-for="req in now.requests" :key="req.name" class="kv">
          <b>{{ req.name }} → [{{ req.table.join(', ') }}]</b>
          <span>已处理 {{ req.n }}{{ req.pending?' · 待处理 '+req.pending:'' }}</span>
        </div>
        <div v-if="!now.requests.length">已无活跃请求</div>
      </div>
    </div>
    <span class="quiet">点选一个物理块，查看谁还在使用。</span>
    <div class="pool" role="group" aria-label="选择物理块">
      <button v-for="(b,i) in now.blocks" :key="i" type="button"
              :aria-pressed="page===i" @click="page=i">
        <span class="kv"><strong>块 {{ i }}</strong><span>{{ b.refs }} 引用</span></span>
        <span class="cells">
          <b v-for="(cell,index) in b.slots" :key="index" :class="{blank:!cell}">{{ cell ?? (b.refs?'空槽':'空闲') }}</b>
        </span>
      </button>
    </div>
    <div class="result" role="status" aria-atomic="true">
      <b>块 {{ page }} · {{ chosen.reads.join('，') || '可重新分配' }}</b>
      <div class="kv">已写的物理槽 <b>{{ now.valid }} B</b></div>
      <div class="kv">占用的块容量 <b>{{ now.bytes }} B</b></div>
      <div class="kv">全池容量 <b>320 B</b></div>
    </div>
    <div class="quiet">每块从左到右是槽 0 和 1。相同内容若存了两份，就按两个物理槽计算。</div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.route,.pool,.cells { display:grid; gap:.42em; margin:.4em 0 .8em; }
.route { grid-template-columns:repeat(8,minmax(0,1fr)); }
.study button { padding:.32em; min-height:44px; }
.route button[aria-pressed=true] { background:var(--vp-c-brand-3); color:var(--vp-c-white); }
.requests { padding:.5em 0; margin:.5em 0; border-block:1px solid var(--vp-c-divider); }
.pool,.cells { grid-template-columns:repeat(2,minmax(0,1fr)); }
.pool button { border:2px solid var(--vp-c-divider); color:inherit; }
.pool button[aria-pressed=true] { border-color:var(--mark); color:var(--mark); }
.pool button .kv { font-size:.92em; }
.cells { gap:.2em; margin:.35em 0 0; }
.cells b { background:var(--tint); border-radius:.2em; padding:.22em 0; }
.cells .blank { color:var(--vp-c-text-2); font-weight:400; }
.result>b { display:block; color:var(--mark); margin-bottom:.45em; }
.quiet { margin-top:.65em; }
@container (max-width:26em) {
  .route { grid-template-columns:repeat(4,minmax(0,1fr)); }
  .pool button .kv { gap:.1em; }
}
</style>
