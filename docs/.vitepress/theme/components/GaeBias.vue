<script setup>
import { computed, ref } from 'vue'
import { gaeBias } from '../utils/gae-bias.mjs'

const gamma = ref(0.9)
const lam = ref(0.8)
const critic = ref('asymmetric-error')
const trial = computed(() => gaeBias(gamma.value, lam.value, critic.value))
</script>

<template>
  <section class="study gae-bias" aria-label="对照根梯度的均值和方差">
    <div class="tools">
      <label>价值预测
        <select v-model="critic">
          <option value="exact">真价值</option>
          <option value="common-child-error">两边都高估</option>
          <option value="asymmetric-error">一高一低</option>
        </select>
      </label>
      <label>折扣 γ
        <select v-model.number="gamma">
          <option :value="0.9">0.9</option>
          <option :value="1">1</option>
        </select>
      </label>
    </div>
    <div class="mix" role="group" aria-label="选择 λ">
      <button v-for="n in [0, 0.8, 1]" :key="n" type="button" :aria-pressed="lam === n" @click="lam = n">λ={{ n }}</button>
    </div>
    <div class="quiet">两组有误差的预测都把起点高估了 0.3 分。下方只列两个后继的误差。</div>
    <div class="fork">
      <div v-for="[key, value] of [['A',trial.ea],['B',trial.eb]]" :key="key">
        选 {{ key }} 后<b>{{ value > 0 ? '+' : '' }}{{ value }}</b>
      </div>
    </div>
    <div class="result" aria-live="polite" aria-atomic="true">
      <div class="kv">精确根梯度<b>{{ trial.target.toFixed(6) }}</b></div>
      <div class="kv">估计的均值<b>{{ trial.mean.toFixed(6) }}</b></div>
      <div class="kv">偏移<b class="offset">{{ trial.bias.toFixed(6) }}</b></div>
      <div class="kv">估计的方差<b>{{ trial.variance.toFixed(6) }}</b></div>
      <div class="reason">
        <template v-if="critic === 'exact'">三个状态的预测都准确。切换 λ，看看方差怎样变。</template>
        <template v-else-if="lam === 1">末步真正终止，两个后继的预测误差都已抵消。</template>
        <template v-else-if="trial.ea === trial.eb">两个后继错得一样多，按路径概率加权后，偏移为零。</template>
        <template v-else>两个后继的误差相差 3 分。根梯度的均值偏高。</template>
      </div>
    </div>
  </section>
</template>

<style scoped src="./study-controls.css"></style>
<style scoped>
.tools { justify-content:space-between; }
.tools select,.mix button { min-height:44px; }
.mix,.fork { display:grid; gap:.4em; margin:.65em 0; }
.mix { grid-template-columns:repeat(3,minmax(0,1fr)); }
.mix button { padding:.3em .05em; }
.mix [aria-pressed=true] { color:var(--vp-c-white); background:var(--vp-c-brand-3); border-color:transparent; }
.fork { grid-template-columns:repeat(2,minmax(0,1fr)); }
.fork > div { border:1px solid var(--vp-c-divider); border-radius:.5em; text-align:center; padding:.4em; }
.fork b { display:block; color:var(--mark); }
.offset { color:var(--alt); }
.reason { border-top:1px solid var(--vp-c-divider); margin-top:.45em; padding-top:.45em; }
</style>
