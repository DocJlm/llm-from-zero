<script setup>
import { computed, ref } from 'vue'
import { sequence, strides, windowTarget } from '../utils/window-target.mjs'
const position = ref(4)
const stride = ref(1)
const row = computed(() => windowTarget(stride.value, position.value))
</script>

<template>
  <section class="study window-target" aria-label="从窗口中查找目标和历史">
    <strong>选一个目标位置</strong>
    <div class="positions" role="group" aria-label="正文位置">
      <button v-for="(item,i) in sequence.slice(1)" :key="i" type="button"
        :aria-pressed="position===i+1" :aria-label="'位置 '+(i+1)+'，'+item" @click="position=i+1">
        <span>{{ i+1 }}</span>{{ item }}
      </button>
    </div>
    <strong>每次向右挪几格？</strong>
    <div class="strides" role="group" aria-label="窗口步长">
      <button v-for="step in strides" :key="step" type="button" :aria-pressed="stride===step"
        @click="stride=step">{{ step }} 格</button>
    </div>
    <div role="status" aria-atomic="true">
      <div class="result">
        <div class="kv">预测位置 <b>{{ position }} · {{ row.target }}</b></div>
        <div class="kv">可用历史 <b>{{ row.context }}</b></div>
        <div class="kv">这项 NLL <b>{{ row.loss }}</b></div>
      </div>
      <div class="kv">全文计分位置 <b>{{ row.targets }} / 8</b></div>
      <div class="kv">已计位置的 PPL <b>{{ row.ppl }}</b></div>
      <div class="kv">全文 BPB <b>{{ row.bpb }}</b></div>
      <div class="quiet">{{ stride===4?'第 4、8 位都在窗口开头，损失只覆盖六项。':'计分覆盖 8 个正文目标，原文共 22 个 UTF-8 字节。' }}</div>
    </div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.positions,.strides { display:grid; gap:.35em; margin:.4em 0 .8em; }
.positions { grid-template-columns:repeat(8,minmax(0,1fr)); }
.strides { grid-template-columns:repeat(3,minmax(0,1fr)); }
.study button { padding:.28em .08em; min-height:44px; }
.positions button:hover { text-decoration:none; border-color:var(--mark); }
.positions span { display:block; font-size:.82em; font-weight:400; }
.study button[aria-pressed=true] { background:var(--vp-c-brand-3); color:var(--vp-c-white); }
.kv b { overflow-wrap:anywhere; }
.result .kv:last-child { color:var(--mark); }
.quiet { margin-top:.75em; }
@container(max-width:25em){.positions { grid-template-columns:repeat(4,minmax(0,1fr)); }}
</style>
