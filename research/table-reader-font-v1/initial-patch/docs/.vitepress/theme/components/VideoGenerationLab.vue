<script setup>
import { computed, ref, useId, watch } from 'vue'
import saved from '../data/video-generation-examples.json'
import { jointExample, clocksExample, attentionExample, latentExample, conditionalExample, denominatorExample, teachingRecord } from '../utils/video-generation.mjs'

const props = defineProps({ mode: { type:String, default:'joint' } }), uid = useId()
const titles = {
  joint:['01 / 轨迹','每帧都对，整段为什么仍会跳动'],
  clocks:['02 / 时钟','换噪声水平，与播放下一帧有什么不同'],
  cost:['03 / 联系','谁可以看谁，需要多少得分槽'],
  latent:['04 / 形状','首块与后续块，怎样合成49帧'],
  condition:['05 / 已知信息','准确条件均值与重建引导差在哪里'],
  denominator:['06 / 分母','同一份结果，换个汇总单位会怎样']
}
const mode = computed(() => Object.hasOwn(titles, props.mode) ? props.mode : 'joint')
const title = computed(() => titles[mode.value])
const fmt = (x, digits=5) => x === null ? '未定义' : (Number(x.toFixed(digits)) || 0).toLocaleString('zh-CN',{maximumFractionDigits:digits})
const percent = x => x === null ? '未定义' : fmt(x*100,2)+'%'
const dims = x => x.join(' × ')
const p=ref(.5), policy=ref('independent'), selected=ref(0)
const level=ref(0), fps=ref(4), correlation=ref(0)
const frames=ref(4), spatial=ref(6), videoSlots=ref(3), images=ref(2)
const latentFrames=ref(13), imageCondition=ref(false), cfg=ref(true), resetEachChunk=ref(false)
const rho=ref(.6), alpha=ref(.8), known=ref(1), weight=ref(1), detach=ref(false)
const aggregation=ref('pairs'), eligible=ref(2), red=ref(1), returned=ref(80), success=ref(60)
watch(eligible,v => { red.value=Math.min(red.value,v) },{flush:'sync'})
watch(returned,v => { success.value=Math.min(success.value,v) },{flush:'sync'})
const inputs = computed(() => ({
  joint:{p:p.value,policy:policy.value,selected:selected.value},
  clocks:{level:level.value,fps:fps.value,correlation:correlation.value},
  cost:{frames:frames.value,spatial:spatial.value,videoSlots:videoSlots.value,images:images.value},
  latent:{latentFrames:latentFrames.value,imageCondition:imageCondition.value,cfg:cfg.value,resetEachChunk:resetEachChunk.value},
  condition:{rho:rho.value,alpha:alpha.value,known:known.value,weight:weight.value,detach:detach.value},
  denominator:{aggregation:aggregation.value,eligible:eligible.value,red:red.value,returned:returned.value,success:success.value}
}))
const functions = {joint:jointExample,clocks:clocksExample,cost:attentionExample,latent:latentExample,condition:conditionalExample,denominator:denominatorExample}
const result = computed(() => functions[mode.value](inputs.value[mode.value]))
const record = computed(() => teachingRecord(mode.value,inputs.value[mode.value],result.value,saved.sources))
const trajectory = points => points.map((v,j) => `${55+120*j},${200-35*(v+1)}`).join(' ')
const maskLabel = i => i<videoSlots.value ? 'V'+i : 'I'+(i-videoSlots.value)
const copied=ref('')
watch(record,() => {copied.value=''})
async function copyRecord() {
  const snapshot=record.value
  try {await navigator.clipboard.writeText(snapshot);copied.value=snapshot===record.value?'已复制当前记录':'已复制点击时的记录，输入已改变'}
  catch {copied.value='请展开下方完整记录，手动复制'}
}
function reset() {
  copied.value=''
  if(mode.value==='joint'){p.value=.5;policy.value='independent';selected.value=0}
  else if(mode.value==='clocks'){level.value=0;fps.value=4;correlation.value=0}
  else if(mode.value==='cost'){frames.value=4;spatial.value=6;videoSlots.value=3;images.value=2}
  else if(mode.value==='latent'){latentFrames.value=13;imageCondition.value=false;cfg.value=true;resetEachChunk.value=false}
  else if(mode.value==='condition'){rho.value=.6;alpha.value=.8;known.value=1;weight.value=1;detach.value=false}
  else {aggregation.value='pairs';eligible.value=2;red.value=1;returned.value=80;success.value=60}
}
</script>

