<script setup>
import { computed, ref } from 'vue'
import traces from '../../../../research/first-edition-review/part15-recovery-traces.json'

const index = ref(1)
const row = computed(() => traces[index.value])
const names = {
  created:'建立任务', proposal_admitted:'接受提议', dispatch_reserved:'预留派发',
  recovery_reserved:'预留恢复', receipt_query_reserved:'预留回执查询', receipt_absent:'工具确认没有回执',
  receipt_accepted:'应用接受回执', final_committed:'提交最终状态'
}
</script>

<template>
  <section class="recovery-record" aria-label="查看中断后的保存记录">
    <label>进程退出的位置
      <select v-model.number="index">
        <option v-for="(item,i) in traces" :key="item.case" :value="i">{{ item.case }} · {{ item.label }}</option>
      </select>
    </label>
    <div aria-live="polite">
      <p>工具库里有 <strong>{{ row.cards }} 张卡、{{ row.backend_receipts }} 份回执</strong>。应用接受了 <strong>{{ row.accepted }} 份回执</strong>。</p>
      <p>派发预留 {{ row.dispatches }} 次，回执查询预留 {{ row.queries }} 次。两次子进程退出码依次为 {{ row.exit_codes.join('、') }}。</p>
      <ol aria-label="按提交顺序排列的应用事件">
        <li v-for="(event,i) in row.events" :key="i">{{ names[event] }} <code>{{ event }}</code></li>
      </ol>
    </div>
  </section>
</template>

<style scoped>
.recovery-record { margin: 1.25rem 0; padding: 1rem; border: 1px solid var(--vp-c-divider); border-radius: .55rem; }
label { display: grid; gap: .4rem; width: fit-content; max-width: 100%; font-weight: 600; }
select { width: 100%; min-width: 0; padding: .35rem; border: 1px solid var(--vp-c-divider); border-radius: .3rem; background: var(--vp-c-bg); color: var(--vp-c-text-1); }
ol { margin-bottom: 0; }
code { overflow-wrap: anywhere; }
</style>
