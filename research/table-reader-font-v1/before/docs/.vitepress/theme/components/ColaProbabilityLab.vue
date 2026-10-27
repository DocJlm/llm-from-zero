<script setup>
import { computed, ref, useId } from 'vue'
import { latentProbability, percent, number } from '../utils/cola-lab.mjs'
const uid = useId(), prior = ref(.5), red = ref(.75), blue = ref(.25), proposal = ref(.5), mode = ref('manual')
const result = computed(() => latentProbability(prior.value, red.value, blue.value, proposal.value, mode.value === 'posterior'))
function reset() { prior.value = .5; red.value = .75; blue.value = .25; proposal.value = .5; mode.value = 'manual' }
function badQ() { prior.value = .99; red.value = 1; blue.value = 1; proposal.value = .01; mode.value = 'manual' }
</script>
<template>
  <section class="cola-lab" data-cola-probability :aria-labelledby="uid+'-title'">
    <header>01 / 两条路，写出同一个甲 <span>有限状态类比 · 精确计算</span></header>
    <h3 :id="uid+'-title'">先把生成概率算清，再看q找到了什么</h3>
    <div class="cola-actions"><button type="button" @click="reset">重置为红蓝各半</button><button type="button" @click="badQ">总写甲，但q选错路线</button></div>
    <div class="cola-controls">
      <label :for="uid+'-prior'">先验抽红卡：{{percent(prior)}}<input :id="uid+'-prior'" v-model.number="prior" type="range" min="0.01" max="0.99" step="0.01" /></label>
      <label :for="uid+'-red'">红卡写甲：{{percent(red)}}<input :id="uid+'-red'" v-model.number="red" type="range" min="0.01" max="1" step="0.01" /></label>
      <label :for="uid+'-blue'">蓝卡写甲：{{percent(blue)}}<input :id="uid+'-blue'" v-model.number="blue" type="range" min="0.01" max="1" step="0.01" /></label>
      <label :for="uid+'-mode'">编码器q怎样选卡<select :id="uid+'-mode'" v-model="mode"><option value="manual">手动指定q</option><option value="posterior">让q等于精确后验</option></select></label>
    </div>
    <label v-if="mode==='manual'" :for="uid+'-proposal'">q选红卡：{{percent(proposal)}}<input :id="uid+'-proposal'" v-model.number="proposal" type="range" min="0.01" max="0.99" step="0.01" /></label>
    <p v-else class="cola-note">现在q采用精确后验，不对滑杆刻度取整；改变生成模型时，q也会跟着更新。</p>
    <div class="cola-routes" aria-label="生成甲的两条路径">
      <div v-for="(joint,i) in result.joint" :key="i"><strong>{{i===0?'红卡路线':'蓝卡路线'}}</strong><span>{{percent(result.prior[i])}} × {{percent(result.decoder[i])}}</span><span>贡献 {{percent(joint)}}</span><div class="cola-bar" aria-hidden="true"><i :class="i===0?'red':'blue'" :style="{width:percent(joint)}" /></div></div>
    </div>
    <div class="cola-stats" aria-live="polite">
      <p>甲的真实概率<strong data-cola-marginal>{{percent(result.marginal)}}</strong><span>两条路线的贡献相加</span></p>
      <p>看到甲后，红卡占比<strong data-cola-posterior>{{percent(result.posterior[0])}}</strong><span>红卡且甲 ÷ 甲的总概率</span></p>
    </div>
    <div class="cola-equation" aria-live="polite"><span>真实log概率 <b data-cola-logp>{{number(result.logProbability)}}</b></span><span>＝ 下界 <b data-cola-elbo>{{number(result.elbo)}}</b></span><span>＋ 后验KL <b data-cola-gap>{{number(result.gap)}}</b></span></div>
    <p class="cola-note" data-cola-q>当前q选红卡{{percent(result.q[0])}}；真实后验选红卡{{percent(result.posterior[0])}}。{{mode==='posterior'?'两者一致，下界贴到真实log概率。':'改变q会改变估计下界，却不改变上面的生成概率。'}}</p>
    <p class="cola-verdict">单事件真实困惑度 <strong data-cola-ppl>{{number(result.truePerplexity)}}</strong>；下界对应的估计值 <strong data-cola-estimate>{{number(result.elboPerplexity)}}</strong>。这里精确求q的期望，没有有限抽样误差，也没有真实语言模型。</p>
  </section>
</template>
<style scoped src="./cola-lab.css"></style>
