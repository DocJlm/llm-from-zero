<script setup>
import { computed, ref } from 'vue'
import { rankGroup } from '../utils/rank-groups.mjs'
const rank = ref(5)
const axis = ref('TP')
const groups = {
  TP:'共同计算同一层。各自负责不同的特征片，输出投影的部分和需要相加。',
  CP:'处理同一份材料的不同位置。较晚的查询可能需要读另一端的键和值。',
  DP:'处理不同样本，特征片和上下文片的编号相同。这里只列不含 CP 的数据并行组。',
  'DP+CP':'特征片不变，把不同样本和不同上下文位置给这份权重的贡献收齐。'
}
const now = computed(()=>rankGroup(rank.value,axis.value))
</script>

<template>
  <section class="study rank-groups" aria-label="八个进程的组成员">
    <div class="tools" role="group" aria-label="选择分组">
      <button v-for="(_,key) in groups" type="button" :key="key"
              :aria-pressed="axis===key" @click="axis=key">{{ key }}</button>
    </div>
    <p class="quiet">点选一个 rank。实心是你选中的进程，虚线框是同一组的其他成员。</p>
    <div class="ranks" role="group" aria-label="选择全局 rank">
      <button v-for="n of 8" :key="n" type="button" :aria-pressed="rank===n-1"
              :class="{peer:rank!==n-1 && now.members.includes(n-1)}" @click="rank=n-1">{{ n-1 }}</button>
    </div>
    <div role="status" aria-atomic="true">
      <div class="coords">
        <div v-for="(label,i) in ['特征 t','上下文 c','样本 d']" :key="label">
          <span>{{ label }}</span>
          <b>{{ now.here[i] }}</b>
          <span :class="{change:!now.fixed.includes(i)}">{{ now.fixed.includes(i)?'固定':'可变' }}</span>
        </div>
      </div>
      <div class="result"><strong>{{ axis }} 组 · {{ now.members.join('、') }}</strong><div>{{ groups[axis] }}</div></div>
    </div>
    <p class="quiet">本例的 SP 沿 TP 组工作。切换分组没有新建进程。</p>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.tools { gap:.4em; }
.ranks { display:grid; grid-template-columns:repeat(8,minmax(0,1fr)); gap:.4em; }
.study button { min-height:44px; padding:.36em .52em; }
.ranks button { padding-inline:0; }
.study button[aria-pressed=true] { background:var(--vp-c-brand-3); color:var(--vp-c-white); }
.ranks .peer { border:2px dashed var(--mark); }
.coords { display:grid; grid-template-columns:repeat(3,1fr); gap:.4em; margin-top:.9em; text-align:center; }
.coords div { padding:.44em 0; border-block:1px solid var(--vp-c-divider); }
.coords span { font-size:.9em; }
.coords b { display:block; font-size:1.12em; }
.change { color:var(--alt); font-weight:600; }
.result strong { display:block; margin-bottom:.45em; }
@container (max-width:28em) { .ranks { grid-template-columns:repeat(4,minmax(0,1fr)); } }
@container (max-width:18em) {
  .tools { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); }
  .coords span { font-size:.82em; }
}
</style>
