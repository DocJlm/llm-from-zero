<script setup>
import { computed, onMounted, reactive, ref, useId, watch } from 'vue'
import saved from '../data/unified-multimodal-examples.json'
import { representationExample, vocabularyExample, attentionExample, samplingExample, reductionExample, evaluationExample, teachingRecord } from '../utils/unified-multimodal.mjs'

const props=defineProps({mode:{type:String,default:'representation'}}), uid=useId()
const titles={
  representation:['01 / 信息','同一个表示，能找回哪一张原图'],
  vocabulary:['02 / 概率','先限定图像，概率改变了哪一层'],
  attention:['03 / 可见范围','一条跨图连边，怎样让后文绕进来'],
  sampling:['04 / 采样','恢复哪个码，与重新遮哪个位置'],
  reduction:['05 / 权重','两边都取平均，为什么合起来不对'],
  evaluation:['06 / 评价','单项各对一半，组合可能一次也没对']
}
const defaults={
  representation:{p:.75,policy:'mean',observed:'A'},
  vocabulary:{boost:0,target:1,restricted:false},
  attention:{rule:'block',query:3,future:7},
  sampling:{prior:2/3,firstMask:.25,secondMask:2/3,tie:true,remask:'strict',guidance:2,temperature:1},
  reduction:{theta:.5,firstCount:1,method:'naive',taskP:.75},
  evaluation:{returned:88,parsed:80,correct:64,colorA:'blue',answerA:'blue',colorB:'blue',answerB:'red',promptPositions:40,branches:2,replicas:1}
}
const state=reactive(JSON.parse(JSON.stringify(defaults))), copied=ref('')
// Math.log/exp may differ by one ULP across Node and browser engines.
// Keep rounded teaching output in SSR; reveal full browser precision after hydration.
const mounted=ref(false)
onMounted(()=>{mounted.value=true})
const mode=computed(()=>Object.hasOwn(titles,props.mode)?props.mode:'representation'),title=computed(()=>titles[mode.value])
const functions={representation:representationExample,vocabulary:vocabularyExample,attention:attentionExample,sampling:samplingExample,reduction:reductionExample,evaluation:evaluationExample}
watch(()=>state.evaluation.returned,v=>{state.evaluation.parsed=Math.min(v,state.evaluation.parsed)},{flush:'sync'})
watch(()=>state.evaluation.parsed,v=>{state.evaluation.correct=Math.min(v,state.evaluation.correct)},{flush:'sync'})
const input=computed(()=>state[mode.value]),result=computed(()=>functions[mode.value](input.value))
const record=computed(()=>teachingRecord(mode.value,input.value,result.value,saved.sources))
watch(record,()=>{copied.value=''})
const fmt=(x,n=5)=>x===null?'未定义':(Number(x.toFixed(n))||0).toLocaleString('zh-CN',{maximumFractionDigits:n})
const pct=x=>x===null?'未定义':fmt(x*100,2)+'%'
const colorLabel=x=>x==='red'?'红':'蓝'
const pixelStyle=x=>({backgroundColor:'rgb('+[1,2,3].map(()=>Math.round(x/2*255)).join(',')+')',color:x>.85?'#141414':'#fff'})
const extraCell=(i,j)=>result.value.extra.some(([a,b])=>a===i&&b===j)
function reset(){copied.value='';Object.assign(state[mode.value],defaults[mode.value])}
async function copyRecord(){
  const value=record.value
  try{await navigator.clipboard.writeText(value);copied.value=value===record.value?'已复制当前记录':'已复制点击时的记录，输入已改变'}
  catch{copied.value='请展开下方完整记录，手动复制'}
}
</script>

