<script setup>
import { computed, ref, useId } from 'vue'
import { ratingDistribution, jointBounds, originalOverlap, VIDEO_REPORT } from '../utils/seed-video.mjs'
const uid = useId(), example = ref('originalA'), profile = ref('original'), same = ref(true), shift = ref(0), denominator = ref(20)
const rating = computed(() => example.value === 'aesthetic15' || example.value === 'aesthetic20' ? VIDEO_REPORT[example.value] : ratingDistribution(example.value === 'originalA' ? [0,0,80,0,20] : example.value === 'originalB' ? [0,30,0,70,0] : [0,0,0,0,0]))
const overlap = computed(() => originalOverlap(shift.value))
const rates = computed(() => profile.value === 'original' ? overlap.value.marginal : VIDEO_REPORT[profile.value])
const bounds = computed(() => jointBounds(rates.value, profile.value === 'original' || same.value))
const percent = n => n === null ? '无定义' : (100*n).toFixed(2)+'%'
const labels = computed(() => profile.value === 'original' ? ['条件1','条件2','条件3','条件4','条件5','条件6'] : profile.value === 't2v' ? ['动作','视频遵循','美学','声音质量','音画同步','声音遵循'] : ['动作','视频遵循','图像保留','声音质量与表现力','音画同步','声音遵循'])
function reset() { example.value = 'originalA'; profile.value = 'original'; same.value = true; shift.value = 0; denominator.value = 20 }
</script>
<template>
  <section class="seed-video-lab" data-video-evidence :aria-labelledby="uid+'-title'">
    <header>03 / 评分与范围 <span>原创分布 + 标明来源的历史表格</span></header>
    <h3 :id="uid+'-title'">平均分没有告诉你的事</h3>
    <div class="sv-controls"><label :for="uid+'-example'">选择评分例子<select :id="uid+'-example'" v-model="example" data-evidence-example><option value="originalA">原创A：80个3分、20个5分</option><option value="originalB">原创B：30个2分、70个4分</option><option value="empty">原创：尚无样本</option><option value="aesthetic15">报告：1.5的T2V美学</option><option value="aesthetic20">报告：2.0的T2V美学</option></select></label></div>
    <div class="sv-verdict" role="status" aria-live="polite"><strong data-evidence-mean>平均分：{{rating.mean === null ? '无定义' : rating.mean.toFixed(2)}}</strong><p>{{example.startsWith('aesthetic') ? '原报告表1、2，固定历史结果；没有公开逐样本评分，不能反推出完整分布。' : example === 'empty' ? '没有评分时，平均数和通过比例均无定义。' : '两组原创例子都有100个评分，平均分都是3.40，但门槛比例不同。'}}</p></div>
    <div v-for="(rate,i) in rating.rates" :key="i" class="sv-rate"><div class="sv-cost-label"><span>{{['可用：至少3分','满意：至少4分','惊喜：5分'][i]}}</span><b :data-evidence-rate="i">{{percent(rate)}}</b></div><div class="sv-track" aria-hidden="true"><span class="sv-part-0" :style="{width:(rate ?? 0)*100+'%'}"></span></div></div>
    <h4>六项都要对，成功率是多少</h4>
    <div class="sv-controls"><label :for="uid+'-profile'">单维通过比例<select :id="uid+'-profile'" v-model="profile" data-evidence-profile><option value="original">原创：六项各90%</option><option value="t2v">报告：2.0 T2V可用比例</option><option value="i2v">报告：2.0 I2V可用比例</option></select></label>
      <label v-if="profile==='original'" :for="uid+'-shift'">每项失败名单向后移动：{{shift}}人<input :id="uid+'-shift'" v-model.number="shift" type="range" min="0" max="10" step="1" data-evidence-shift /></label>
    </div>
    <label v-if="profile!=='original'" class="sv-check"><input v-model="same" type="checkbox" data-evidence-population /> 暂且假设六项在同一批请求上评价</label>
    <div class="sv-mini-rates"><div v-for="(r,i) in rates" :key="i"><span>{{labels[i]}}</span><b>{{percent(r)}}</b></div></div>
    <div class="sv-verdict" :class="{warning:!bounds}" role="status" aria-live="polite"><strong data-evidence-bounds>{{bounds ? '条件界：'+percent(bounds.lower)+' ～ '+percent(bounds.upper) : '分母不对应，不能计算这个联合界'}}</strong>
      <p v-if="profile==='original'" data-evidence-actual>这100人的真实联合通过比例：{{percent(overlap.joint)}}。滑块只移动失败名单，六个单维比例始终是90%。</p>
      <p v-else>这是由边际比例推导的条件范围，不是论文报告的联合成功率。没有逐样本对应关系，不能选择其中一个数当作实测。</p>
    </div>
    <h4>任务支持数也要说明分母</h4>
    <div class="sv-controls"><label :for="uid+'-denominator'">统计范围<select :id="uid+'-denominator'" v-model.number="denominator" data-evidence-denominator><option :value="20">表25中显示的20行</option><option :value="22">再计正文提到的2项全不支持</option></select></label></div>
    <div class="sv-mini-rates"><div v-for="(n,i) in VIDEO_REPORT.support" :key="i"><span>{{['Seedance2.0','Kling3 Omni','Vidu Q2 Pro','Kling O1'][i]}}</span><b :data-evidence-support="i">{{n}} / {{denominator}}</b></div></div>
    <p class="sv-note">这是2026年报告的支持范围记录。多出的两项来自正文，未伪装成表中原有行；支持数量不代表生成质量，也不代表今天的服务接口。</p>
    <button type="button" @click="reset" data-evidence-reset>恢复原创评分例子</button>
  </section>
</template>
<style scoped src="./seed-video-lab.css"></style>
