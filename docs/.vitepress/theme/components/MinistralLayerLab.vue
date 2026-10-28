<script setup>
import { computed, ref, useId } from 'vue'
import { calibrationScores, layerOrderState } from '../utils/ministral3.mjs'
const uid = useId(), x = ref(1), y = ref(2), keep = ref(2), inverse = ref(false), compare = ref(false)
const state = computed(() => layerOrderState(x.value, y.value, keep.value, inverse.value))
const name = i => ['A', 'B', 'C'][i]
function reset() { x.value = 1; y.value = 2; keep.value = 2; inverse.value = false; compare.value = false }
</script>
<template>
  <section class="ministral-lab" data-ministral-layer :aria-labelledby="uid + '-title'">
    <header>01 / 选哪些层，与先算哪一层<span>固定二维公式；不是 Transformer 层或模型预测</span></header>
    <h3 :id="uid + '-title'">B 的分数更高，就应该先执行 B 吗</h3>
    <div class="mn-controls">
      <label :for="uid + '-x'">输入第一项：{{ x }}<input :id="uid + '-x'" v-model.number="x" data-layer-x type="range" min="-3" max="3" /></label>
      <label :for="uid + '-y'">输入第二项：{{ y }}<input :id="uid + '-y'" v-model.number="y" data-layer-y type="range" min="-3" max="3" /></label>
      <label :for="uid + '-keep'">保留层数<select :id="uid + '-keep'" v-model.number="keep" data-layer-keep><option :value="1">1 层</option><option :value="2">2 层</option><option :value="3">3 层</option></select></label>
    </div>
    <ol class="mn-layers" aria-label="原网络顺序为 A、B、C">
      <li v-for="(score, i) in calibrationScores" :key="i" :class="{ 'mn-kept': state.ordered.includes(i) }">
        <b>{{ name(i) }} <span>{{ state.ordered.includes(i) ? '保留' : '移除' }}</span></b>
        <p>{{ ['(x, y) → (x＋2y, y)', '(x, y) → (x, x＋y)', '(x, y) → (2x, y)'][i] }}</p>
        <small>固定校准分数 {{ score }}<template v-if="inverse">；倒数 {{ state.scores[i].toFixed(3) }}</template></small>
      </li>
    </ol>
    <p class="mn-note">分数是为本例设定的校准观察；拖动输入只重算前向，不会重新校准。分数较高只决定入选，不授权改变原网络顺序。</p>
    <label class="mn-check"><input v-model="inverse" data-layer-inverse type="checkbox" />错误对照：把输出/输入范数比取倒数</label>
    <div class="mn-result" role="status" aria-live="polite">
      <b data-layer-status>入选排名 {{ state.ranked.map(name).join('、') }}；执行 {{ state.ordered.map(name).join(' → ') }}</b>
      <p data-layer-correct>{{ state.correct.steps.map(s => `${s.layer === null ? '输入' : name(s.layer)} (${s.vector.join(', ')})`).join(' → ') }}</p>
    </div>
    <label class="mn-check"><input v-model="compare" data-layer-compare type="checkbox" />比较按分数排名直接重排层</label>
    <div v-if="compare" class="mn-warning" data-layer-wrong>
      <b>重排路径：{{ state.ranked.map(name).join(' → ') }}</b>
      <p>{{ state.wrong.steps.map(s => `${s.layer === null ? '输入' : name(s.layer)} (${s.vector.join(', ')})`).join(' → ') }}</p>
      <p>{{ state.sameOrder ? '两条路径的层顺序相同，没有发生重排。只保留一层时就是这种情况。' : state.sameOutput ? '这个输入恰好得到相同结果。不能由一次相等推断两个网络等价；换一个输入继续比较。' : '输出已经不同：保留相同层，也可能因执行顺序改变而变成另一个网络。' }}</p>
    </div>
    <button type="button" data-layer-reset @click="reset">恢复输入 (1, 2)，保留两层</button>
  </section>
</template>
<style scoped src="./ministral3-lab.css"></style>
