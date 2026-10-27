<!-- Section widths, bands and type hierarchy adapted from easy-vibe HomeFeatures.vue / HomeSection.css. -->
<script setup>
import { withBase } from 'vitepress'
const entrances = [
  { number: '01', title: '系统课程', subtitle: '沿着一条路，逐步学下去。', description: '从文件、终端和 Python 开始。每学一个概念，就用例子、公式和代码把它弄清楚。', path: 'course', action: '查看学习路线' },
  { number: '02', title: '模型专题', subtitle: '打开模型，看看它为什么这样设计。', description: '对照架构、数据和训练阶段，追踪关键版本的变化。分清已经公开的细节和仍然未知的部分。', path: 'models', action: '阅读模型专题' },
  { number: '03', title: '论文与博客带读', subtitle: '从作者的问题，读到实验的证据。', description: '一起读方法、公式、图表和附录。理解一个结果，也检查它在什么条件下成立。', path: 'papers', action: '开始读原文' },
  { number: '04', title: '实验与资源', subtitle: '动手试一次，再解释发生了什么。', description: '从 CPU 上的小实验做起。记录数据、配置和结果，估算内存与计算量，再决定怎样扩大实验。', path: 'labs', action: '打开实验手册' }
]
</script>

<template>
  <main class="learning-home">
    <section class="home-intro home-width" aria-labelledby="home-title">
      <div class="intro-copy">
        <p class="eyebrow">零基础入门大模型</p>
        <h1 id="home-title">从第一行代码，<br />走到大模型。</h1>
        <p class="intro-description">先弄清模型怎样从数据中学习，再亲手训练、阅读源码，读懂论文里的证据。</p>
        <div class="home-actions">
          <a class="primary-action" :href="withBase('/zh-cn/course/01-understanding-models/model-parameters-training')">从第一课开始 <span aria-hidden="true">↗</span></a>
          <a :href="withBase('/zh-cn/course/')">浏览课程 <span aria-hidden="true">→</span></a>
        </div>
        <a class="reading-return" :href="withBase('/zh-cn/reading')">我的阅读与收藏 <span aria-hidden="true">→</span></a>
      </div>
      <figure class="intro-figure">
        <img class="no-viewer" :src="withBase('/images/foundations/training-and-inference-v1.png')" alt="训练时根据样本调整参数；推理时使用已经确定的参数处理新输入。" width="1536" height="1024" fetchpriority="high" />
        <figcaption>第一课，从一个可以亲手调整的参数说起。</figcaption>
      </figure>
    </section>

    <section class="home-band" aria-labelledby="entrances-title">
      <div class="home-width">
        <p class="eyebrow">四个入口，互相连通</p>
        <h2 id="entrances-title">先找到你想弄懂的问题。</h2>
        <p class="section-description">第一次接触大模型，从系统课程开始；带着具体问题来，可以直接进入模型、原文或实验。文章开头会告诉你需要哪些基础。</p>
        <div class="entrance-list">
          <article v-for="entry in entrances" :key="entry.path" class="entrance-row">
            <span class="entrance-number" aria-hidden="true">{{ entry.number }}</span>
            <div class="entrance-heading"><p>{{ entry.title }}</p><h3>{{ entry.subtitle }}</h3></div>
            <div class="entrance-detail"><p>{{ entry.description }}</p><a :href="withBase(`/zh-cn/${entry.path}/`)">{{ entry.action }} <span aria-hidden="true">→</span></a></div>
          </article>
        </div>
      </div>
    </section>

    <section class="home-width home-example" aria-labelledby="example-title">
      <div>
        <p class="eyebrow">把一个问题追到底</p>
        <h2 id="example-title">训练得更久，<br />每道题都会答得更好吗？</h2>
        <p class="section-description">用 Pythia 的三个训练检查点做一次小实验。先看真实输出，再回到模型结构与论文，检查“总体损失下降”究竟能说明什么。</p>
      </div>
      <ol class="example-steps">
        <li><a :href="withBase('/zh-cn/models/pythia')"><span>读模型</span><strong>Pythia 为什么保留训练过程</strong><span aria-hidden="true">↗</span></a></li>
        <li><a :href="withBase('/zh-cn/papers/pythia')"><span>读证据</span><strong>怎样读懂基线、图表和消融</strong><span aria-hidden="true">↗</span></a></li>
        <li><a :href="withBase('/zh-cn/labs/checkpoint-observer')"><span>做实验</span><strong>比较三个检查点的预测和续写</strong><span aria-hidden="true">↗</span></a></li>
        <li><a :href="withBase('/zh-cn/resources/memory-ledger')"><span>算资源</span><strong>把参数、缓存和训练状态分开算</strong><span aria-hidden="true">↗</span></a></li>
      </ol>
    </section>
  </main>
