<script setup>
import { computed, ref, useId, watch } from 'vue'
import saved from '../data/image-diffusion-examples.json'
import { clamp,normalDensity,forwardChain,twoPointPosterior,pixelProbability,samplingStep,compareDistributions,resourcePlan,gradientCounterexample,teachingRecord } from '../utils/image-diffusion.mjs'

const props=defineProps({mode:{type:String,default:'forward'}}), uid=useId()
const titles={forward:['01 / 加噪','同一层的分布，怎样连成不同路径'],posterior:['02 / 后验','一个观测，仍然有两个可能原件'],decoder:['03 / 像素','灰度128得到的是哪一段概率'],unet:['04 / 形状','下去再上来，哪些张量被留下了'],sampler:['05 / 采样','固定网络输出，只改变更新约定'],evaluation:['06 / 统计','统计量相同，样本就相同吗'],resources:['07 / 更新','卡数变了，全局目标要保持什么']}
const mode=computed(()=>Object.hasOwn(titles,props.mode)?props.mode:'forward'), title=computed(()=>titles[mode.value])
const fmt=(x,d=5)=>typeof x==='number'?(Number(x.toFixed(d))||0).toLocaleString('zh-CN',{maximumFractionDigits:d}):x===null?'未定义':String(x)
const percent=x=>fmt(x*100,2)+'%'
const beta=ref(.36), x0=ref(1), z1=ref(-1), z2=ref(.5)
const forward=computed(()=>forwardChain({beta:beta.value,x0:x0.value,z1:z1.value,z2:z2.value}))
const forwardPlot=computed(()=>{
  const r=forward.value, values=[r.x0,r.x1,r.x2], means=[r.x0,r.mean1,r.mean2]
  const low=Math.min(...values,...means)-.3,high=Math.max(...values,...means)+.3,y=v=>140-(v-low)/(high-low)*100
  return {values,points:values.map((v,i)=>`${40+i*170},${y(v)}`).join(' '),means:means.map((v,i)=>`${40+i*170},${y(v)}`).join(' '),y}
})
const observation=ref(0), prediction=ref(0), posterior=computed(()=>twoPointPosterior(observation.value,prediction.value))
// Round only SVG coordinates. Server and browser exp() may differ in their last bit.
const point=(x,y)=>x.toFixed(5)+','+y.toFixed(5)
const densityLine=center=>Array.from({length:121},(_,i)=>{const x=-2+i/30;return point(24+(x+2)*100,125-normalDensity((x-center)/.6)/.6*110)}).join(' ')
const pixel=ref(128), mu=ref(0), sigma=ref(1), decoder=computed(()=>pixelProbability(pixel.value,mu.value,sigma.value))
const pixelPlot=computed(()=>{
  const d=decoder.value, sx=x=>24+(x+3)*64
  return {points:Array.from({length:241},(_,i)=>{const x=-3+i/40;return point(sx(x),130-100*Math.exp(-.5*((x-mu.value)/sigma.value)**2))}).join(' '),
    left:sx(d.lower==='-inf'?-3:clamp(d.lower,-3,3)),right:sx(d.upper==='+inf'?3:clamp(d.upper,-3,3))}
})
const stage=ref(0), batch=ref(1), stageScroller=ref(null)
const stageNames=['下行1 · 含下采样','下行2 · 含下采样','下行3 · 含下采样','下行4','中间块','上行1 · 含上采样','上行2 · 含上采样','上行3 · 含上采样','上行4']
const shape=computed(()=>[batch.value,...saved.unet.trace[stage.value].shape.slice(1)])
const skipElements=saved.unet.skips.reduce((s,x)=>s+x.elements_per_sample,0)
const xt=ref(.5),epsilon=ref(.25),eta=ref(0),z=ref(.5),clip=ref('none'),schedule=ref('ddim50-trailing')
const sample=computed(()=>samplingStep({xt:xt.value,epsilon:epsilon.value,eta:eta.value,z:z.value,clip:clip.value}))
const scheduleObservation=computed(()=>saved.schedules[schedule.value])
function samplerPreset(kind){xt.value=kind==='clip'?1:.5;epsilon.value=kind==='clip'?-1:.25;eta.value=kind==='noise'?1:0;z.value=.5;clip.value=kind==='clip'?'keep':'none'}
const comparison=ref('moments'),shift=ref(0),evaluation=computed(()=>compareDistributions(comparison.value,shift.value))
const model=ref('C'),world=ref(1),micro=ref(16),precision=ref('fp32'),showClip=ref(false)
const resource=computed(()=>resourcePlan({parameters:saved.models[model.value].parameters,globalBatch:saved.models[model.value].global_batch,world:world.value,microbatch:micro.value,precision:precision.value}))
const gradients=computed(()=>gradientCounterexample(showClip.value))
function reset(){
  if(mode.value==='forward'){beta.value=.36;x0.value=1;z1.value=-1;z2.value=.5}
  else if(mode.value==='posterior'){observation.value=0;prediction.value=0}
  else if(mode.value==='decoder'){pixel.value=128;mu.value=0;sigma.value=1}
  else if(mode.value==='unet'){stage.value=0;batch.value=1;stageScroller.value?.scrollTo({left:0})}
  else if(mode.value==='sampler'){samplerPreset('base');schedule.value='ddim50-trailing'}
  else if(mode.value==='evaluation'){comparison.value='moments';shift.value=0}
  else {model.value='C';world.value=1;micro.value=16;precision.value='fp32';showClip.value=false}
}
const record=computed(()=>{
  let input,result
  if(mode.value==='forward'){input={beta:beta.value,x0:x0.value,z1:z1.value,z2:z2.value};result=forward.value}
  else if(mode.value==='posterior'){input={observation:observation.value,prediction:prediction.value};result=posterior.value}
  else if(mode.value==='decoder'){input={pixel:pixel.value,mean:mu.value,std:sigma.value};result=decoder.value}
  else if(mode.value==='unet'){input={stage:stage.value,batch:batch.value};result={saved_trace:saved.unet.trace[stage.value],display_shape:shape.value,parameters:saved.unet.parameters,skip_elements_per_sample:skipElements,conditional_skip_bytes:skipElements*batch.value*4,scope:'batch-scaled shapes, no live forward'}}
  else if(mode.value==='sampler'){input={xt:xt.value,epsilon:epsilon.value,eta:eta.value,z:z.value,clip:clip.value,at:.36,as:.64,schedule:schedule.value};result={given_arithmetic:sample.value,separate_saved_library_observation:scheduleObservation.value}}
  else if(mode.value==='evaluation'){input={comparison:comparison.value,shift:shift.value};result=evaluation.value}
  else {input={model:model.value,world:world.value,microbatch:micro.value,precision:precision.value,show_clip:showClip.value};result={resource:resource.value,separate_given_gradients:gradients.value}}
  return teachingRecord(mode.value,input,result,saved.sources)
})
const copied=ref('')
watch(record,()=>{copied.value=''} )
async function copy(){const snapshot=record.value;try{await navigator.clipboard.writeText(snapshot);copied.value=record.value===snapshot?'已复制当前记录':'已复制点击时的记录，条件已改变'}catch{copied.value='请展开下方记录，手动复制'}}
</script>

