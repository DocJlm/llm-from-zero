<script setup>
import { computed, ref, useId, watch } from 'vue'
import saved from '../data/latent-image-examples.json'
import { representationSize, collision, latentScale, crossAttention, guidanceMix, twoStageCost, teachingRecord } from '../utils/latent-image.mjs'

const props=defineProps({mode:{type:String,default:'size'}}),uid=useId()
const titles={size:['01 / 表示','小了多少，要先说清单位'],collision:['02 / 碰撞','同一个编码，能找回哪幅原件'],scale:['03 / 尺度','潜值放大以后，噪声没有一起放大'],attention:['04 / 条件','两个图像位置，怎样读三个条件'],guidance:['05 / 引导','沿两路预测的差继续走'],cost:['06 / 记账','两阶段的工作量，各算在哪一栏']}
const mode=computed(()=>Object.hasOwn(titles,props.mode)?props.mode:'size'),title=computed(()=>titles[mode.value])
const fmt=(x,d=4)=>x===null?'未定义':(Number(x.toFixed(d))||0).toLocaleString('zh-CN',{maximumFractionDigits:d})
const vec=x=>x?`(${x.map(n=>fmt(n)).join(', ')})`:'未定义'
const percent=x=>fmt(100*x,2)+'%'
const side=ref(512),factor=ref(8),channels=ref(4),pixelBytes=ref(1),latentBytes=ref(4)
const size=computed(()=>representationSize({side:side.value,factor:factor.value,channels:channels.value,pixelBytes:pixelBytes.value,latentBytes:latentBytes.value}))
const probability=ref(.5),prediction=ref(0),collisionResult=computed(()=>collision({probability:probability.value,prediction:prediction.value}))
const tile=v=>({background:`rgb(${150+v*65} ${150+v*65} ${150+v*65})`,color:150+v*65<118?'#fff':'#000'})
const scale=ref(1),alphaBar=ref(.64),scaleResult=computed(()=>latentScale({scale:scale.value,alphaBar:alphaBar.value}))
const signalShare=computed(()=>scaleResult.value.signal_variance/(scaleResult.value.signal_variance+scaleResult.value.noise_variance))
const focus=ref(1),mask=ref('all'),permute=ref(false)
const attention=computed(()=>crossAttention({focus:focus.value,mask:mask.value,permute:permute.value}))
const guidance=ref(4),mixed=computed(()=>guidanceMix(guidance.value))
const sx=x=>30+(x+3)*90,sy=y=>20+(1-y)*76
const route=ref('AE'),steps=ref(20),costGuidance=ref(3),batch=ref(6),world=ref(4),micro=ref(3)
const cost=computed(()=>twoStageCost({route:route.value,steps:steps.value,guidance:costGuidance.value,batch:batch.value,world:world.value,micro:micro.value,parameters:saved.parameters}))
const record=computed(()=>{
  let input,result
  if(mode.value==='size'){input={side:side.value,factor:factor.value,channels:channels.value,pixelBytes:pixelBytes.value,latentBytes:latentBytes.value};result=size.value}
  else if(mode.value==='collision'){input={probability:probability.value,prediction:prediction.value};result=collisionResult.value}
  else if(mode.value==='scale'){input={scale:scale.value,alphaBar:alphaBar.value};result=scaleResult.value}
  else if(mode.value==='attention'){input={focus:focus.value,mask:mask.value,permute:permute.value};result=attention.value}
  else if(mode.value==='guidance'){input={scale_s:guidance.value};result=mixed.value}
  else{input={route:route.value,images:24,steps:steps.value,guidance:costGuidance.value,batch:batch.value,world:world.value,micro:micro.value};result=cost.value}
  return teachingRecord(mode.value,input,result,saved.sources)
})
function reset(){
  if(mode.value==='size'){side.value=512;factor.value=8;channels.value=4;pixelBytes.value=1;latentBytes.value=4}
  else if(mode.value==='collision'){probability.value=.5;prediction.value=0}
  else if(mode.value==='scale'){scale.value=1;alphaBar.value=.64}
  else if(mode.value==='attention'){focus.value=1;mask.value='all';permute.value=false}
  else if(mode.value==='guidance')guidance.value=4
  else{route.value='AE';steps.value=20;costGuidance.value=3;batch.value=6;world.value=4;micro.value=3}
}
function sizePreset(kind){reset();if(kind==='B'){side.value=32;factor.value=4}else if(kind==='expand'){factor.value=2;channels.value=16}}
const copied=ref('')
watch(record,()=>{copied.value=''} )
async function copy(){const snapshot=record.value;try{await navigator.clipboard.writeText(snapshot);copied.value=record.value===snapshot?'已复制当前记录':'已复制点击时的记录，输入已改变'}catch{copied.value='请展开下方记录，手动复制'}}
</script>

