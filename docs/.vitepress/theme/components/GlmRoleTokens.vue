<script setup>
import { ref, computed } from 'vue'
import examples from '../data/glm-role-examples.json'
import { compareRole } from '../utils/glm-role.mjs'

const roles = ['系统', '用户', '助手', '工具结果']
const modes = ['只给词表', '读默认配置', '再开标记识别']
const labels = ['把文字连起来编码', '按角色和正文构造消息']
const role = ref(0)
const mode = ref(1)
const example = computed(() => examples[role.value])
const view = computed(() => compareRole(example.value, mode.value))
</script>

<template>
  <section class="study glm-roles" aria-label="比较 ChatGLM3 的角色编号">
    <div class="select" role="group" aria-label="换一个角色">
      <button v-for="(r,i) in roles" :key="r" type="button" :aria-pressed="role === i"
              @click="role = i">{{ r }}</button>
    </div>
    <div class="sample">
      <span class="literal">&lt;|{{ example.role }}|&gt;</span><span>↵</span>
      <span>{{ example.content }}</span>
    </div>
    <div class="quiet">换一种文字编码方式，下面的消息构造结果保持不变。</div>
    <div class="select methods" role="group" aria-label="选择文字编码方式">
      <button v-for="(m,i) in modes" :key="m" type="button" :aria-pressed="mode === i"
              @click="mode = i">{{ m }}</button>
    </div>
    <div class="legend">
      <span class="text">拆开的标记</span>
      <span class="role">角色编号</span>
      <span class="tail">换行与正文</span>
    </div>
    <div v-for="(line,i) in view.lines" :key="i" class="encoding">
      <div class="caption"><b>{{ labels[i] }}</b><span>共 {{ line.tokens.length }} 个编号</span></div>
      <div class="tokens">
        <span v-for="(token,n) in line.tokens" :key="n" :class="token.kind"
              :aria-label="(n+1)+' 号位，'+token.id">{{ token.id }}</span>
      </div>
      <div class="back">解码　<span>{{ line.visible }}</span></div>
    </div>
    <div class="quiet">↵ 表示换行，␣ 表示空格。位置从 1 数起。</div>
    <div class="result" aria-live="polite" aria-atomic="true">
      <strong v-if="!view.single">第一行把标记拆成了 {{ example.marker[mode].length }} 个编号。</strong>
      <strong v-else>两行都以角色编号 {{ example.command }} 开始。</strong>
      <div v-if="!view.single">第二行只用 {{ example.command }} 表示这个角色。试试「再开标记识别」。</div>
      <div v-else-if="view.firstDifference">从第 {{ view.firstDifference }} 个位置开始，正文的编码不同。对照解码行里的空格。</div>
      <div v-else>这条例句的全部编号相同。换一个角色，看看这个结论还成立吗？</div>
    </div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.glm-roles {
  --mark:#135a62; --cool:#def2f1; --rust:#8b4314; --warm:#fff0de;
}
.dark .glm-roles {
  --mark:#8fe3dc; --cool:#113c40; --rust:#ffc698; --warm:#3f2b1d;
}
.select, .sample, .legend, .tokens, .caption { display:flex; align-items:baseline; flex-wrap:wrap; gap:.42em; }
.select button { min-height:2.7em; padding:.34em .75em; }
.select button[aria-pressed=true] { color:var(--vp-c-bg); background:var(--mark); border-color:transparent; }
.sample { margin:.9em 0 .6em; font-size:1.1em; font-weight:600; }
.literal, .back span, .tokens span { font-family:var(--vp-font-family-mono); overflow-wrap:anywhere; }
.literal { color:var(--mark); }
.methods { margin:.45em 0 1em; }
.legend, .back { font-size:.9em; }
.legend { margin-bottom:.5em; }
.legend span { padding:.12em .4em; }
.encoding { padding:.7em 0; border-top:1px solid var(--vp-c-divider); }
.caption { justify-content:space-between; }
.caption span { font-size:.9em; color:var(--vp-c-text-2); }
.tokens { gap:.28em; margin:.46em 0; }
.tokens span { text-align:center; padding:.16em .44em; border-radius:.23em; font-size:.94em; }
.text { background:var(--warm); color:var(--rust); border-bottom:2px dotted currentColor; }
.role { background:var(--cool); color:var(--mark); border-bottom:2px solid currentColor; font-weight:650; }
.tail { background:var(--tint); border-bottom:2px solid transparent; }
.result { border-left:3px solid var(--mark); }
.result strong { color:var(--mark); }
@container (max-width:24rem) {
  .select { display:grid; grid-template-columns:1fr 1fr; gap:.35em; }
  .methods button:last-child { grid-column:1 / -1; }
  .select button { padding:.32em .15em; font-size:.91em; }
  .legend { font-size:.8em; }
  .sample, .caption { gap:.08em .36em; }
  .tokens span { padding:.1em .32em; }
}
</style>