<template>
  <section class="diffusion-lab" :data-diffusion-mode="mode" :aria-labelledby="uid+'-title'">
    <header><span class="eyebrow">{{ title[0] }}</span><span class="scope">教学算例 · 无模型训练</span></header>
    <h3 :id="uid+'-title'">{{ title[1] }}</h3>
    <template v-if="mode==='forward'">
      <p>两步使用同一 beta。蓝线连接给定噪声下的三个数，虚线表示固定原值后的条件均值；线段仅帮助看顺序。</p>
      <svg viewBox="0 0 420 185" role="img" :aria-label="'给定路径 '+[forward.x0,forward.x1,forward.x2].map(x=>fmt(x)).join('、')" class="plot">
        <polyline :points="forwardPlot.means" class="warm-line dashed"/><polyline :points="forwardPlot.points" class="ink-line"/>
        <g v-for="(v,i) in forwardPlot.values" :key="i"><circle :cx="40+i*170" :cy="forwardPlot.y(v)" r="5" class="ink-fill"/><text :x="40+i*170" :y="forwardPlot.y(v)-12" text-anchor="middle">{{ fmt(v,3) }}</text><text :x="40+i*170" y="174" text-anchor="middle">t={{ i }}</text></g>
      </svg>
      <div class="controls"><label :for="uid+'-beta'">每步 beta {{ fmt(beta,2) }}<input :id="uid+'-beta'" v-model.number="beta" type="range" min="0.05" max="0.75" step="0.01"></label><label :for="uid+'-x0'">原值 {{ fmt(x0,1) }}<input :id="uid+'-x0'" v-model.number="x0" type="range" min="-2" max="2" step="0.1"></label><label :for="uid+'-z1'">给定噪声 z₁ {{ fmt(z1,1) }}<input :id="uid+'-z1'" v-model.number="z1" type="range" min="-2" max="2" step="0.1"></label><label :for="uid+'-z2'">给定噪声 z₂ {{ fmt(z2,1) }}<input :id="uid+'-z2'" v-model.number="z2" type="range" min="-2" max="2" step="0.1"></label></div>
      <div class="scroll" tabindex="0" aria-label="每步的信号项和噪声项"><table><thead><tr><th>时间</th><th>旧值乘系数</th><th>新噪声项</th><th>路径数值</th></tr></thead><tbody><tr v-for="r in forward.rows.slice(1)" :key="r.time"><th>{{ r.time }}</th><td>{{ fmt(r.signal) }}</td><td>{{ fmt(r.noise) }}</td><td>{{ fmt(r.value) }}</td></tr></tbody></table></div>
      <p>下面三种构造的单层均值与方差相同，但两层的条件协方差不同。它们都固定同一个 x₀。</p>
      <div class="stats" aria-live="polite"><div><small>真链 · 新增独立噪声</small><strong>{{ fmt(forward.covariance.markov) }}</strong></div><div><small>两边缘共享一份噪声</small><strong>{{ fmt(forward.covariance.shared) }}</strong></div><div><small>两边缘独立抽噪声</small><strong>0</strong></div></div>
      <p class="note">改变 z₁、z₂会改变这条给定路径，却不会改变分布的协方差；改变 beta 才会改变上面的条件分布。</p>
    </template>
    <template v-else-if="mode==='posterior'">
      <p>原值等概率为−1或1，观测 v=0.8x₀+0.6ε。两条曲线是不同原值对应的观测密度，竖线是你看到的位置。</p>
      <svg viewBox="0 0 450 155" class="plot" role="img" :aria-label="'观测'+fmt(observation)+'，原值1的后验概率'+percent(posterior.p_plus)"><polyline :points="densityLine(-.8)" class="ink-line"/><polyline :points="densityLine(.8)" class="warm-line"/><line :x1="24+(observation+2)*100" :x2="24+(observation+2)*100" y1="20" y2="130" class="marker"/><text x="24" y="149">−2</text><text x="214" y="149">0</text><text x="412" y="149">2</text></svg>
      <div class="controls"><label :for="uid+'-v'">观测 v {{ fmt(observation,2) }}<input :id="uid+'-v'" v-model.number="observation" type="range" min="-1.5" max="1.5" step="0.05"></label><label :for="uid+'-prediction'">你的噪声预测 {{ fmt(prediction,2) }}<input :id="uid+'-prediction'" v-model.number="prediction" type="range" min="-3" max="3" step="any"></label></div>
      <div class="actions"><button @click="observation=0;prediction=0" type="button">对称观测0</button><button @click="observation=.45" type="button">观测0.45</button><button @click="prediction=posterior.mean_noise" type="button">使用最优噪声均值</button></div>
      <div class="probability" role="img" :aria-label="'原值负1概率'+percent(posterior.p_minus)+'，原值正1概率'+percent(posterior.p_plus)"><span :style="{width:posterior.p_minus*100+'%'}"></span><span :style="{width:posterior.p_plus*100+'%'}"></span></div><p class="legend">蓝：x₀=−1，{{ percent(posterior.p_minus) }} · 橙：x₀=1，{{ percent(posterior.p_plus) }}</p>
      <div class="stats" aria-live="polite"><div><small>原值条件均值</small><strong>{{ fmt(posterior.mean_x) }}</strong></div><div><small>最优噪声预测</small><strong>{{ fmt(posterior.mean_noise) }}</strong></div><div><small>无法消除的噪声MSE</small><strong>{{ fmt(posterior.minimum_MSE) }}</strong></div></div>
      <p class="equation">你的MSE {{ fmt(posterior.MSE) }} = 最小值 {{ fmt(posterior.minimum_MSE) }} + 偏离均值的平方 {{ fmt(posterior.excess_MSE) }}</p><p class="note">原值条件均值可以处于−1与1之间。它适合平方误差预测，却不是从两个可能原件中抽出的一个。</p>
    </template>
    <template v-else-if="mode==='decoder'">
      <p>高斯密度曲线下，属于某个整数像素的那一段面积才是概率。两端像素接收无限尾部；图只显示−3至3。</p>
      <svg viewBox="0 0 432 155" class="plot" role="img" :aria-label="'像素'+pixel+'的积分区间 '+decoder.lower+'到'+decoder.upper"><rect :x="pixelPlot.left" y="20" :width="Math.max(1,pixelPlot.right-pixelPlot.left)" height="110" class="region"/><polyline :points="pixelPlot.points" class="ink-line"/><line x1="24" x2="408" y1="130" y2="130" class="axis"/><text x="24" y="149">−3</text><text x="207" y="149">0</text><text x="398" y="149">3</text></svg>
      <p class="legend">阴影标示区间位置；纵轴按当前密度峰值缩放，图外尾部仍计入积分。</p>
      <div class="controls"><label :for="uid+'-pixel'">像素编号 {{ pixel }}<input :id="uid+'-pixel'" v-model.number="pixel" type="range" min="0" max="255" step="1"></label><label :for="uid+'-mu'">高斯均值 {{ fmt(mu,2) }}<input :id="uid+'-mu'" v-model.number="mu" type="range" min="-2" max="2" step="0.05"></label><label :for="uid+'-sigma'">标准差 {{ fmt(sigma,2) }}<input :id="uid+'-sigma'" v-model.number="sigma" type="range" min="0.05" max="1.5" step="0.05"></label></div>
      <div class="actions"><button v-for="k in [0,127,128,255]" :key="k" type="button" @click="pixel=k">像素{{ k }}</button></div>
      <div class="stats" aria-live="polite"><div><small>区间概率 · 数值积分</small><strong>{{ fmt(decoder.probability,9) }}</strong></div><div><small>中心的密度 · 不是概率</small><strong>{{ fmt(decoder.density_at_center,6) }}</strong></div></div>
      <p class="equation">区间：{{ decoder.lower==='-inf'?'−∞':fmt(decoder.lower,6) }} → {{ decoder.upper==='+inf'?'+∞':fmt(decoder.upper,6) }}</p>
      <p class="note">积分使用自适应Simpson，目标绝对误差10⁻¹¹，省略标准高斯±10σ之外不足1.54×10⁻²³的总尾质量。很小的数显示为0，不意味着数学概率严格为0。</p>
    </template>
    <template v-else-if="mode==='unet'">
      <p>选择一个阶段，查看固定C网络的形状。阶段输出来自已保存的一次随机初始化前向；调整batch仅做形状乘法，不运行网络。</p>
      <div ref="stageScroller" class="scroll" tabindex="0" aria-label="U-Net九个阶段，左右滑动查看"><div class="stages"><button v-for="(row,i) in saved.unet.trace" :key="row.name" :aria-pressed="stage===i" @click="stage=i" type="button"><b>{{ i+1 }}</b><span>{{ stageNames[i] }}</span><small>{{ row.shape.slice(1).join('×') }}</small></button></div></div>
      <label :for="uid+'-batch'">推算batch {{ batch }}<input :id="uid+'-batch'" v-model.number="batch" type="range" min="1" max="16" step="1"></label>
      <div class="shape-board"><div><span class="eyebrow">{{ stageNames[stage] }}</span><strong>{{ shape.join(' × ') }}</strong><small>N × C × H × W</small></div><p>{{ saved.unet.trace[stage].name }}<br>输入始终为N×3×32×32；最终投影返回同形噪声估计。</p></div>
      <div class="stats"><div><small>参数 · 不随batch变</small><strong>{{ fmt(saved.unet.parameters,0) }}</strong></div><div><small>12份跳接缓存 · FP32条件算术</small><strong>{{ fmt(skipElements*batch*4/1048576,3) }} MiB</strong></div></div>
      <details><summary>查看12份跳接缓存的形状</summary><div class="scroll" tabindex="0" aria-label="跳接缓存形状"><table><thead><tr><th>保存位置</th><th>单样本 H×W×C</th><th>元素数</th></tr></thead><tbody><tr v-for="s in saved.unet.skips" :key="s.name"><th>{{ s.name }}</th><td>{{ s.shape_HWC.join('×') }}</td><td>{{ fmt(s.elements_per_sample,0) }}</td></tr></tbody></table></div></details>
      <p class="note">跳接表来自历史结构算表，阶段轨迹来自C库，两者分开保存来源。缓存容量不含其他激活、反向与工作区，不是显存峰值；同参数总量也不证明框架逐位相同。</p>
    </template>
    <template v-else-if="mode==='sampler'">
      <p>固定累计系数 aₜ=0.36、aₛ=0.64。所有“网络输出”和z都是给定数字；下面只计算一次更新。</p>
      <div class="controls"><label :for="uid+'-xt'">当前状态 xₜ {{ fmt(xt,2) }}<input :id="uid+'-xt'" v-model.number="xt" type="range" min="-2" max="2" step="0.05"></label><label :for="uid+'-eps'">给定噪声预测 {{ fmt(epsilon,2) }}<input :id="uid+'-eps'" v-model.number="epsilon" type="range" min="-2" max="2" step="0.05"></label><label :for="uid+'-eta'">eta {{ fmt(eta,2) }}<input :id="uid+'-eta'" v-model.number="eta" type="range" min="0" max="1" step="0.05"></label><label :for="uid+'-z'">给定额外噪声 z {{ fmt(z,2) }}<input :id="uid+'-z'" v-model.number="z" type="range" min="-2" max="2" step="0.1" :disabled="eta===0"></label><label :for="uid+'-clip'">干净预测裁剪<select :id="uid+'-clip'" v-model="clip"><option value="none">不裁剪</option><option value="keep">裁剪后保持原噪声</option><option value="recompute">裁剪后重推噪声</option></select></label></div>
      <div class="actions"><button type="button" @click="samplerPreset('base')">原例 · eta0</button><button type="button" @click="samplerPreset('noise')">原例 · eta1</button><button type="button" @click="samplerPreset('clip')">裁剪反例</button></div>
      <div class="sum-row" aria-live="polite"><span>干净项 <b>{{ fmt(sample.parts[0]) }}</b></span><span>＋ 方向项 <b>{{ fmt(sample.parts[1]) }}</b></span><span>＋ 随机项 <b>{{ fmt(sample.parts[2]) }}</b></span><strong>＝ {{ fmt(sample.result) }}</strong></div>
      <p>干净预测 {{ fmt(sample.x0_prediction) }} → 实际使用 {{ fmt(sample.x0_used) }}；使用的噪声估计 {{ fmt(sample.epsilon_used) }}，新噪声方差 {{ fmt(sample.sigma_squared) }}。</p>
      <p class="note">eta同时改变随机项和方向系数；带噪状态可能超过显示范围。eta0也需要固定初始噪声，才可能得到同一条轨迹。</p>
      <details><summary>另看固定库的时间列表观察</summary><label :for="uid+'-schedule'">已保存的Diffusers0.35.2配置<select :id="uid+'-schedule'" v-model="schedule"><option value="ddim50-trailing">50步 trailing</option><option value="ddim50-linspace">50步 linspace</option><option value="ddim333-trailing">333步 trailing</option></select></label><p>网络调用 {{ scheduleObservation.times.length }} 次；列表与实际step目标错位 {{ scheduleObservation.mismatches.length }} 处。</p><p v-if="scheduleObservation.mismatches.length" class="equation">首处：当前 {{ scheduleObservation.mismatches[0].current }}，列表下一项 {{ scheduleObservation.mismatches[0].listed_next }}，step目标 {{ scheduleObservation.mismatches[0].step_target }}。</p><p>这是另一份已保存库检查的观察，没有在浏览器运行调度器，也不是上方标量的真实模型结果。</p></details>
    </template>
    <template v-else-if="mode==='evaluation'">
      <p>固定八个一维参考点：四个−1、四个1。改变另一组八点，比较拟合高斯和经验分布各自看见了什么。</p>
      <div class="controls"><label :for="uid+'-comparison'">生成侧的给定点<select :id="uid+'-comparison'" v-model="comparison"><option value="moments">六个0，加−2和2</option><option value="same">与参考完全相同</option><option value="collapse">全部为−1</option></select></label><label :for="uid+'-shift'">生成侧整体平移 {{ fmt(shift,1) }}<input :id="uid+'-shift'" v-model.number="shift" type="range" min="-2" max="2" step="0.1"></label></div>
      <div class="point-rows"><div v-for="key in ['reference','generated']" :key="key"><b>{{ key==='reference'?'参考':'给定生成' }}</b><span v-for="(value,i) in evaluation[key]" :key="i">{{ fmt(value,1) }}</span></div></div>
      <div class="scroll" tabindex="0" aria-label="两组点的均值与样本方差"><table><thead><tr><th>集合</th><th>均值</th><th>样本方差，分母n−1</th></tr></thead><tbody><tr><th>参考</th><td>{{ fmt(evaluation.reference_stats.mean) }}</td><td>{{ fmt(evaluation.reference_stats.variance) }}</td></tr><tr><th>给定生成</th><td>{{ fmt(evaluation.generated_stats.mean) }}</td><td>{{ fmt(evaluation.generated_stats.variance) }}</td></tr></tbody></table></div>
      <div class="stats" aria-live="polite"><div><small>拟合高斯的距离</small><strong>{{ fmt(evaluation.gaussian_distance) }}</strong></div><div><small>等质量经验点的平方W₂</small><strong>{{ fmt(evaluation.empirical_W2_squared) }}</strong></div></div>
      <p class="note">高斯距离只使用均值与协方差。原例两者相同，仍有经验距离1。这里没有图片或Inception，不能把这些数值当作模型FID。</p>
    </template>
    <template v-else>
      <p>固定任务的全局batch，改变卡数和每卡微批。FP16/BF16只表示前向精度选择；本协议五份主要状态仍是FP32。</p>
      <div class="controls"><label :for="uid+'-model'">任务<select :id="uid+'-model'" v-model="model"><option value="B1">B1 · 八峰点</option><option value="B2">B2 · 原创条纹</option><option value="C">C · 彩色小图</option></select></label><label :for="uid+'-world'">卡数 W<select :id="uid+'-world'" v-model.number="world"><option :value="1">1</option><option :value="2">2</option><option :value="4">4</option></select></label><label :for="uid+'-micro'">每卡微批 m<select :id="uid+'-micro'" v-model.number="micro"><option v-for="m in [1,2,4,8,16,32,64]" :key="m" :value="m">{{ m }}</option></select></label><label :for="uid+'-precision'">前向精度<select :id="uid+'-precision'" v-model="precision"><option value="fp32">FP32</option><option value="bf16">BF16</option><option value="fp16">FP16 + scaler</option></select></label></div>
      <p v-if="resource.valid" class="equation" aria-live="polite">全局 {{ resource.global_batch }} = {{ world }} 卡 × {{ micro }} 样本 × {{ resource.accumulation }} 次累积</p><p v-else class="note warning" role="status">这个微批不能用正整数累积组成固定全局batch {{ resource.global_batch }}。请减小微批，不能向上取整后沿用同一个目标。</p>
      <div v-if="resource.valid" class="rank-grid"><div v-for="(windows,r) in resource.ranks" :key="r"><b>rank {{ r }}</b><span v-for="(w,a) in windows.slice(0,4)" :key="a">轮{{ a }}：槽[{{ w.start }}, {{ w.end }})</span><small>共{{ windows.length }}轮，最多展示前4轮</small></div></div>
      <div class="stats"><div><small>每卡五份状态 · 条件下界</small><strong>{{ fmt(resource.states_per_rank_bytes/1048576,3) }} MiB</strong></div><div><small>理想环发送量 / rank / 更新</small><strong>{{ fmt(resource.ideal_ring_send_bytes/1048576,3) }} MiB</strong></div></div>
      <p class="note">普通DDP复制模型状态，卡多不会把每卡五份状态除以卡数。上表仅算分工与容量；显存峰值、吞吐、硬件支持和恢复验证均没有由此测得。</p>
      <details><summary>看一个不齐分组的梯度反例</summary><p>另一组独立的五个给定梯度：[1,0,5,15,0]。前三项给rank0，后两项给rank1；它不是上面全局batch的训练结果。</p><label class="check"><input v-model="showClip" type="checkbox">把三种结果都裁剪到范数1</label><div class="stats" aria-live="polite"><div><small>正确全局平均</small><strong>{{ fmt(gradients.displayed[0]) }}</strong></div><div><small>错误rank均值平均</small><strong>{{ fmt(gradients.displayed[1]) }}</strong></div><div><small>错误微批均值平均</small><strong>{{ fmt(gradients.displayed[2]) }}</strong></div></div><p>裁剪前分别为4.2、4.75、5.125。裁剪后全变为1，所以应先核裁剪前梯度，再看权重更新。</p></details>
    </template>
    <footer><span>给定条件与结果可一起保存。</span><button type="button" @click="reset">恢复本例</button><button type="button" @click="copy">复制计算记录</button><span role="status">{{ copied }}</span></footer>
    <details class="raw-record"><summary>查看当前条件、结果和来源身份</summary><pre tabindex="0">{{ record }}</pre></details>
  </section>