<template>
  <section class="latent-lab" :data-latent-mode="mode" :aria-labelledby="uid+'-title'">
    <header><span class="eyebrow">{{ title[0] }}</span><span class="scope">解析算例 · 无模型运行</span></header>
    <h3 :id="uid+'-title'">{{ title[1] }}</h3>
    <template v-if="mode==='size'">
      <p>固定RGB输入，改下采样倍数、潜通道与每个数的字节数。图中方块只比较空间位置，不把通道画成颜色。</p>
      <div class="size-diagram" role="img" :aria-label="'像素形状'+size.pixel_shape.join('乘')+'，潜形状'+size.latent_shape.join('乘')">
        <div><div class="array-frame"><div class="pixel-array"></div></div><b>{{ size.pixel_shape.join(' × ') }}</b><small>像素数组</small></div>
        <span class="arrow" aria-hidden="true">→</span>
        <div><div class="array-frame"><div class="latent-array" :style="{width:128/factor+'px',height:128/factor+'px'}"></div></div><b>{{ size.latent_shape.join(' × ') }}</b><small>潜数组</small></div>
      </div>
      <div class="controls">
        <label :for="uid+'-side'">图像边长<select :id="uid+'-side'" v-model.number="side"><option v-for="n in [32,128,256,512,768]" :key="n" :value="n">{{ n }}</option></select></label>
        <label :for="uid+'-factor'">每边下采样倍数<select :id="uid+'-factor'" v-model.number="factor"><option v-for="n in [2,4,8,16]" :key="n" :value="n">{{ n }}</option></select></label>
        <label :for="uid+'-channels'">潜通道数<select :id="uid+'-channels'" v-model.number="channels"><option v-for="n in [3,4,8,16]" :key="n" :value="n">{{ n }}</option></select></label>
        <label :for="uid+'-pixel-bytes'">像素存储<select :id="uid+'-pixel-bytes'" v-model.number="pixelBytes"><option :value="1">uint8 · 1字节</option><option :value="4">float32 · 4字节</option></select></label>
        <label :for="uid+'-latent-bytes'">潜值存储<select :id="uid+'-latent-bytes'" v-model.number="latentBytes"><option :value="2">float16 · 2字节</option><option :value="4">float32 · 4字节</option></select></label>
      </div>
      <div class="actions"><button type="button" @click="sizePreset('B')">Lab109 B形状</button><button type="button" @click="sizePreset('expand')">空间小，字节反而多</button></div>
      <div class="stats" aria-live="polite"><div><small>空间位置比</small><strong>{{ fmt(size.position_ratio) }}</strong></div><div><small>标量个数比</small><strong>{{ fmt(size.scalar_ratio) }}</strong></div><div><small>数组字节比</small><strong>{{ fmt(size.byte_ratio) }}</strong></div></div>
      <div class="scroll" tabindex="0" aria-label="像素与潜数组的计数"><table><thead><tr><th>对象</th><th>空间位置</th><th>标量个数</th><th>裸数组字节</th></tr></thead><tbody><tr><th>像素</th><td>{{ fmt(size.pixel_positions) }}</td><td>{{ fmt(size.pixel_scalars) }}</td><td>{{ fmt(size.pixel_bytes) }}</td></tr><tr><th>潜表示</th><td>{{ fmt(size.latent_positions) }}</td><td>{{ fmt(size.latent_scalars) }}</td><td>{{ fmt(size.latent_bytes) }}</td></tr></tbody></table></div>
      <p class="note">比值均为“像素 ÷ 潜表示”。字节比小于1表示潜数组更大；文件压缩、网络参数、速度与峰值内存没有包含在这些比值里。</p>
    </template>
    <template v-else-if="mode==='collision'">
      <p>原图只有A=(1,−1)和B=(−1,1)。编码器取两个数的平均，两者都会得到0；灰块只是这些数的示意。</p>
      <div class="collision-board">
        <div><small>A · 概率 {{ percent(probability) }}</small><div class="pixels"><span v-for="(n,i) in [1,-1]" :key="i" :style="tile(n)">{{ n }}</span></div><small>B · 概率 {{ percent(1-probability) }}</small><div class="pixels"><span v-for="(n,i) in [-1,1]" :key="i" :style="tile(n)">{{ n }}</span></div></div>
        <div class="bottleneck"><span aria-hidden="true">→</span><b>0</b><small>两份编码相同</small><span aria-hidden="true">→</span></div>
        <div><small>你的确定性解码</small><div class="pixels"><span v-for="(n,i) in collisionResult.prediction" :key="i" :style="tile(n)">{{ fmt(n,2) }}</span></div><p>{{ collisionResult.legal_prediction?'恰好是一个合法原件':'均值或折中向量，不在两个原件中' }}</p></div>
      </div>
      <div class="controls"><label :for="uid+'-probability'">A出现的概率 {{ percent(probability) }}<input :id="uid+'-probability'" v-model.number="probability" type="range" min="0" max="1" step="0.05"></label><label :for="uid+'-prediction'">解码输出 (y, −y)，y={{ fmt(prediction,2) }}<input :id="uid+'-prediction'" v-model.number="prediction" type="range" min="-1" max="1" step="any"></label></div>
      <div class="actions"><button type="button" @click="prediction=collisionResult.optimal_prediction[0]">用条件均值解码</button><button type="button" @click="prediction=1">总是输出A</button></div>
      <div class="stats" aria-live="polite"><div><small>你的配对MSE期望</small><strong>{{ fmt(collisionResult.deterministic_risk) }}</strong></div><div><small>最优确定性MSE</small><strong>{{ fmt(collisionResult.minimum_risk) }}</strong></div><div><small>正确分布独立抽样的MSE</small><strong>{{ fmt(collisionResult.independent_correct_sampler_risk) }}</strong></div></div>
      <p class="formula">你的风险 = 最小风险 {{ fmt(collisionResult.minimum_risk) }} + 偏离均值的平方 {{ fmt(collisionResult.excess_risk) }}</p>
      <p class="note">第三项解析地枚举独立抽样的配对误差，没有随机生成图片。按A/B概率生成能匹配目标分布，却不保证抽中那份指定原件。概率为0或1时只剩一种可能原件。</p>
    </template>
    <template v-else-if="mode==='scale'">
      <p>设原始潜变量U的均值和方差都为1，先令Z=sU，再加标准高斯噪声。保持噪声方差不变，单独放大s会改变信噪比。</p>
      <div class="controls"><label :for="uid+'-scale'">潜尺度 s={{ fmt(scale,2) }}<input :id="uid+'-scale'" v-model.number="scale" type="range" min="0.25" max="4" step="0.25"></label><label :for="uid+'-alpha'">累积 alpha {{ fmt(alphaBar,2) }}<input :id="uid+'-alpha'" v-model.number="alphaBar" type="range" min="0.01" max="0.99" step="0.01"></label></div>
      <div class="variance-bar" role="img" :aria-label="'信号方差'+fmt(scaleResult.signal_variance)+'，噪声方差'+fmt(scaleResult.noise_variance)"><span :style="{width:signalShare*100+'%'}"></span><span :style="{width:(1-signalShare)*100+'%'}"></span></div>
      <p class="legend">蓝：信号方差 {{ fmt(scaleResult.signal_variance) }} · 橙：噪声方差 {{ fmt(scaleResult.noise_variance) }}。条长仅表示两者在总方差中的比例。</p>
      <div class="stats" aria-live="polite"><div><small>方差SNR</small><strong>{{ fmt(scaleResult.variance_SNR) }}</strong></div><div><small>按信号二阶矩计算的SNR</small><strong>{{ fmt(scaleResult.second_moment_SNR) }}</strong></div><div><small>加噪后的均值</small><strong>{{ fmt(scaleResult.noisy_mean) }}</strong></div></div>
      <p>两种SNR相差一倍，因为这里U有非零均值，E[U²]=2。把方差调成1没有移除均值，更没有证明高斯分布。</p>
      <div class="path"><span>另给一条路径<br><b>u=2，ε=1</b></span><span>加噪后<br><b>{{ fmt(scaleResult.given_noisy_value) }}</b></span><span>给定正确噪声，反推Z<br><b>{{ fmt(scaleResult.recovered_z) }}</b></span><span>除以同一个s<br><b>{{ fmt(scaleResult.recovered_u) }}</b></span></div>
      <p class="note">下方路径使用题目给定的正确噪声，不是训练出的预测。<template v-if="scale===1">当前s=1，除与不除恰好相同；改变s再观察解码入口。</template><template v-else>若忘记除s，会把 {{ fmt(scaleResult.wrong_unscaled_decoder_input) }} 交给原解码器，而它需要的输入是2。</template></p>
    </template>
    <template v-else-if="mode==='attention'">
      <p>Q=k·√2·log(2)·I，K的三行是(1,0)、(0,1)、(0,0)。改k会改变两个query的偏好；每行仍只沿可读条件做softmax。</p>
      <div class="controls"><label :for="uid+'-focus'">查询倍率 k={{ fmt(focus,2) }}<input :id="uid+'-focus'" v-model.number="focus" type="range" min="0.25" max="4" step="0.25"></label><label :for="uid+'-mask'">可读条件<select :id="uid+'-mask'" v-model="mask"><option value="all">三个条件</option><option value="first-two">只读条件1、2</option><option value="first">只读条件1</option><option value="none">全部屏蔽</option></select></label></div>
      <label class="check"><input v-model="permute" type="checkbox">同时把K、V和mask重排为3、1、2</label>
      <div class="scroll" tabindex="0" aria-label="交叉注意力权重与条件向量"><table class="attention-table"><thead><tr><th>读什么</th><th v-for="(id,j) in attention.order" :key="id">条件{{ id+1 }}<small>{{ attention.readable[j]?'可读':'屏蔽' }}</small></th></tr></thead><tbody><tr><th>V向量</th><td v-for="(v,j) in attention.values" :key="j">{{ vec(v) }}</td></tr><tr v-for="row in [0,1]" :key="row"><th>图像位置{{ row+1 }}</th><td v-for="(id,j) in attention.order" :key="id"><div class="weight-cell"><span class="weight-bar" :style="{width:(attention.weights?.[row][j]??0)*100+'%'}"></span><b>{{ attention.valid?fmt(attention.weights[row][j]):'—' }}</b></div></td></tr></tbody></table></div>
      <div v-if="attention.valid" class="stats" aria-live="polite"><div><small>位置1的加权输出</small><strong>{{ vec(attention.output[0]) }}</strong></div><div><small>位置2的加权输出</small><strong>{{ vec(attention.output[1]) }}</strong></div></div>
      <p v-else class="note warning" role="status">没有任何可读条件，这里的注意力未定义。不能把全部屏蔽悄悄处理成三个条件的平均。</p>
      <p class="note">只读一个条件时，改Q不会改变它的权重1。共同重排已算出的K/V不会改变加权输出；重新排列自然语言再编码，通常不是同一个操作。</p>
    </template>
    <template v-else-if="mode==='guidance'">
      <p>固定条件预测εc=(0.2,−0.4)，空条件预测ε∅=(0.8,0.1)。线段表示两份给定向量的差；延长方向不代表图像质量。</p>
      <svg class="vector-plot" viewBox="0 0 430 345" role="img" :aria-label="'CFG混合向量'+vec(mixed.mixed)+'，强度s='+guidance">
        <line x1="30" x2="408" :y1="sy(0)" :y2="sy(0)" class="axis"/><line :x1="sx(0)" :x2="sx(0)" y1="20" y2="324" class="axis"/>
        <text x="32" :y="sy(0)-7">ε₂=0</text><text :x="sx(0)+7" y="31">ε₁=0</text>
        <line :x1="sx(.8)" :y1="sy(.1)" :x2="sx(mixed.mixed[0])" :y2="sy(mixed.mixed[1])" class="warm-line"/>
        <line :x1="sx(.8)" :y1="sy(.1)" :x2="sx(.2)" :y2="sy(-.4)" class="ink-line"/>
        <circle :cx="sx(.8)" :cy="sy(.1)" r="5" class="anchor"/><circle :cx="sx(.2)" :cy="sy(-.4)" r="5" class="anchor"/>
        <text :x="sx(.8)-5" :y="sy(.1)-14" text-anchor="end">空条件</text><text :x="sx(.2)-8" :y="sy(-.4)+23" text-anchor="end">条件</text>
        <circle :cx="sx(mixed.mixed[0])" :cy="sy(mixed.mixed[1])" r="8" class="current-point"/>
      </svg>
      <label :for="uid+'-guidance'">混合强度 s={{ fmt(guidance,2) }}<input :id="uid+'-guidance'" v-model.number="guidance" type="range" min="0" max="5" step="0.25"></label>
      <div class="actions"><button v-for="s in [0,1,4]" :key="s" type="button" @click="guidance=s">s={{ s }}</button></div>
      <div class="stats" aria-live="polite"><div><small>ε∅ + s(εc − ε∅)</small><strong>{{ vec(mixed.mixed) }}</strong></div><div><small>另一记号 w=s−1</small><strong>{{ fmt(mixed.scale_w) }}</strong></div></div>
      <p class="formula">同一向量 = (1+w)εc − wε∅</p><p class="note">s=0回到空条件，s=1回到条件预测；s&gt;1是在向量空间外推。这里没有条件满足率或多样性分数，也没有运行生成模型。</p>
    </template>
    <template v-else>
      <p>从Lab109 B的参数形状与每种子训练预算开始。采样另设24张图；可以改变批量观察尾批，改变卡数观察训练累积。</p>
      <div class="controls">
        <label :for="uid+'-route'">路线<select :id="uid+'-route'" v-model="route"><option v-for="r in ['PIX','AE','KL','VQ']" :key="r" :value="r">{{ r }}</option></select></label>
        <label :for="uid+'-steps'">采样步数<select :id="uid+'-steps'" v-model.number="steps"><option v-for="n in [16,20,64]" :key="n" :value="n">{{ n }}</option></select></label>
        <label :for="uid+'-cost-guidance'">采样引导s<select :id="uid+'-cost-guidance'" v-model.number="costGuidance"><option :value="1">1 · 单条件分支</option><option :value="3">3 · 两分支拼批</option></select></label>
        <label :for="uid+'-batch'">推理每批图片数<select :id="uid+'-batch'" v-model.number="batch"><option v-for="n in [4,6,8,10]" :key="n" :value="n">{{ n }}</option></select></label>
        <label :for="uid+'-world'">训练进程数W<select :id="uid+'-world'" v-model.number="world"><option v-for="n in [1,2,4]" :key="n" :value="n">{{ n }}</option></select></label>
        <label :for="uid+'-micro'">每进程微批m<select :id="uid+'-micro'" v-model.number="micro"><option v-for="n in [1,2,3,4,8]" :key="n" :value="n">{{ n }}</option></select></label>
      </div>
      <div class="budget-grid"><div><small>第一阶段计划更新</small><b>{{ fmt(cost.first_stage_planned_updates) }}</b><span>每个训练种子</span></div><div><small>去噪器计划更新</small><b>{{ fmt(cost.denoiser_planned_updates) }}</b><span>每个训练种子</span></div><div><small>逐图末端解码</small><b>{{ cost.per_image_decodes }}</b><span>本次24张采样</span></div></div>
      <p v-if="cost.valid_accumulation" class="formula" aria-live="polite">训练全局24 = {{ world }} × {{ micro }} × {{ cost.accumulation }}次累积；每进程损失和乘 {{ fmt(cost.rank_sum_coefficient,6) }}，再由DDP平均。</p>
      <p v-else class="note warning" role="status">这个微批不能用正整数累积组成全局24。不能向上取整后继续宣称同一个全局目标；下方推理计数仍是独立有效的算术。</p>
      <div class="stats" aria-live="polite"><div><small>单样本分支计算次数</small><strong>{{ fmt(cost.branch_sample_evaluations) }}</strong></div><div><small>批处理网络API调用</small><strong>{{ fmt(cost.batch_network_calls) }}</strong></div></div>
      <p>24张分为{{ cost.batches }}批，末批{{ cost.last_batch_images }}张。当前每张图每步{{ cost.branches_per_step }}路分支，每批每步调用一次API；分支数改变计算量，这些计数不是耗时。</p>
      <div class="scroll" tabindex="0" aria-label="每进程指定FP32状态数组"><table><thead><tr><th>每进程指定状态</th><th>字节数</th></tr></thead><tbody><tr><th>去噪器参数/梯度/Adam双矩/EMA</th><td>{{ fmt(cost.per_rank_denoiser_state_bytes) }}</td></tr><tr><th>冻结第一阶段参数</th><td>{{ fmt(cost.per_rank_frozen_first_bytes) }}</td></tr><tr><th>指定状态合计</th><td>{{ fmt(cost.per_rank_specified_state_bytes) }}</td></tr></tbody></table></div>
      <p class="note">数组按FP32推算。激活、缓存、通信桶和临时副本未计入，不能当峰值内存。训练步数也不能直接相加当同等计算成本。耗时、峰值内存、生成质量：均未实测，导出值保持null。</p>
    </template>
    <footer><span>输入可改，范围随记录保留。</span><button type="button" @click="reset">恢复本例</button><button type="button" @click="copy">复制计算记录</button></footer>
    <p v-if="copied" role="status" class="copy-status">{{ copied }}</p>
    <details class="raw-record"><summary>查看输入、输出与依据</summary><pre tabindex="0" :aria-label="title[1]+'的完整计算记录'">{{ record }}</pre></details>
  </section>