<template>
  <section class="vg-lab" :data-video-generation-mode="mode" :aria-labelledby="uid+'-title'">
    <header><span class="eyebrow">{{ title[0] }}</span><span class="scope">解析算例 · 无模型运行</span></header>
    <h3 :id="uid+'-title'">{{ title[1] }}</h3>

    <template v-if="mode==='joint'">
      <p>四帧位置是 j 加上−1或+1偏移。合格要求每一步都恰好向右移动1；两个方案在每帧使用同样的偏移概率。</p>
      <div class="controls">
        <label :for="uid+'-policy'">偏移怎样抽取<select :id="uid+'-policy'" v-model="policy"><option value="independent">每帧独立抽</option><option value="shared">整段只抽一次</option></select></label>
        <label :for="uid+'-p'">偏移+1的概率 p = {{ fmt(p,2) }}<input :id="uid+'-p'" v-model.number="p" type="range" min="0" max="1" step="0.05"></label>
        <label :for="uid+'-selected'">观察一条轨迹<select :id="uid+'-selected'" v-model.number="selected"><option v-for="r in result.rows" :key="r.mask" :value="r.mask">{{ r.mask }} · {{ r.positions.join(', ') }}</option></select></label>
      </div>
      <svg class="diagram" viewBox="0 0 470 250" role="img" :aria-label="'选中轨迹位置'+result.displayed.positions.join(', ')+'，概率'+percent(result.displayed.weight)">
        <path class="axes" d="M45 15 V215 H445" />
        <polyline class="reference" :points="trajectory([-1,0,1,2])" />
        <polyline class="reference" :points="trajectory([1,2,3,4])" />
        <polyline class="selected-line" :points="trajectory(result.displayed.positions)" />
        <g v-for="(value,j) in result.displayed.positions" :key="j"><circle class="point" :cx="55+120*j" :cy="200-35*(value+1)" r="5"/><text :x="55+120*j" y="237" text-anchor="middle">帧{{ j }}</text></g>
        <text x="7" y="25">位置</text>
      </svg>
      <p class="legend">灰虚线是两条合格轨迹；橙线是当前观察对象。可以选中概率为0的组合，此时它并不会被当前分布产生。</p>
      <div class="stats" aria-live="polite"><div><small>整段合格概率</small><strong>{{ percent(result.valid_probability) }}</strong></div><div><small>非零概率轨迹数</small><strong>{{ result.positive_weight_trajectories }}</strong></div><div><small>当前轨迹概率 / 合格</small><strong>{{ percent(result.displayed.weight) }} / {{ result.displayed.valid?'是':'否' }}</strong></div></div>
      <div class="scroll" tabindex="0" role="region" aria-label="每帧边缘概率"><table><thead><tr><th>帧</th><th>位置 j−1 概率</th><th>位置 j+1 概率</th></tr></thead><tbody><tr v-for="r in result.marginals" :key="r.frame"><th>{{ r.frame }}</th><td>{{ percent(r.low_probability) }}</td><td>{{ percent(r.high_probability) }}</td></tr></tbody></table></div>
      <p class="note">p=1/2时，独立方案只有2/16合格，共享方案全部合格；边缘表仍相同。p=0或1时，所有选择退化为同一偏移，不能再用这个退化例子证明学到了时间关系。</p>
    </template>

    <template v-else-if="mode==='clocks'">
      <p>固定干净值[1,2,3,4]与噪声[1,−1,1,−1]。每个噪声水平都包含四个媒体位置；改变播放fps只改变这些位置的时间戳。</p>
      <div class="controls">
        <label :for="uid+'-level'">整段噪声状态<select :id="uid+'-level'" v-model.number="level"><option :value="0">α=4/5，σ=3/5</option><option :value="1">α=3/5，σ=4/5</option></select></label>
        <label :for="uid+'-fps'">播放帧率<select :id="uid+'-fps'" v-model.number="fps"><option :value="4">4 fps</option><option :value="8">8 fps</option></select></label>
      </div>
      <div class="strip"><div v-for="(v,j) in result.state" :key="j"><small>帧{{ j }} · {{ fmt(result.media_seconds[j],3) }}秒</small><b>{{ fmt(v,3) }}</b><span>αx + σε</span></div></div>
      <div class="stats" aria-live="polite"><div><small>首末观测跨度</small><strong>{{ fmt(result.observation_span_seconds,3) }} 秒</strong></div><div><small>恒定fps播放覆盖</small><strong>{{ fmt(result.constant_fps_duration_seconds,3) }} 秒</strong></div></div>
      <h4>另外比较噪声分布的协方差</h4>
      <p>让每坐标方差保持1，坐标间协方差为λ。下面计算分布的矩，不是用上方一个固定噪声向量估计协方差。</p>
      <label :for="uid+'-correlation'">相关程度 λ = {{ fmt(correlation,2) }}<input :id="uid+'-correlation'" v-model.number="correlation" type="range" min="0" max="1" step="0.1"></label>
      <div class="scroll" tabindex="0" role="region" aria-label="四坐标噪声协方差矩阵"><table><tbody><tr v-for="(row,i) in result.covariance" :key="i"><th>坐标{{ i }}</th><td v-for="(v,j) in row" :key="j">{{ fmt(v,2) }}</td></tr></tbody></table></div>
      <div class="stats" aria-live="polite"><div><small>期望平方范数</small><strong>{{ result.expected_squared_norm }}</strong></div><div><small>相邻噪声差的方差</small><strong>{{ fmt(result.adjacent_difference_variance) }}</strong></div></div>
      <p class="note">λ=0是独立坐标的矩，λ=1是完全共享的矩。每帧方差与总平方范数不变，整段分布仍改变；不能直接把训练噪声换成共享噪声并假定模型仍匹配。</p>
    </template>

    <template v-else-if="mode==='cost'">
      <p>固定batch2、3头、每得分4字节。先算得分槽，再看视频与独立图片在时间块里允许哪些联系。</p>
      <div class="controls">
        <label :for="uid+'-frames'">帧数 F = {{ frames }}<input :id="uid+'-frames'" v-model.number="frames" type="range" min="2" max="16" step="1"></label>
        <label :for="uid+'-spatial'">每帧空间位置 S = {{ spatial }}<input :id="uid+'-spatial'" v-model.number="spatial" type="range" min="2" max="64" step="1"></label>
      </div>
      <div class="scroll" tabindex="0" role="region" aria-label="注意力得分槽与载荷"><table><thead><tr><th>结构</th><th>当前槽数</th><th>帧数翻倍后的倍率</th><th>声明的得分字节载荷</th></tr></thead><tbody><tr><th>全时空 (FS)²</th><td>{{ fmt(result.full_slots,0) }}</td><td>4</td><td>{{ fmt(result.full_score_bytes,0) }}</td></tr><tr><th>空间＋时间 FS²+SF²</th><td>{{ fmt(result.factorized_slots_sum,0) }}</td><td>{{ fmt(result.factorized_growth) }}</td><td>{{ fmt(result.factorized_score_bytes_sum,0) }}</td></tr></tbody></table></div>
      <p class="note">这是得分数组元素数的算术。分解的两项未必同时存活；没有测量峰值显存、总FLOPs或速度。</p>
      <div class="controls"><label :for="uid+'-video-slots'">同一视频的时间槽 = {{ videoSlots }}<input :id="uid+'-video-slots'" v-model.number="videoSlots" type="range" min="1" max="6" step="1"></label><label :for="uid+'-images'">独立图片数 = {{ images }}<input :id="uid+'-images'" v-model.number="images" type="range" min="0" max="3" step="1"></label></div>
      <div class="scroll" tabindex="0" role="region" aria-label="时间块允许矩阵"><table class="mask"><thead><tr><th>查询 / 键</th><th v-for="(_,j) in result.values" :key="j">{{ maskLabel(j) }}</th></tr></thead><tbody><tr v-for="(row,i) in result.mask" :key="i"><th>{{ maskLabel(i) }}</th><td v-for="(v,j) in row" :key="j" :class="{allowed:v===1}">{{ v?'1':'·' }}</td></tr></tbody></table></div>
      <p class="formula">允许位置 {{ result.allowed }} 个；零logit输出 [{{ result.mixed.map(v=>fmt(v,3)).join(', ') }}]；错误全连接会全部变成 {{ fmt(result.unmasked_mean) }}。</p>
      <p class="legend">V属于同一视频，I各是一张独立图片；1表示允许，点表示禁止。此处视频共同去噪，视频块不是因果下三角。</p>
    </template>

    <template v-else-if="mode==='latent'">
      <p>固定原Cog SAT v1.0的16通道latent、60×90空间和2×2空间patch。这里按已采用的形状规则计算，不构造模型。</p>
      <div class="controls"><label :for="uid+'-latent-frames'">潜时间位置<select :id="uid+'-latent-frames'" v-model.number="latentFrames"><option :value="9">9 → 33像素帧</option><option :value="11">11 → 41像素帧</option><option :value="13">13 → 49像素帧</option></select></label><label class="check"><input v-model="imageCondition" type="checkbox">加入I2V图像条件通道</label><label class="check"><input v-model="cfg" type="checkbox">合并CFG两分支batch</label></div>
      <div class="formula">采样 BTCHW：{{ dims(result.sample_btchw) }}<br>VAE BCTHW：{{ dims(result.vae_bcthw) }}<br>patch权重：{{ dims(result.patch_weight) }}</div>
      <div class="stats" aria-live="polite"><div><small>视觉＋文本 = 联合token</small><strong>{{ fmt(result.visual_tokens,0) }} + 226 = {{ fmt(result.joint_tokens,0) }}</strong></div><div><small>网络分支batch</small><strong>{{ result.network_batch }}</strong></div><div><small>单份bf16 latent载荷</small><strong>{{ fmt(result.single_latent_bf16_bytes,0) }} B</strong></div></div>
      <label class="check"><input v-model="resetEachChunk" type="checkbox">故意错误：每一块都按首块规则处理</label>
      <div class="chunks"><div v-for="(chunk,i) in result.chunks" :key="chunk.start" :class="{wrong:resetEachChunk&&i>0}"><small>[{{ chunk.start }}, {{ chunk.end }})</small><b>{{ chunk.count }} → {{ chunk.output }}帧</b><span>{{ i===0?'首块':resetEachChunk?'误用首块规则':'后续块' }}</span></div></div>
      <p class="formula" aria-live="polite">解码合计 {{ result.output_frames }} 帧；正确合同要求 {{ result.expected_frames }} 帧。</p>
      <p class="note">CFG改变batch，不把单分支序列翻倍。I2V增加patch输入通道，不把生成latent的16通道改成32。长度正确也不证明缓存、缩放和像素解码都正确。</p>
    </template>

    <template v-else-if="mode==='condition'">
      <p>二维零均值单位方差Gaussian数据，相关系数ρ；观察带噪z=(0,0)，再给定干净xₐ。比较准确均值和近似重建引导，σ²=1−α²。</p>
      <div class="controls">
        <label :for="uid+'-rho'">数据相关 ρ = {{ fmt(rho,2) }}<input :id="uid+'-rho'" v-model.number="rho" type="range" min="-0.9" max="0.9" step="0.1"></label>
        <label :for="uid+'-alpha'">信号系数 α = {{ fmt(alpha,2) }}<input :id="uid+'-alpha'" v-model.number="alpha" type="range" min="0.1" max="0.95" step="0.05"></label>
        <label :for="uid+'-known'">已知干净 xₐ = {{ fmt(known,2) }}<input :id="uid+'-known'" v-model.number="known" type="range" min="-2" max="2" step="0.1"></label>
        <label :for="uid+'-weight'">近似引导权重 = {{ fmt(weight,2) }}<input :id="uid+'-weight'" v-model.number="weight" type="range" min="0" max="3" step="0.1"></label>
      </div>
      <label class="check"><input v-model="detach" type="checkbox">故意切断重建对输入的梯度（校正变0）</label>
      <div class="stats" aria-live="polite"><div><small>准确条件均值</small><strong>{{ fmt(result.exact_conditional_mean) }}</strong></div><div><small>准确score恒等式</small><strong>{{ fmt(result.score_identity_mean) }}</strong></div><div><small>近似重建引导后的均值</small><strong>{{ fmt(result.reconstruction_mean) }}</strong></div></div>
      <div class="formula">未附加干净条件的均值：0<br>Kₐᵦ = {{ fmt(result.kab,7) }}；Pₐₐ = {{ fmt(result.posterior_variance_a,7) }}<br>近似与准确均值的绝对差：{{ fmt(result.absolute_error,7) }}</div>
      <p class="note">默认准确值135/481，近似值2160/13321。某一点调权重碰巧相等不证明完整条件采样正确；冻结网络参数也不等于切断输入梯度。α限制在小于1的范围，避免把零噪声下不一致的观测硬算成有效条件。</p>
    </template>

    <template v-else>
      <p>给定A两帧得1、B四帧得1/6。分数固定，只改变汇总的观察单位，不在此重新运行特征网络。</p>
      <label :for="uid+'-aggregation'">主体一致性汇总<select :id="uid+'-aggregation'" v-model="aggregation"><option value="pairs">按有效比较项加权</option><option value="videos">每段视频等权</option></select></label>
      <div class="strip two"><div v-for="(clip,i) in result.clips" :key="clip.name"><small>{{ clip.name }} · {{ clip.frames }}帧</small><b>权重 {{ result.weights[i] }}</b><span>分数 {{ fmt(clip.score) }}</span></div></div>
      <p class="formula" aria-live="polite">汇总分数 {{ fmt(result.subject_score,7) }}；比较项口径为3/8，视频口径为7/12。</p>
      <h4>颜色：八帧里有多少真正进入分母</h4>
      <div class="controls"><label :for="uid+'-eligible'">可用目标描述帧 = {{ eligible }}<input :id="uid+'-eligible'" v-model.number="eligible" type="range" min="0" max="8" step="1"></label><label :for="uid+'-red'">其中有红球证据 = {{ red }}<input :id="uid+'-red'" v-model.number="red" type="range" min="0" :max="eligible" step="1" :disabled="eligible===0"></label></div>
      <div class="stats" aria-live="polite"><div><small>条件颜色分数</small><strong>{{ percent(result.color_conditional) }}</strong></div><div><small>可用帧覆盖率</small><strong>{{ percent(result.color_coverage) }}</strong></div><div><small>全部帧中的红球证据</small><strong>{{ percent(result.color_all_frame_success) }}</strong></div></div>
      <h4>请求：96条计划的失败是否保留</h4>
      <div class="controls"><label :for="uid+'-returned'">有效返回 = {{ returned }}<input :id="uid+'-returned'" v-model.number="returned" type="range" min="0" max="96" step="1"></label><label :for="uid+'-success'">其中满足任务 = {{ success }}<input :id="uid+'-success'" v-model.number="success" type="range" min="0" :max="returned" step="1" :disabled="returned===0"></label></div>
      <div class="stats" aria-live="polite"><div><small>按96条计划计算</small><strong>{{ percent(result.planned_success) }}</strong></div><div><small>仅有效返回中计算</small><strong>{{ percent(result.returned_success) }}</strong></div><div><small>失败或缺失请求</small><strong>{{ result.failed_or_missing }}</strong></div></div>
      <p class="note">降低有效数时，成功数也限制在有效数以内；空有效集合的比例未定义。这里是题目给定的计数，不是C的运行结果，不能写回未执行的96条请求。</p>
    </template>

    <footer><span>显示值经过舍入；宽表可横向滚动，完整精度和来源见记录</span><button type="button" @click="reset">复位本例</button><button type="button" @click="copyRecord">复制当前记录</button></footer>
    <p class="copy-status" role="status">{{ copied }}</p>
    <details class="raw"><summary>查看完整输入、结果与来源</summary><pre tabindex="0">{{ record }}</pre></details>
  </section>