<template>
  <section class="um-lab" :data-unified-mode="mode" :aria-labelledby="uid+'-title'">
    <header><span class="eyebrow">{{ title[0] }}</span><span class="scope">解析算例 · 无模型运行</span></header>
    <h3 :id="uid+'-title'">{{ title[1] }}</h3>

    <template v-if="mode==='representation'">
      <p>两张四像素图的平均值都是1。解码器只能看到这个平均值；改变先验与输出策略，分别观察重建误差和原件命中率。</p>
      <div class="controls">
        <label :for="uid+'-p'">原件A的概率 = {{ pct(input.p) }}<input :id="uid+'-p'" v-model.number="input.p" type="range" min="0" max="1" step="0.05"></label>
        <label :for="uid+'-policy'">怎样输出<select :id="uid+'-policy'" v-model="input.policy"><option value="mean">输出条件均值</option><option value="map">总选更常见的原件</option><option value="distribution">按原分布独立抽取</option></select></label>
        <label v-if="input.policy==='distribution'" :for="uid+'-observed'">查看一种可能输出<select :id="uid+'-observed'" v-model="input.observed"><option value="A">查看A</option><option value="B">查看B</option></select></label>
      </div>
      <div class="pixel-comparison">
        <figure v-for="(pixels,i) in result.originals" :key="i"><figcaption>原件{{ i===0?'A':'B' }} · {{ pct(result.weights[i]) }}</figcaption><div class="pixels" :aria-label="pixels.join(', ')"><span v-for="(v,j) in pixels" :key="j" :style="pixelStyle(v)">{{ fmt(v,2) }}</span></div><small>编码后：1</small></figure>
        <div class="flow-arrow" aria-hidden="true">→</div>
        <figure class="chosen"><figcaption>{{ input.policy==='distribution'?'一种可能输出':'确定输出' }}</figcaption><div class="pixels" :aria-label="result.displayed.join(', ')"><span v-for="(v,j) in result.displayed" :key="j" :style="pixelStyle(v)">{{ fmt(v,2) }}</span></div><small>当前展示概率：{{ pct(result.displayed_probability) }}</small></figure>
      </div>
      <div class="stats" aria-live="polite"><div><small>期望四坐标MSE</small><strong>{{ fmt(result.expected_MSE) }}</strong></div><div><small>命中当前原件</small><strong>{{ pct(result.original_hit_probability) }}</strong></div><div><small>回答“有非零像素”</small><strong>{{ pct(result.question_success) }}</strong></div></div>
      <p class="note">均值最小化MSE，却可能不是任何一张真实原图。独立抽样保持总体分布，未补回当前原件的身份。此处计算分布与期望，没有真的随机抽图；概率为0的展示对象不会被当前分布产生。</p>
    </template>

    <template v-else-if="mode==='vocabulary'">
      <p>联合表含两项文字和三枚图码。给所有图像logit加同一个数，看看它怎样改变“该不该输出图像”，却不改变图内相对比例。</p>
      <div class="controls">
        <label :for="uid+'-boost'">所有图像logit加 {{ fmt(input.boost,2) }}<input :id="uid+'-boost'" v-model.number="input.boost" type="range" min="-3" max="3" step="0.25"></label>
        <label :for="uid+'-target'">目标局部图码<select :id="uid+'-target'" v-model.number="input.target"><option :value="0">0 → 联合3</option><option :value="1">1 → 联合4</option><option :value="2">2 → 联合2</option></select></label>
      </div>
      <label class="check" :for="uid+'-restrict'"><input :id="uid+'-restrict'" v-model="input.restricted" type="checkbox">只在图码内归一化，排除文字</label>
      <div class="scroll" tabindex="0" role="region" aria-label="联合词表概率与梯度"><table><thead><tr><th>联合ID / 含义</th><th>当前概率</th><th>对该logit的梯度</th></tr></thead><tbody><tr v-for="(name,i) in result.labels" :key="i" :class="{target:i===result.joint_target}"><th>{{ i }} / {{ name }}{{ i===result.joint_target?' ← 目标':'' }}</th><td><span class="probability">{{ pct(result.active[i]) }}</span><span class="bar"><i :style="{width:result.active[i]*100+'%'}"></i></span></td><td>{{ fmt(result.gradients[i]) }}</td></tr></tbody></table></div>
      <div class="stats" aria-live="polite"><div><small>完整表中的图像总概率</small><strong>{{ pct(result.image_mass) }}</strong></div><div><small>当前目标概率</small><strong>{{ pct(result.target_probability) }}</strong></div><div><small>当前交叉熵</small><strong>{{ fmt(result.active_CE,6) }}</strong></div></div>
      <p class="formula">完整CE {{ fmt(result.joint_CE,6) }} = 类型项 {{ fmt(result.type_CE,6) }} + 图内项 {{ fmt(result.image_CE,6) }}</p>
      <p class="note">联合ID与局部图码须映射；限制候选改变了归一化。梯度针对独立logit变量，不保证一次共享网络参数更新后，每个logit都按相同方向变化。</p>
    </template>

    <template v-else-if="mode==='attention'">
      <p>A0/A1是第一张图，B0/B1是第二张图。选一行查看它能读哪些位置，再改变未来文字u的数值，检查是否能经第二张图绕回A0。</p>
      <div class="controls">
        <label :for="uid+'-rule'">可见范围<select :id="uid+'-rule'" v-model="input.rule"><option value="block">外部因果，同图双向</option><option value="causal">全部按因果顺序</option><option value="merged">故意把两图并成一个块</option></select></label>
        <label :for="uid+'-query'">查看查询行<select :id="uid+'-query'" v-model.number="input.query"><option v-for="(name,i) in result.labels" :key="i" :value="i">{{ i }} / {{ name }}</option></select></label>
        <label :for="uid+'-future'">后文u的数值 = {{ input.future }}<input :id="uid+'-future'" v-model.number="input.future" type="range" min="0" max="10" step="1"></label>
      </div>
      <div class="scroll matrix-scroll" tabindex="0" role="region" aria-label="混合序列允许矩阵"><table class="mask"><thead><tr><th>查询↓ / 键→</th><th v-for="(name,j) in result.labels" :key="j">{{ j }}<br>{{ name }}</th></tr></thead><tbody><tr v-for="(row,i) in result.mask" :key="i" :class="{selected:i===input.query}"><th>{{ i }} / {{ result.labels[i] }}</th><td v-for="(v,j) in row" :key="j" :class="{allowed:v===1,extra:extraCell(i,j)}">{{ extraCell(i,j)?'+':v?'1':'·' }}</td></tr></tbody></table></div>
      <p class="legend">1为允许，·为禁止，+为相对“外部因果、同图双向”多开的非法边。暖色边框标出选中行；表格可用键盘横向滚动。</p>
      <p class="formula">当前行可读：{{ result.selected_keys.map(j=>j+'/'+result.labels[j]).join('，') }}</p>
      <div class="stats" aria-live="polite"><div><small>允许格 / 非法新增格</small><strong>{{ result.allowed }} / {{ result.extra.length }}</strong></div><div><small>两层后A0的数值</small><strong>{{ fmt(result.A0_after_two_layers) }}</strong></div><div><small>u能否经两层传入A0</small><strong>{{ result.future_to_A0_two_layers?'能':'不能' }}</strong></div></div>
      <p class="note">每层只对允许位置做均匀平均，初始仅u有数值，其余为0。这是数据依赖算例，不是训练后注意力权重。故意合并两图时，u→B→A形成绕路；u=0时数值恰为0也不能证明没有这条依赖。</p>
    </template>

    <template v-else-if="mode==='sampling'">
      <p>真实码A或B可以被遮成M，M以后只留在M。先算“最后看见M时，上一步可能是什么”，再把它与生成时的选码、重遮罩分开。</p>
      <div class="controls">
        <label :for="uid+'-prior'">原始A概率<select :id="uid+'-prior'" v-model.number="input.prior"><option :value="0">0</option><option :value="0.25">1/4</option><option :value="0.5">1/2</option><option :value="2/3">2/3</option><option :value="1">1</option></select></label>
        <label :for="uid+'-first-mask'">第一步遮罩概率 = {{ pct(input.firstMask) }}<input :id="uid+'-first-mask'" v-model.number="input.firstMask" type="range" min="0" max="1" step="0.05"></label>
        <label :for="uid+'-second-mask'">第二步遮罩概率<select :id="uid+'-second-mask'" v-model.number="input.secondMask"><option :value="0">0</option><option :value="1/3">1/3</option><option :value="2/3">2/3</option><option :value="1">1</option></select></label>
      </div>
      <p class="formula" aria-live="polite">两步后为M的概率：{{ pct(result.mask_probability) }}</p>
      <div class="scroll" tabindex="0" role="region" aria-label="前一步状态的后验"><table><thead><tr><th>已知条件</th><th>上一步A</th><th>上一步B</th><th>上一步M</th></tr></thead><tbody><tr><th>只知道最后是M</th><td v-for="j in 3" :key="j">{{ pct(result.posterior?.[j-1]??null) }}</td></tr><tr><th>还知道原件是A</th><td v-for="j in 3" :key="j">{{ pct(result.given_original_A?.[j-1]??null) }}</td></tr></tbody></table></div>
      <p class="legend">条件事件概率为0时显示“未定义”。原始A概率为0时，不能把“原件是A”的后验硬算成一项观测结果。</p>
      <h4>四个候选：下一轮重新遮住谁</h4>
      <div class="controls"><label :for="uid+'-remask'">并列处理<select :id="uid+'-remask'" v-model="input.remask"><option value="strict">严格低于第二小阈值</option><option value="stable">稳定排序，确实取一个</option></select></label><label class="check" :for="uid+'-tie'"><input :id="uid+'-tie'" v-model="input.tie" type="checkbox">让前两项置信度并列0.2</label></div>
      <div class="token-strip"><div v-for="(v,i) in result.confidence" :key="i" :class="{remasked:result.masked_positions.includes(i)}"><small>位置{{ i }} · {{ fmt(v,2) }}</small><b>{{ result.candidate[i] }} → {{ result.next_work[i] }}</b></div></div>
      <p class="formula">目标重遮1个；实际 {{ result.masked_positions.length }} 个。完整候选 [{{ result.candidate.join(', ') }}] 与下轮工作输入分别保存。</p>
      <h4>另一条自回归路线：CFG与类别温度</h4>
      <p>固定条件logit为[ln4,0]，无条件为[0,0]；下面直接计算两个类别的概率，没有运行图码模型。</p>
      <div class="controls"><label :for="uid+'-guidance'">CFG权重 = {{ input.guidance }}<input :id="uid+'-guidance'" v-model.number="input.guidance" type="range" min="0" max="5" step="1"></label><label :for="uid+'-temperature'">类别温度 = {{ fmt(input.temperature,2) }}<input :id="uid+'-temperature'" v-model.number="input.temperature" type="range" min="0.25" max="2" step="0.25"></label></div>
      <div class="stats" aria-live="polite"><div><small>类别0概率</small><strong>{{ pct(result.class_probabilities[0]) }}</strong></div><div><small>类别1概率</small><strong>{{ pct(result.class_probabilities[1]) }}</strong></div></div>
      <p class="note">类别温度改变选哪枚码，重遮罩规则改变哪些位置留待下一轮。稳定取一是明确替代规则，不冒称原严格阈值算法也一定遮一个；前向损坏、后验计算与生成控制也不是同一步操作。</p>
    </template>

    <template v-else-if="mode==='reduction'">
      <p>四条目标固定为[2,−1,−1,−1]。每条梯度为2(θ−y)，把样本切成两组，观察哪个平均给每条样本相同权重。</p>
      <div class="controls">
        <label :for="uid+'-theta'">共享参数θ = {{ fmt(input.theta,2) }}<input :id="uid+'-theta'" v-model.number="input.theta" type="range" min="-1" max="1" step="0.1"></label>
        <label :for="uid+'-count'">第一组样本数 = {{ input.firstCount }}<input :id="uid+'-count'" v-model.number="input.firstCount" type="range" min="1" max="3" step="1"></label>
        <label :for="uid+'-method'">怎样归约<select :id="uid+'-method'" v-model="input.method"><option value="global">直接对四样本取平均</option><option value="naive">错误：两组均值等权</option><option value="rank">按有效量补偿rank平均</option><option value="micro">同进程micro加权累积</option></select></label>
      </div>
      <div class="scroll" tabindex="0" role="region" aria-label="每样本的有效梯度权重"><table><thead><tr><th>样本 / 目标</th><th>所在组</th><th>单样本梯度</th><th>当前有效权重</th></tr></thead><tbody><tr v-for="(v,i) in result.targets" :key="i"><th>{{ i }} / {{ v }}</th><td>{{ i<input.firstCount?0:1 }}</td><td>{{ fmt(result.gradients[i]) }}</td><td>{{ fmt(result.per_sample_weights[i]) }}</td></tr></tbody></table></div>
      <div class="stats" aria-live="polite"><div><small>当前汇总梯度</small><strong>{{ fmt(result.active_gradient) }}</strong></div><div><small>正确全局梯度</small><strong>{{ fmt(result.global_gradient) }}</strong></div><div><small>绝对差</small><strong>{{ fmt(result.absolute_error) }}</strong></div></div>
      <p class="formula">本地均值梯度：[{{ result.local_gradients.map(v=>fmt(v)).join(', ') }}]<br>补偿rank平均时，本地损失乘 [{{ result.rank_loss_coefficients.join(', ') }}]，随后通信再平均。<br>同进程micro累积乘 [{{ result.micro_loss_coefficients.join(', ') }}]，不再按rank平均。</p>
      <h4>每步只选一种任务时，还多一个采样概率</h4>
      <label :for="uid+'-task-p'">选Q的概率 = {{ pct(input.taskP) }}<input :id="uid+'-task-p'" v-model.number="input.taskP" type="range" min="0" max="1" step="0.05"></label>
      <p class="formula" aria-live="polite">目标各占一半；选中Q/G后损失应分别乘：{{ result.task_loss_coefficients?result.task_loss_coefficients.map(v=>fmt(v)).join(' / '):'无法恢复：某任务永远不会被抽到' }}。</p>
      <p class="note">2/2切分时，错误rank均值可能恰好与全局一致；换回1/3才能看见问题。任务权重修正的是期望梯度，不保证有限训练轨迹相同。这里没有执行DDP、梯度通信或参数更新。</p>
    </template>

    <template v-else>
      <p>先保留全部96条计划，再逐层查看返回、解析和正确。下面的数由你设定，不是Lab113模型运行成绩。</p>
      <div class="controls">
        <label :for="uid+'-returned'">返回文字 = {{ input.returned }}<input :id="uid+'-returned'" v-model.number="input.returned" type="range" min="0" max="96" step="1"></label>
        <label :for="uid+'-parsed'">其中可解析 = {{ input.parsed }}<input :id="uid+'-parsed'" v-model.number="input.parsed" type="range" min="0" :max="input.returned" step="1" :disabled="input.returned===0"></label>
        <label :for="uid+'-correct'">其中正确 = {{ input.correct }}<input :id="uid+'-correct'" v-model.number="input.correct" type="range" min="0" :max="input.parsed" step="1" :disabled="input.parsed===0"></label>
      </div>
      <div class="stats" aria-live="polite"><div><small>全96条准确率</small><strong>{{ pct(result.accuracy_all) }}</strong></div><div><small>可解析部分准确率</small><strong>{{ pct(result.accuracy_parseable) }}</strong></div><div><small>返回 / 可解析覆盖</small><strong>{{ pct(result.return_coverage) }} / {{ pct(result.parseable_coverage) }}</strong></div></div>
      <p class="formula">缺失 {{ result.missing }}；返回但不可解析 {{ result.unparseable }}；可解析但答错 {{ result.wrong }}。</p>
      <h4>两条图文：答案要对实际生成的图片负责</h4>
      <div class="pair-cards"><div v-for="row in result.rows" :key="row.slot" class="pair">
        <p class="pair-title">slot {{ row.slot }} · 要求{{ colorLabel(row.requested) }}色</p><div class="actual-swatch" :class="row.actual">{{ colorLabel(row.actual) }}色图片</div>
        <label :for="uid+'-color-'+row.slot">实际图像颜色<select :id="uid+'-color-'+row.slot" v-model="input['color'+row.slot]"><option value="red">红</option><option value="blue">蓝</option></select></label>
        <label :for="uid+'-answer-'+row.slot">后续问答说<select :id="uid+'-answer-'+row.slot" v-model="input['answer'+row.slot]"><option value="red">红</option><option value="blue">蓝</option></select></label>
        <p>生成条件{{ row.G?'对':'错' }} · 依据图片回答{{ row.Q?'对':'错' }} · 同时{{ row.joint?'成功':'失败' }}</p>
      </div></div>
      <div class="stats" aria-live="polite"><div><small>生成 / 视觉问答</small><strong>{{ pct(result.G) }} / {{ pct(result.Q) }}</strong></div><div><small>逐slot同时成功</small><strong>{{ pct(result.joint) }}</strong></div><div><small>直接相乘两个边缘</small><strong>{{ pct(result.product_of_marginals) }}</strong></div></div>
      <p class="note">默认两项都对一半，却在不同slot成功，联合为0。图像ref已假定正确；若引用错位，还需要先修正配对，不能只看两个总分。</p>
      <details class="resource"><summary>把同一请求的KV占用算清楚</summary>
        <p>固定24层、16个KV头、每头128维、bf16。假定提示与576枚图码都已经前向进入缓存；这里不是实际循环末尾长度或峰值测量。</p>
        <div class="controls">
          <label :for="uid+'-prompt'">提示位置 = {{ input.promptPositions }}<input :id="uid+'-prompt'" v-model.number="input.promptPositions" type="range" min="8" max="128" step="8"></label>
          <label :for="uid+'-branches'">分支数<select :id="uid+'-branches'" v-model.number="input.branches"><option :value="1">1</option><option :value="2">2（CFG）</option></select></label>
          <label :for="uid+'-replicas'">独立完整模型副本 = {{ input.replicas }}<input :id="uid+'-replicas'" v-model.number="input.replicas" type="range" min="1" max="4" step="1"></label>
        </div>
        <div class="stats" aria-live="polite"><div><small>单设备名义KV</small><strong>{{ fmt(result.nominal_KV_single_device_MiB,3) }} MiB</strong></div><div><small>所有副本合计</small><strong>{{ fmt(result.nominal_KV_all_replicas_MiB,3) }} MiB</strong></div></div>
        <p class="formula">每位置 {{ result.nominal_KV_per_position_bytes.toLocaleString() }} 字节 × {{ result.assumed_cached_positions }} 位置。</p>
        <p class="note">复制模型分请求不降低单卡KV；权重、激活和临时量另算。这个算账也不包含seed、随机状态、步号与缓存一致性等完整恢复条件。</p>
      </details>
    </template>

    <footer><span>显示值经舍入；宽表和记录可横向滚动</span><button type="button" @click="reset">复位本例</button><button type="button" @click="copyRecord">复制当前记录</button></footer>
    <p class="copy-status" role="status">{{ copied }}</p>
    <details class="raw"><summary>查看完整输入、结果与来源</summary><pre tabindex="0">{{ mounted ? record : '完整精度记录将在页面就绪后显示' }}</pre></details>
  </section>
