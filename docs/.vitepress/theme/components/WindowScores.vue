<script setup>
import { computed, ref } from 'vue'
import { windowScores } from '../utils/window-scores.mjs'

const stride = ref(1)
const position = ref(4)
const scores = computed(() => windowScores(stride.value))
const current = computed(() => scores.value.rows[position.value - 1])
</script>

<template>
  <section class="window-scores" aria-label="滑窗中的八个计分位置">
    <div class="setting">窗口固定为 4 个位置，每次滑动几格？</div>
    <div role="group" aria-label="步长" class="stride">
      <button v-for="s in 4" :key="s" type="button" :aria-pressed="stride===s"
        @click="stride=s">{{ s }}</button>
    </div>
    <div>选一个正文位置，看看它能读到哪些前文。</div>
    <div role="group" aria-label="正文位置" class="positions">
      <button v-for="item in scores.rows" :key="item.pos" type="button"
        :aria-pressed="position===item.pos" @click="position=item.pos"
        :class="{ omitted:item.p===null, context:item.pos>=current.start && item.pos<position }">
        <span>{{ item.pos }}</span><b>{{ item.target }}</b>
        <span>{{ item.p===null ? '漏计' : item.pos>=current.start && item.pos<position ? '前文' : '计分' }}</span>
      </button>
    </div>
    <div role="status" aria-atomic="true" class="summary">
      <div class="focus-row">
        <strong>位置 {{ position }} 的「{{ current.target }}」</strong>
        <div>所在窗口从 {{ current.start }} 到 {{ current.end-1 }}，含两端。</div>
        <template v-if="current.p!==null">
          <div>用于预测的前文为 {{ current.context.join('、') }}。</div>
          <div v-if="scores.missing.includes(current.start)" class="note">位置 {{ current.start }} 本身漏计，仍可给这一项提供前文。</div>
          <div class="equation">−ln({{ current.p.toFixed(2) }}) = {{ current.nll.toFixed(6) }}</div>
        </template>
        <div v-else>它在窗口最左边，没有前一个位置给它打分。它不贡献损失，也不计入分母。</div>
      </div>
      <div class="counts">共计 {{ scores.scored }} 项，<span>{{ scores.missing.length ? '漏掉位置 '+scores.missing.join('、') : '正文已计全' }}。</span></div>
      <div>平均损失为 {{ scores.total.toFixed(6) }} ÷ {{ scores.scored }} ≈ {{ scores.mean.toFixed(6) }}</div>
      <dl>
        <div><dt>困惑度 PPL</dt><dd>{{ scores.ppl.toFixed(6) }}</dd></div>
        <div><dt>每字节 BPB</dt><dd>{{ scores.bpb===null ? '覆盖不全' : scores.bpb.toFixed(6) }}</dd></div>
      </dl>
      <div class="note">全文共 {{ scores.bytes }} 个 UTF-8 字节。只在正文全部计分时报告 BPB。</div>
    </div>
  </section>
</template>

<style scoped>
.window-scores { margin:24px 0; padding:clamp(10px,3%,20px); border:1px solid var(--vp-c-divider); border-radius:12px; line-height:1.55; font-variant-numeric:tabular-nums; container-type:inline-size; }
.setting { font-weight:600; }
.stride,.positions,dl { display:grid; gap:6px; margin:9px 0 16px; }
.stride { grid-template-columns:repeat(4,minmax(0,1fr)); }
.positions { grid-template-columns:repeat(8,minmax(0,1fr)); }
button { font-size:clamp(16px,var(--ev-doc-font-size,17px),20px); min-height:44px; padding:6px 1px; border:1px solid var(--vp-c-divider); border-radius:7px; line-height:1.35; }
button:hover { border-color:var(--vp-c-brand-1); }
button.context { border-bottom:3px solid var(--vp-c-brand-1); color:var(--vp-c-brand-1); }
button[aria-pressed="true"] { background:var(--vp-c-brand-soft); box-shadow:inset 0 0 0 2px var(--vp-c-brand-1); }
button.omitted { color:var(--vp-c-warning-1); background:var(--vp-c-warning-soft); }
button:focus-visible { outline:2px solid var(--vp-c-brand-1); outline-offset:1px; }
.positions button { display:grid; place-items:center; gap:3px; }
.positions span,.note { font-size:.82em; }
.positions b { font-size:1.15em; }
.summary { overflow-wrap:anywhere; }
.counts span { display:inline-block; }
.focus-row { padding:12px; border-radius:8px; background:var(--vp-c-bg-soft); margin-bottom:14px; }
.equation { font-weight:650; margin-top:4px; }
dl { grid-template-columns:repeat(2,minmax(0,1fr)); margin-bottom:6px; }
dl>div { border-top:1px solid var(--vp-c-divider); padding-top:8px; }
dt,.note { color:var(--vp-c-text-2); }
dd { margin:0; font-weight:650; font-size:1.15em; }
@container (max-width: 29em) { .positions { grid-template-columns:repeat(4,minmax(0,1fr)); } }
@container (max-width: 13em) { dl { grid-template-columns:1fr; } }
</style>
