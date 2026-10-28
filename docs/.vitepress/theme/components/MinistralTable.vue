<script setup>
const props = defineProps({ label: { type: String, required: true }, minWidth: { type: Number, default: 760 } })
</script>
<template>
  <div class="ministral-numeric-table" data-ministral-table>
    <p>左右滚动查看完整表格；数字保持整行。聚焦表格后也可用方向键滚动。</p>
    <div class="mn-numeric-scroll" data-numeric-scroll role="region" tabindex="0" :aria-label="props.label" :style="{ '--mn-table-width': `${props.minWidth}px` }"><slot /></div>
  </div>
</template>
<style scoped>
.ministral-numeric-table{max-width:100%;min-width:0;margin:1.2rem 0}.ministral-numeric-table>p{font-size:.9em;color:var(--vp-c-text-2);margin:.6rem 0}.mn-numeric-scroll{max-width:100%;overflow-x:auto;overscroll-behavior-x:contain;border:1px solid var(--vp-c-divider)}.mn-numeric-scroll:focus-visible{outline:3px solid var(--vp-c-brand-1);outline-offset:3px}.mn-numeric-scroll :deep(table){display:table;table-layout:auto;width:max-content;min-width:var(--mn-table-width);max-width:none;margin:0;font-size:.9em}.mn-numeric-scroll :deep(th),.mn-numeric-scroll :deep(td){font-size:inherit;font-variant-numeric:tabular-nums;overflow-wrap:normal;word-break:normal;padding:.55rem .75rem}.mn-numeric-scroll :deep(td){white-space:nowrap}.mn-numeric-scroll :deep(th){white-space:normal;max-width:13em}
</style>