</template>

<style scoped>
.um-lab{--ink:#06736a;--warm:#9b521c;min-width:0;margin:32px 0;padding:26px;border:1px solid var(--vp-c-divider);border-top:3px solid var(--ink);border-radius:6px;background:var(--vp-c-bg-soft);color:var(--vp-c-text-1);font-family:var(--vp-font-family-base)}
header{display:flex;justify-content:space-between;align-items:baseline;gap:16px}.eyebrow{font:600 12px/1.6 var(--vp-font-family-mono);letter-spacing:.08em;color:var(--ink)}.scope{font-size:11px;color:var(--vp-c-text-2)}.um-lab h3{margin:12px 0 18px;font-size:23px;line-height:1.45}.um-lab h4{margin:26px 0 12px;font-size:17px}.um-lab p{margin:14px 0;font-size:14px;line-height:1.9}
.controls{display:flex;flex-wrap:wrap;gap:18px 22px;margin:20px 0}.controls>label{flex:1 1 175px;min-width:0}label{display:block;font-size:13px;font-weight:600}input[type=range]{display:block;width:100%;min-height:42px;margin-top:8px;accent-color:var(--ink)}select{display:block;width:100%;min-height:44px;margin-top:7px;padding:8px 24px 8px 10px;border:1px solid var(--vp-c-divider);border-radius:4px;background:var(--vp-c-bg);color:var(--vp-c-text-1);font:inherit}.check{display:flex;align-items:center;gap:10px;min-height:44px;margin:12px 0}.check input{width:19px;height:19px;accent-color:var(--ink);flex-shrink:0}input:disabled{opacity:.5}button{min-height:44px;padding:9px 12px;border:1px solid var(--vp-c-divider);border-radius:4px;background:var(--vp-c-bg);color:var(--vp-c-text-1);font-size:13px;cursor:pointer}button:hover{border-color:var(--ink);color:var(--ink)}:is(button,input,select,summary,pre,.scroll):focus-visible{outline:2px solid var(--ink);outline-offset:3px}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:18px;margin:20px 0;padding:18px 0;border-block:1px solid var(--vp-c-divider)}.stats>div{min-width:0}.stats small{display:block;font-size:12px;color:var(--vp-c-text-2)}.stats strong{display:block;font:600 22px/1.6 var(--vp-font-family-mono);color:var(--ink);overflow-wrap:anywhere}.formula{padding:12px;background:var(--vp-c-bg);border:1px solid var(--vp-c-divider);font:500 14px/1.9 var(--vp-font-family-mono);overflow-wrap:anywhere}.um-lab .note{border-left:3px solid var(--ink);padding:8px 12px;background:var(--vp-c-brand-soft);font-size:13px}.um-lab .legend{font-size:12px;color:var(--vp-c-text-2)}
.pixel-comparison{display:grid;grid-template-columns:1fr 1fr 30px 1fr;gap:14px;align-items:center;margin:24px 0}.pixel-comparison figure{margin:0;min-width:0}.pixel-comparison figcaption{font-size:12px;margin-bottom:8px}.pixels{display:grid;grid-template-columns:1fr 1fr;gap:2px;border:1px solid var(--vp-c-divider);padding:2px;background:var(--vp-c-bg)}.pixels span{display:flex;align-items:center;justify-content:center;aspect-ratio:1;font:600 calc(var(--ev-table-unit) * 16) var(--vp-font-family-mono)}.pixel-comparison small{display:block;margin-top:8px;font-size:11px;color:var(--vp-c-text-2)}.flow-arrow{font-size:25px;color:var(--ink)}.chosen .pixels{border-color:var(--ink)}
.scroll{max-width:100%;max-height:390px;overflow:auto;margin:18px 0}.scroll table{display:table;width:100%;margin:0;white-space:nowrap;border-collapse:collapse;font-size:calc(var(--ev-table-unit) * 12)}.scroll th,.scroll td{padding:11px 12px;border:1px solid var(--vp-c-divider)}.scroll td{background:var(--vp-c-bg);font-family:var(--vp-font-family-mono)}.scroll th{background:var(--vp-c-bg-soft)}.target th{color:var(--ink)}.probability{display:block;min-width:90px}.bar{display:block;height:5px;width:100%;background:var(--vp-c-divider);margin-top:7px}.bar i{display:block;height:100%;background:var(--ink)}.mask td{text-align:center;min-width:34px}.mask th{font-size:calc(var(--ev-table-unit) * 11)}.mask .allowed{color:var(--ink);background:var(--vp-c-brand-soft);font-weight:700}.mask .extra{color:var(--warm);background:color-mix(in srgb,var(--warm) 15%,var(--vp-c-bg));font-weight:800}.mask .selected{outline:2px solid var(--warm);outline-offset:-2px}
.token-strip{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:10px;margin:20px 0}.token-strip>div{padding:12px;border-left:2px solid var(--ink);background:var(--vp-c-bg)}.token-strip small{font-size:11px;color:var(--vp-c-text-2)}.token-strip b{display:block;font:600 21px/1.8 var(--vp-font-family-mono)}.token-strip .remasked{border-color:var(--warm)}.token-strip .remasked b{color:var(--warm)}
.pair-cards{display:grid;grid-template-columns:1fr 1fr;gap:16px}.pair{min-width:0;border:1px solid var(--vp-c-divider);background:var(--vp-c-bg);padding:14px}.pair label{margin:12px 0}.um-lab .pair-title{font-size:13px;margin-top:0}.actual-swatch{display:flex;min-height:76px;align-items:center;justify-content:center;color:#fff;font-size:14px;font-weight:700}.actual-swatch.red{background:#b83029}.actual-swatch.blue{background:#214bac}
footer{display:flex;flex-wrap:wrap;align-items:center;gap:10px;margin-top:24px;padding-top:18px;border-top:1px solid var(--vp-c-divider);font-size:12px;color:var(--vp-c-text-2)}footer>span{flex:1 1 180px}.um-lab .copy-status{font-size:12px}details{margin-top:12px;font-size:13px}summary{min-height:44px;padding:10px 0;cursor:pointer}.raw pre{max-height:260px;max-width:100%;overflow:auto;white-space:pre;padding:14px;border:1px solid var(--vp-c-divider);background:var(--vp-c-bg);font:12px/1.7 var(--vp-font-family-mono)}.resource{padding:0 12px;border:1px solid var(--vp-c-divider);background:var(--vp-c-bg)}.dark .um-lab{--ink:#70d5be;--warm:#edbc88}
@media(max-width:640px){.um-lab{padding:18px 12px}.um-lab h3{font-size:20px}.controls>label{flex-basis:100%}.scope{max-width:120px;text-align:right}.stats{grid-template-columns:1fr}.pixel-comparison{grid-template-columns:1fr 1fr;gap:18px}.flow-arrow{display:none}.chosen{grid-column:1/-1;max-width:160px;justify-self:center;width:100%}.token-strip{grid-template-columns:1fr 1fr}.pair-cards{grid-template-columns:1fr}}
</style>