</template>

<style scoped>
:global(.VPHome > .vp-doc.container) { max-width: none; padding: 0; }
.learning-home { color: var(--vp-c-text-1); }
.home-width { max-width: 1280px; margin: 0 auto; padding-left: 40px; padding-right: 40px; }
.home-intro { display: grid; grid-template-columns: 1.05fr 1fr; gap: 48px; align-items: center; padding-top: 80px; padding-bottom: 88px; }
.eyebrow { font-size: 18px; font-weight: 600; margin: 0 0 20px; color: var(--vp-c-text-2); }
h1, h2, h3 { font-weight: 700; letter-spacing: -.034em; text-wrap: balance; }
h1 { font-size: clamp(40px, 4.7vw, 64px); line-height: 1.15; margin: 0; }
.intro-description { font-size: 20px; line-height: 1.7; color: var(--vp-c-text-2); margin: 26px 0; max-width: 27em; }
.home-actions { display: flex; flex-wrap: wrap; gap: 22px; align-items: center; }
a { color: var(--vp-c-brand-1); }
a:hover { text-decoration: underline; text-underline-offset: 5px; }
.primary-action { background: #0071e3; color: white; border-radius: 999px; padding: 12px 22px; font-weight: 600; }
.reading-return { display: inline-block; margin-top: 24px; font-size: 14px; }
.intro-figure { margin: 0; }
.intro-figure img { width: 100%; height: auto; border-radius: 20px; }
figcaption { font-size: 13px; color: var(--vp-c-text-2); margin-top: 12px; text-align: center; }
.home-band { padding: 64px 0; background: #f5f5f7; }
:global(.dark .learning-home .home-band) { background: var(--vp-c-bg-soft); }
h2 { font-size: clamp(30px, 3.6vw, 48px); line-height: 1.25; margin: 0 0 22px; margin-top: 0 !important; }
.section-description { max-width: 760px; color: var(--vp-c-text-2); font-size: 18px; line-height: 1.85; }
.entrance-list { margin-top: 42px; }
.entrance-row { display: grid; grid-template-columns: 50px 1fr 1fr; gap: 28px; border-top: 1px solid var(--vp-c-divider); padding: 34px 0; }
.entrance-row:last-child { padding-bottom: 0; }
.entrance-number { color: var(--vp-c-text-2); font-size: 14px; font-variant-numeric: tabular-nums; padding-top: 3px; }
.entrance-heading p { margin: 0 0 12px; color: var(--vp-c-brand-1); font-size: 14px; font-weight: 600; }
h3 { font-size: 26px; line-height: 1.5; margin: 0; }
.entrance-detail p { font-size: 16px; line-height: 1.8; margin: 0 0 14px; color: var(--vp-c-text-2); }
.entrance-detail a { font-size: 15px; }
.home-example { padding-top: 80px; padding-bottom: 88px; display: grid; grid-template-columns: 1fr 1fr; gap: 64px; }
.example-steps { list-style: none; padding: 0; margin: 0; align-self: center; }
.example-steps li { border-bottom: 1px solid var(--vp-c-divider); }
.example-steps a { display: grid; grid-template-columns: auto 1fr auto; gap: 18px; align-items: center; padding: 24px 0; }
.example-steps span:first-child { font-size: 13px; color: var(--vp-c-text-2); }
.example-steps strong { font-size: 17px; font-weight: 500; color: var(--vp-c-text-1); }
@media (max-width: 860px) {
  .home-width { padding-left: 24px; padding-right: 24px; }
  .home-intro { grid-template-columns: 1fr; gap: 34px; padding-top: 44px; padding-bottom: 48px; }
  .intro-figure { max-width: 580px; }
  .intro-description { font-size: 18px; }
  .home-band { padding: 44px 0; }
  .entrance-row { grid-template-columns: 28px 1fr; gap: 16px; padding: 28px 0; }
  .entrance-detail { grid-column: 2; }
  h3 { font-size: 23px; }
  .home-example { grid-template-columns: 1fr; gap: 20px; padding-top: 48px; padding-bottom: 56px; }
  .example-steps a { gap: 14px; }
}
</style>
