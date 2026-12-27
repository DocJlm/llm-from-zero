<script setup>
import { withBase } from 'vitepress'
import DiffusionPreview from './DiffusionPreview.vue'
import { chainRoot, galleryRoot } from '../utils/diffusion-previews.mjs'
// The route includes the comparison code before a reader chooses a file.

defineProps({ material: { type: Object, required: true }, localImage: String })
</script>

<template>
  <div class="media-sources">
    <p v-if="material.detail" class="detail">{{ material.detail }}</p>
    <div v-for="group in material.groups" :key="group.paths[0]" class="origin">
      <strong>{{ group.topic }}</strong>
      <a class="lesson" :href="withBase(group.link)">{{ group.title }}</a>
      <a v-if="group.credit" class="credit" :href="withBase(group.credit)" download>另存来源与修改说明</a>
      <DiffusionPreview v-if="group.paths[0].startsWith(chainRoot) || group.paths[0].startsWith(galleryRoot)"
        :paths="group.paths" :local-image="localImage" />
      <ul class="places">
        <li v-for="path in group.paths.slice(0, 3)" :key="path">
          <a :href="withBase('/'+path)" download>{{ path }}</a>
        </li>
      </ul>
      <details v-if="group.paths.length > 3">
        <summary>其余 {{ group.paths.length - 3 }} 个文件位置</summary>
        <ul class="places">
          <li v-for="path in group.paths.slice(3)" :key="path">
            <a :href="withBase('/'+path)" download>{{ path }}</a>
          </li>
        </ul>
      </details>
    </div>
    <div v-if="material.packages.length" class="bundles">
      <strong>这些 ZIP 也有相同内容</strong>
      <a v-for="zip in material.packages" :key="zip.hash" :href="withBase(zip.link)">
        <span>{{ zip.name }}</span> <span class="next">查看下载入口 →</span>
      </a>
    </div>
    <p v-else class="scope">在现用 ZIP 的第一层同类文件中未找到相同内容。预览图可能由原始数据另行导出。</p>
    <p class="scope">文件相同，所在步骤和用途可能不同。点文件路径可另存副本。请按<a href="#material-evidence">素材的来源说明</a>核对使用范围。</p>
  </div>
</template>

<style scoped>
.media-sources { min-width: 0; line-height: 1.55; overflow-wrap: anywhere; }
.origin, .bundles { border-top: 1px solid var(--edge); margin-top: .8em; padding-top: .8em; }
.origin strong, .bundles strong { display: block; }
.origin .lesson, .origin .credit, .bundles a {
  display: block; width: fit-content; max-width: 100%; margin-top: .4em;
}
.places { list-style: none; margin: .6em 0; padding: 0; }
.places li { padding: .45em .7em; background: var(--vp-c-bg-soft); border-radius: .4em; }
.places li + li { margin-top: .3em; }
.places a, .bundles span { font: .9em/1.65 var(--vp-font-family-mono); overflow-wrap: anywhere; }
.places a { display: block; }
.bundles .next { display: inline-block; font: inherit; font-size: .93em; }
.detail, .scope { margin: .7em 0; font-size: .95em; line-height: 1.65; }
.scope { color: var(--vp-c-text-2); }
details > summary { cursor: pointer; color: var(--vp-c-brand-1); padding: .6em 0; }
</style>