</template>

<style scoped>
.latent-lab{--ink:#0863c7;--warm:#965b20;--wash:var(--vp-c-brand-soft);margin:32px 0;padding:26px;border:1px solid var(--vp-c-divider);border-top:3px solid var(--ink);border-radius:6px;background:var(--vp-c-bg-soft);color:var(--vp-c-text-1);font-family:var(--vp-font-family-base);min-width:0}
header{display:flex;justify-content:space-between;gap:16px;align-items:baseline}.eyebrow{font:600 12px/1.6 var(--vp-font-family-mono);letter-spacing:.08em;color:var(--ink)}.scope{font-size:11px;color:var(--vp-c-text-2)}.latent-lab h3{font-size:23px;line-height:1.45;margin:12px 0 18px}.latent-lab p{margin:14px 0;font-size:14px;line-height:1.9}.controls{display:flex;flex-wrap:wrap;gap:18px 22px;margin:20px 0}.controls>label{flex:1 1 175px;min-width:0}label{display:block;font-size:13px;font-weight:600}input[type=range]{display:block;width:100%;min-height:36px;margin-top:8px;accent-color:var(--ink)}select{display:block;width:100%;min-height:44px;margin-top:7px;padding:8px 24px 8px 10px;border:1px solid var(--vp-c-divider);border-radius:4px;background:var(--vp-c-bg);color:var(--vp-c-text-1);font:inherit}button{min-height:44px;padding:9px 12px;border:1px solid var(--vp-c-divider);border-radius:4px;background:var(--vp-c-bg);color:var(--vp-c-text-1);font-size:13px;cursor:pointer}button:hover{border-color:var(--ink);color:var(--ink)}.actions{display:flex;flex-wrap:wrap;gap:8px;margin:18px 0}:is(button,input,select,summary,pre,.scroll):focus-visible{outline:2px solid var(--ink);outline-offset:3px}.check{display:flex;align-items:center;gap:10px;min-height:44px}.check input{accent-color:var(--ink);width:18px;height:18px}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:20px;margin:20px 0;padding:18px 0;border-block:1px solid var(--vp-c-divider)}.stats>div{min-width:0}.stats small,.budget-grid small{display:block;color:var(--vp-c-text-2);font-size:calc(var(--ev-table-unit) * 12)}.stats strong{display:block;font:600 25px/1.6 var(--vp-font-family-mono);color:var(--ink);overflow-wrap:anywhere}.latent-lab .note{border-left:3px solid var(--ink);padding:8px 12px;background:var(--wash);font-size:13px}.note.warning{border-color:var(--warm)}.formula{font:500 14px/1.9 var(--vp-font-family-mono);padding:12px;background:var(--vp-c-bg);border:1px solid var(--vp-c-divider);overflow-wrap:anywhere}.scroll{max-width:100%;overflow:auto;margin:18px 0}.scroll table{display:table;width:100%;margin:0;white-space:nowrap;font-size:calc(var(--ev-table-unit) * 12)}.scroll th,.scroll td{padding:10px 12px}.scroll small{display:block;font-weight:400;color:var(--vp-c-text-2)}
.size-diagram{display:grid;grid-template-columns:1fr 24px 1fr;gap:10px;align-items:center;text-align:center;margin:24px 0}.array-frame{height:144px;display:grid;place-items:center}.pixel-array{width:128px;height:128px;background-color:var(--wash);background-image:linear-gradient(var(--vp-c-divider) 1px,transparent 1px),linear-gradient(90deg,var(--vp-c-divider) 1px,transparent 1px);background-size:8px 8px;border:1px solid var(--ink)}.latent-array{background:var(--ink);min-width:1px;min-height:1px}.size-diagram b{display:block;font:600 calc(var(--ev-table-unit) * 15)/1.7 var(--vp-font-family-mono)}.size-diagram small{font-size:calc(var(--ev-table-unit) * 12);color:var(--vp-c-text-2)}.arrow{color:var(--ink);font-size:24px}.collision-board{display:grid;grid-template-columns:1fr 90px 1fr;align-items:center;gap:14px;margin:24px 0;padding:18px 12px;border:1px solid var(--vp-c-divider);background:var(--vp-c-bg)}.collision-board small{font-size:calc(var(--ev-table-unit) * 12);color:var(--vp-c-text-2)}.pixels{display:flex;gap:4px;margin:8px 0}.pixels span{flex:1;min-width:0;text-align:center;padding:12px 2px;font:600 calc(var(--ev-table-unit) * 14) var(--vp-font-family-mono);border:1px solid var(--vp-c-divider)}.bottleneck{text-align:center}.bottleneck b{display:block;font:600 calc(var(--ev-table-unit) * 32) var(--vp-font-family-mono);color:var(--ink)}.bottleneck span{display:block;color:var(--ink)}.collision-board p{font-size:12px}.variance-bar{display:flex;height:22px;background:var(--vp-c-bg);margin:24px 0 8px}.variance-bar span:first-child{background:var(--ink)}.variance-bar span:last-child{background:var(--warm)}.latent-lab .legend{font-size:12px;color:var(--vp-c-text-2)}.path{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin:24px 0}.path>span{padding:12px;border-left:2px solid var(--ink);background:var(--vp-c-bg);font-size:calc(var(--ev-table-unit) * 12)}.path b{display:block;font:600 calc(var(--ev-table-unit) * 16)/1.8 var(--vp-font-family-mono);overflow-wrap:anywhere}.attention-table td{text-align:center;min-width:92px}.weight-cell{position:relative;min-height:36px;display:grid;place-items:center}.weight-cell b{position:relative;z-index:1;font:600 calc(var(--ev-table-unit) * 15) var(--vp-font-family-mono)}.weight-bar{position:absolute;left:0;top:0;bottom:0;background:var(--wash);border-bottom:3px solid var(--ink)}.vector-plot{display:block;width:100%;max-height:320px;background:var(--vp-c-bg);border:1px solid var(--vp-c-divider);margin:20px 0}.vector-plot text{font:12px var(--vp-font-family-mono);fill:var(--vp-c-text-2)}.axis{stroke:var(--vp-c-divider);stroke-width:1}.ink-line{stroke:var(--ink);stroke-width:3}.warm-line{stroke:var(--warm);stroke-width:2;stroke-dasharray:5 4}.anchor{fill:var(--ink)}.current-point{fill:var(--vp-c-bg);stroke:var(--warm);stroke-width:3}.budget-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;margin:22px 0}.budget-grid>div{padding:14px 8px;border-top:2px solid var(--ink);background:var(--vp-c-bg)}.budget-grid b{display:block;font:600 calc(var(--ev-table-unit) * 23)/1.8 var(--vp-font-family-mono);color:var(--ink)}.budget-grid span{font-size:calc(var(--ev-table-unit) * 12);color:var(--vp-c-text-2)}
footer{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-top:24px;padding-top:18px;border-top:1px solid var(--vp-c-divider);font-size:12px;color:var(--vp-c-text-2)}footer>span{flex:1 1 180px}.copy-status{font-size:12px}details{margin-top:12px;font-size:13px}summary{padding:10px 0;min-height:44px;cursor:pointer}.raw-record pre{max-height:280px;overflow:auto;white-space:pre;padding:14px;border:1px solid var(--vp-c-divider);background:var(--vp-c-bg);font:12px/1.7 var(--vp-font-family-mono)}.dark .latent-lab{--ink:#70b7ff;--warm:#e4b377}
@media(max-width:640px){.latent-lab{padding:18px 12px}.latent-lab h3{font-size:20px}.controls>label{flex-basis:100%}.scope{max-width:120px;text-align:right}.stats{grid-template-columns:1fr}.size-diagram{grid-template-columns:1fr 16px 1fr;gap:5px}.array-frame{height:116px}.pixel-array{width:96px;height:96px}.latent-array{transform:scale(.75)}.size-diagram b{font-size:calc(var(--ev-table-unit) * 12)}.collision-board{grid-template-columns:1fr;padding:14px;gap:5px}.bottleneck{display:flex;align-items:center;justify-content:center;gap:16px}.path{grid-template-columns:1fr 1fr}.budget-grid{grid-template-columns:1fr}.vector-plot{max-height:280px}}
</style>
