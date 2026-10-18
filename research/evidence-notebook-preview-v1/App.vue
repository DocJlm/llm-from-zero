<script setup>
import EvidenceNotebookLab from '../../docs/.vitepress/theme/components/EvidenceNotebookLab.vue'
const modes=['geometry','clock','citation','version','receipt','denominator']
</script>
<template><main class="vp-doc qa-page"><p class="qa-scope">零基础入门大模型 · 1618机制局部审校</p><h1>把一条判断带回原件</h1><p>这页只预览六个作者交互算例，采用服务端渲染后由浏览器接管。它不是正式章节或公开站点。</p><EvidenceNotebookLab v-for="mode in modes" :key="mode" :mode="mode" /></main></template>
<style>.qa-page{max-width:860px;margin:0 auto;padding:44px 24px 80px}.qa-page>h1{font-size:34px;line-height:1.4}.qa-scope{font-size:13px;color:var(--vp-c-text-2)}@media(max-width:620px){.qa-page{padding:28px 12px 50px}.qa-page>h1{font-size:28px}}</style>