</template>

<style scoped>
.diffusion-lab{--ink:var(--vp-c-brand-1);--warm:#a36120;--wash:var(--vp-c-brand-soft);margin:32px 0;padding:26px;border:1px solid var(--vp-c-divider);border-top:3px solid var(--ink);border-radius:4px;background:var(--vp-c-bg-soft);color:var(--vp-c-text-1);font-size:14px;line-height:1.8;min-width:0}
header{display:flex;align-items:baseline;justify-content:space-between;gap:14px}.eyebrow{font:600 12px/1.6 var(--vp-font-family-mono);letter-spacing:.08em;color:var(--ink)}.scope{font-size:11px;color:var(--vp-c-text-2)}.diffusion-lab h3{margin:12px 0 18px;font-size:23px;line-height:1.45;letter-spacing:-.03em}.diffusion-lab p{margin:14px 0}.plot{display:block;width:100%;max-height:250px;margin:18px auto;background:var(--vp-c-bg);border:1px solid var(--vp-c-divider);border-radius:4px}.plot text{font:12px var(--vp-font-family-mono);fill:var(--vp-c-text-2)}.ink-line,.warm-line{fill:none;stroke:var(--ink);stroke-width:2.5}.warm-line{stroke:var(--warm)}.dashed{stroke-dasharray:6 5}.ink-fill{fill:var(--ink)}.marker{stroke:var(--vp-c-text-1);stroke-width:1.5;stroke-dasharray:3 3}.axis{stroke:var(--vp-c-divider)}.region{fill:var(--wash);stroke:var(--ink);stroke-width:.5}
.controls{display:flex;flex-wrap:wrap;gap:18px 24px;margin:20px 0}.controls>label{flex:1 1 190px;min-width:0}label{display:block;font-size:13px;font-weight:600}input[type=range]{display:block;width:100%;min-height:32px;accent-color:var(--ink);margin-top:8px}select{display:block;width:100%;min-height:44px;margin-top:7px;padding:8px 28px 8px 10px;border:1px solid var(--vp-c-divider);border-radius:4px;background:var(--vp-c-bg);color:var(--vp-c-text-1);font:inherit}button{min-height:44px;padding:9px 13px;border:1px solid var(--vp-c-divider);border-radius:4px;background:var(--vp-c-bg);color:var(--vp-c-text-1);font-size:13px;cursor:pointer}button:hover{border-color:var(--ink);color:var(--ink)}:is(button,input,select,summary,pre,.scroll):focus-visible{outline:2px solid var(--ink);outline-offset:3px}.actions{display:flex;gap:8px;flex-wrap:wrap;margin:18px 0}.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));border-top:1px solid var(--vp-c-divider);border-bottom:1px solid var(--vp-c-divider);margin:20px 0;gap:20px;padding:18px 0}.stats>div{min-width:0}.stats small{display:block;color:var(--vp-c-text-2);font-size:12px}.stats strong{display:block;color:var(--ink);font:600 24px/1.5 var(--vp-font-family-mono);overflow-wrap:anywhere}
.note{border-left:3px solid var(--ink);padding:8px 12px;background:var(--wash);font-size:13px}.warning{border-color:var(--warm)}.equation{font:500 14px/1.9 var(--vp-font-family-mono);padding:12px 14px;background:var(--vp-c-bg);border:1px solid var(--vp-c-divider);overflow-wrap:anywhere}.scroll{overflow:auto;max-width:100%;margin:16px 0}.scroll table{display:table;width:100%;margin:0;white-space:nowrap;font-size:calc(var(--ev-table-unit) * 12)}.scroll th,.scroll td{padding:10px 12px}.probability{display:flex;height:18px;border:1px solid var(--vp-c-divider);margin:24px 0 8px;background:var(--vp-c-bg)}.probability span:first-child{background:var(--ink)}.probability span:last-child{background:var(--warm)}.legend{font-size:12px;color:var(--vp-c-text-2)}.stages{display:flex;width:max-content;gap:7px;padding:4px}.stages button{width:114px;text-align:left;display:grid;gap:4px}.stages button b{font:600 20px var(--vp-font-family-mono);color:var(--ink)}.stages button span{font-size:11px}.stages button small{font:11px var(--vp-font-family-mono)}.stages button[aria-pressed=true]{border-color:var(--ink);background:var(--wash);box-shadow:inset 0 -3px var(--ink)}.shape-board{display:grid;grid-template-columns:1.2fr 1fr;gap:18px;padding:20px;background:var(--vp-c-bg);border:1px solid var(--vp-c-divider);margin:18px 0}.shape-board strong{display:block;font:600 24px/1.7 var(--vp-font-family-mono);overflow-wrap:anywhere}.shape-board small{color:var(--vp-c-text-2)}.shape-board p{font:12px/1.8 var(--vp-font-family-mono);overflow-wrap:anywhere}.sum-row{display:flex;flex-wrap:wrap;gap:16px;padding:20px 0;border-block:1px solid var(--vp-c-divider);font-size:13px}.sum-row b{display:block;font:500 19px/1.6 var(--vp-font-family-mono)}.sum-row>strong{align-self:center;font:600 26px var(--vp-font-family-mono);color:var(--ink)}.point-rows>div{display:grid;grid-template-columns:70px repeat(8,minmax(0,1fr));gap:4px;align-items:center;margin:10px 0;font:12px/1.6 var(--vp-font-family-mono)}.point-rows span{padding:10px 0;text-align:center;border-bottom:3px solid var(--ink);background:var(--vp-c-bg);font-size:12px}.point-rows>div:last-child span{border-color:var(--warm)}.rank-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:12px}.rank-grid>div{padding:12px;background:var(--vp-c-bg);border-left:2px solid var(--ink)}.rank-grid span,.rank-grid small{display:block;font:12px/1.8 var(--vp-font-family-mono)}.rank-grid small{color:var(--vp-c-text-2)}.check{display:flex;gap:10px;align-items:center;min-height:44px}.check input{accent-color:var(--ink)}
footer{display:flex;gap:10px;align-items:center;flex-wrap:wrap;border-top:1px solid var(--vp-c-divider);margin-top:24px;padding-top:18px;font-size:12px;color:var(--vp-c-text-2)}footer>span:first-child{flex:1 1 180px}details{margin-top:12px;font-size:13px}summary{min-height:44px;padding:10px 0;cursor:pointer}.raw-record pre{white-space:pre;overflow:auto;max-height:300px;padding:14px;border:1px solid var(--vp-c-divider);background:var(--vp-c-bg);font:12px/1.7 var(--vp-font-family-mono)}.dark .diffusion-lab{--warm:#e4b377}
@media(max-width:640px){.diffusion-lab{padding:18px 12px}.diffusion-lab h3{font-size:20px}.controls>label{flex-basis:100%}.stats{grid-template-columns:1fr}.shape-board{grid-template-columns:1fr}.scope{max-width:118px;text-align:right}.point-rows>div{grid-template-columns:repeat(8,minmax(0,1fr))}.point-rows b{grid-column:1/-1}.point-rows span{font-size:11px}.sum-row>strong{flex-basis:100%}}
</style>
