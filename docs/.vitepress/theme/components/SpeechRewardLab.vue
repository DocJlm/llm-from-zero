<script setup>
import { computed, ref, useId } from 'vue'
import { timeReward, rewardChoices, lagReward, adaptiveKL } from '../utils/seed-audio.mjs'
const uid=useId(),ratio=ref(.5),qualityWeight=ref(0),lag=ref(1),gain=ref(1),klRatio=ref(.5)
const reward=computed(()=>timeReward(ratio.value,.5)),choices=computed(()=>rewardChoices(qualityWeight.value)),kl=computed(()=>adaptiveKL(gain.value,klRatio.value))
function reset(){ratio.value=.5;qualityWeight.value=0;lag.value=1;gain.value=1;klRatio.value=.5}
</script>
<template>
  <section class="seed-audio-lab" data-speech-reward :aria-labelledby="uid+'-title'">
    <header>03 / 奖励的边界<span>公开公式＋原创候选，非训练日志</span></header>
    <h3 :id="uid+'-title'">少说一半，也可能拿满时长奖励</h3>
    <div class="sa-controls"><label :for="uid+'-ratio'">输出时长 / 参考时长：{{ratio.toFixed(2)}}<input :id="uid+'-ratio'" v-model.number="ratio" data-reward-ratio type="range" min="0" max="3" step=".05" /></label></div>
    <div class="sa-result" role="status" aria-live="polite"><strong data-reward-time>时长奖励：{{reward.toFixed(2)}}</strong><p>此处取c=0.5。所有不超过参考时长的候选都得到1；公式本身无法知道它是说得紧凑，还是漏掉了后半句。</p></div>
    <div class="sa-controls"><label :for="uid+'-quality'">原创质量权重：{{qualityWeight.toFixed(1)}}<input :id="uid+'-quality'" v-model.number="qualityWeight" data-reward-quality type="range" min="0" max="2" step=".1" /></label></div>
    <div class="sa-scroll" role="region" aria-label="三个原创候选的奖励，窄屏可横向滚动" tabindex="0"><table>
      <caption>总分＝时长奖励＋质量权重×质量</caption><thead><tr><th scope="col">候选</th><th scope="col">时长比</th><th scope="col">原创质量分</th><th scope="col">时长奖励</th><th scope="col">总分</th></tr></thead>
      <tbody><tr v-for="(r,i) in choices" :key="r.label"><th scope="row">{{r.label}}</th><td>{{r.ratio}}</td><td>{{r.quality}}</td><td>{{r.time.toFixed(2)}}</td><td :data-reward-total="i">{{r.total.toFixed(2)}}</td></tr></tbody>
    </table></div>
    <p class="sa-note">质量分是为了说明权衡而预先指定的数字，未调用翻译裁判；这不是论文训练中的权重，也省略了其各奖励的批内标准化。</p>
    <h4>等待奖励也有平坦区</h4>
    <div class="sa-controls"><label :for="uid+'-lag'">平均等待：{{lag.toFixed(1)}}秒，阈值2秒<input :id="uid+'-lag'" v-model.number="lag" data-reward-lag type="range" min="0" max="6" step=".5" /></label></div>
    <p role="status" aria-live="polite">−max(2, 平均等待)＝<strong data-reward-lag-value>{{lagReward(lag,2).toFixed(2)}}</strong>。从1秒降到0秒，这一项仍不变。</p>
    <h4>KL控制器的系数不能变成负数</h4>
    <div class="sa-controls"><label :for="uid+'-gain'">控制增益：{{gain.toFixed(1)}}<input :id="uid+'-gain'" v-model.number="gain" data-reward-gain type="range" min="0" max="6" step=".5" /></label><label :for="uid+'-kl'">观察KL / 目标KL：{{klRatio.toFixed(1)}}<input :id="uid+'-kl'" v-model.number="klRatio" data-reward-kl type="range" min="0" max="2" step=".1" /></label></div>
    <div class="sa-result" :class="{warning:!kl.positive}" role="status" aria-live="polite"><strong data-reward-factor>β乘数：{{kl.factor.toFixed(2)}}；{{kl.positive?'本输入仍为正':'失去正系数条件'}}</strong><p>误差先夹在−0.2到0.2，再乘1＋增益×误差。增益为5且误差−0.2时乘数为0；取更大会变负。原报告没有给实际增益，本例用于检查公式边界。</p></div>
    <button type="button" data-reward-reset @click="reset">恢复奖励反例</button>
  </section>
</template>
<style scoped src="./seed-audio-lab.css"></style>