</template>

<style scoped>
.vg-lab{--ink:#06736a;--warm:#9b521c;margin:32px 0;padding:26px;border:1px solid var(--vp-c-divider);border-top:3px solid var(--ink);border-radius:6px;background:var(--vp-c-bg-soft);color:var(--vp-c-text-1);min-width:0;font-family:var(--vp-font-family-base)}
header{display:flex;justify-content:space-between;align-items:baseline;gap:16px}.eyebrow{font:600 12px/1.6 var(--vp-font-family-mono);letter-spacing:.08em;color:var(--ink)}.scope{font-size:11px;color:var(--vp-c-text-2)}.vg-lab h3{margin:12px 0 18px;font-size:23px;line-height:1.45}.vg-lab h4{margin:25px 0 12px;font-size:17px}.vg-lab p{margin:14px 0;font-size:14px;line-height:1.9}
.controls{display:flex;flex-wrap:wrap;gap:18px 22px;margin:20px 0}.controls>label{flex:1 1 175px;min-width:0}label{display:block;font-size:13px;font-weight:600}input[type=range]{display:block;width:100%;min-height:42px;margin-top:8px;accent-color:var(--ink)}select{display:block;width:100%;min-height:44px;margin-top:7px;padding:8px 24px 8px 10px;border:1px solid var(--vp-c-divider);border-radius:4px;background:var(--vp-c-bg);color:var(--vp-c-text-1);font:inherit}.check{display:flex;align-items:center;gap:10px;min-height:44px;margin:12px 0}.check input{width:19px;height:19px;accent-color:var(--ink);flex-shrink:0}input:disabled{opacity:.5}button{min-height:44px;padding:9px 12px;border:1px solid var(--vp-c-divider);border-radius:4px;background:var(--vp-c-bg);color:var(--vp-c-text-1);font-size:13px;cursor:pointer}button:hover{border-color:var(--ink);color:var(--ink)}:is(button,input,select,summary,pre,.scroll):focus-visible{outline:2px solid var(--ink);outline-offset:3px}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:18px;margin:20px 0;padding:18px 0;border-block:1px solid var(--vp-c-divider)}.stats>div{min-width:0}.stats small{display:block;font-size:12px;color:var(--vp-c-text-2)}.stats strong{display:block;font:600 22px/1.6 var(--vp-font-family-mono);color:var(--ink);overflow-wrap:anywhere}.formula{font:500 14px/1.9 var(--vp-font-family-mono);padding:12px;background:var(--vp-c-bg);border:1px solid var(--vp-c-divider);overflow-wrap:anywhere}.vg-lab .note{border-left:3px solid var(--ink);padding:8px 12px;background:var(--vp-c-brand-soft);font-size:13px}.vg-lab .legend{font-size:12px;color:var(--vp-c-text-2)}
.diagram{display:block;width:100%;background:var(--vp-c-bg);border:1px solid var(--vp-c-divider);margin:20px 0}.diagram text{fill:var(--vp-c-text-2);font:13px var(--vp-font-family-mono)}.axes{fill:none;stroke:var(--vp-c-divider)}.reference{fill:none;stroke:var(--vp-c-text-2);stroke-width:2;stroke-dasharray:6 5}.selected-line{fill:none;stroke:var(--warm);stroke-width:3}.point{fill:var(--warm);stroke:var(--vp-c-bg);stroke-width:1}
.strip{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin:22px 0}.strip.two{grid-template-columns:repeat(2,minmax(0,1fr))}.strip>div,.chunks>div{min-width:0;padding:12px;border-left:2px solid var(--ink);background:var(--vp-c-bg)}.strip small,.chunks small{font-size:12px;color:var(--vp-c-text-2)}.strip b,.chunks b{display:block;font:600 20px/1.8 var(--vp-font-family-mono);overflow-wrap:anywhere}.strip span,.chunks span{font-size:11px;color:var(--vp-c-text-2)}.chunks{display:grid;grid-template-columns:repeat(auto-fit,minmax(105px,1fr));gap:12px;margin:20px 0}.chunks .wrong{border-color:var(--warm)}.wrong b{color:var(--warm)}
.scroll{max-width:100%;max-height:350px;overflow:auto;margin:18px 0}.scroll table{display:table;width:100%;margin:0;white-space:nowrap;border-collapse:collapse;font-size:calc(var(--ev-table-unit) * 12)}.scroll th,.scroll td{padding:11px 12px;border:1px solid var(--vp-c-divider)}.scroll td{background:var(--vp-c-bg);font-family:var(--vp-font-family-mono)}.scroll th{background:var(--vp-c-bg-soft)}.mask td{text-align:center}.mask .allowed{background:var(--vp-c-brand-soft);color:var(--ink);font-weight:700}
footer{display:flex;flex-wrap:wrap;align-items:center;gap:10px;margin-top:24px;padding-top:18px;border-top:1px solid var(--vp-c-divider);font-size:12px;color:var(--vp-c-text-2)}footer>span{flex:1 1 180px}.vg-lab .copy-status{font-size:12px}details{margin-top:12px;font-size:13px}summary{min-height:44px;padding:10px 0;cursor:pointer}.raw pre{max-height:260px;overflow:auto;white-space:pre;padding:14px;border:1px solid var(--vp-c-divider);background:var(--vp-c-bg);font:12px/1.7 var(--vp-font-family-mono)}.dark .vg-lab{--ink:#70d5be;--warm:#edbc88}
@media(max-width:640px){.vg-lab{padding:18px 12px}.vg-lab h3{font-size:20px}.controls>label{flex-basis:100%}.scope{max-width:120px;text-align:right}.stats{grid-template-columns:1fr}.strip{grid-template-columns:1fr 1fr}.diagram text{font-size:20px}.chunks{grid-template-columns:1fr 1fr}}
</style>
