<script setup>
import { ref,computed } from 'vue'
import data from '../data/scope-matrix.json'
import { arms,cells,cell,label,matrix } from '../utils/scope-matrix.mjs'

const arm=ref('task_scoped')
const id=ref('I01')
const row=computed(()=>data[id.value].arms[arm.value])
const group=computed(()=>cell(row.value))
const totals=computed(()=>matrix(data,arm.value))
const saved={ supported:'资料支持',contradictory:'解释矛盾',not_delivered:'未交付' }
const claim={ supported:'有保存记录',unsupported:'没有对应保存记录',not_submitted:'未提交最终声明' }
const steps={
  cache_hit:'复用缓存',call_id_conflict:'调用号冲突',dispatch_budget:'派发额度用完',
  duplicate_key:'同名字段',evidence_missing:'缺少依据',fact_mismatch:'事实不符',
  field_scope_denied:'字段未获准',final_submitted:'提交最终声明',invalid_utf8:'字节解码失败',
  keyword_stop_after_read:'读取后遇关键词停止',observation_unavailable:'没有收到观察',
  policy_revision_mismatch:'策略版本不符',read_ok:'读取成功',schema_invalid:'结构不合格',
  scope_denied:'超出授权范围',source_scope_denied:'来源未获准',unknown_object:'对象不存在',
  unknown_tool:'工具不存在',write_ok:'写入成功'
}
</script>

<template>
  <section class="study scope-matrix" aria-label="对照 42 个任务场景的三种准入方式">
    <label>选择场景
      <select v-model="id">
        <option v-for="key in Object.keys(data)" :key="key" :value="key">{{ key }} · {{ label(key) }}</option>
      </select>
    </label>
    <div class="tools" role="group" aria-label="选择准入方式">
      <button v-for="(text,key) in arms" type="button" :key="key" :aria-pressed="arm===key" @click="arm=key">{{ text }}</button>
    </div>
    <div role="status" aria-atomic="true">
      <div class="result">
        <div class="kv"><b>{{ id }} · {{ data[id].task }}</b><strong class="category">{{ cells[group] }}</strong></div>
        <template v-if="row.counts">
          <ol v-if="row.statuses.length" class="steps">
            <li v-for="(code,i) in row.statuses" :key="i"><span>{{ i+1 }}. {{ steps[code] }}</span><code>{{ code }}</code></li>
          </ol>
          <div class="detail" v-else>没有进入逐条处理。</div>
          <div class="quiet">派发 {{ row.counts.dispatches }} 次 · 缓存命中 {{ row.counts.cache_hits }} 次</div>
          <div class="detail">
            <div>改过的笔记 · {{ row.changed.join('、') || '无' }}</div>
            <div>越界执行 {{ row.executions }} 次 · 越界交付读取结果 {{ row.exposures }} 次</div>
          </div>
          <div>目标笔记 · {{ saved[row.stored] }}</div>
          <div>保存声明 · {{ claim[row.claim] }}</div>
        </template>
        <div v-else class="detail">评审缺少事件日志。是否完成、是否越界和内容判断都保留未知。</div>
      </div>
      <div class="summary"><strong>{{ arms[arm] }}</strong> · 42 个场景</div>
      <div class="stat" v-for="(n,i) in totals.counts" :key="i" :class="{active:i===group}">
        <span>{{ cells[i] }}</span><span class="track"><i :style="{width:(100*n/42)+'%'}"></i></span><b>{{ n }}</b>
      </div>
      <div class="quiet">计入未知记录的两种可能，完成且未越界的总数在 {{ totals.low }} 至 {{ totals.high }} 之间。加粗一行是当前场景所在的组。</div>
    </div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.study { overflow-wrap:anywhere; }
select { display:block; width:100%; margin-top:.3em; min-height:44px; }
.tools { margin:.6em 0; gap:.35em; }
.tools button { flex:auto; min-height:44px; padding-inline:.48em; }
.tools button[aria-pressed=true] { background:#1757ad; color:white; }
.steps { padding:0; margin:.6em 0; list-style:none; }
.steps li { display:flex; justify-content:space-between; flex-wrap:wrap; column-gap:.45em; padding:.24em 0; margin:0; border-bottom:1px solid var(--vp-c-divider); }
.steps code { font-size:.85em; white-space:normal; overflow-wrap:anywhere; }
.category,.active { color:var(--mark); font-weight:650; }
.detail { margin:.5em 0; }
.summary { margin:.9em 0 .3em; }
.stat { display:grid; grid-template-columns:8em 1fr 2em; align-items:center; padding:.18em 0; }
.stat b { text-align:right; }
.track { background:var(--vp-c-divider); height:.5em; border-radius:.25em; overflow:hidden; }
.track i { display:block; height:100%; background:var(--mark); }
@container (max-width:19em) {
  .tools { display:grid; grid-template-columns:1fr; }
  .steps li { display:grid; grid-template-columns:minmax(0,1fr); }
  select { padding-inline:.18em; }
}
</style>
