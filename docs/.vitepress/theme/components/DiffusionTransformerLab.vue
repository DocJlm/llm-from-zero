<script setup>
import { computed, ref, useId, watch } from 'vue'
import saved from '../data/dit-examples.json'
import { patchOrder, positionAttention, modulation, scalarGradient, modelBudget, cfgAndSampling, teachingRecord } from '../utils/dit.mjs'

const props = defineProps({ mode: { type: String, default: 'patch' } }), uid = useId()
const titles = {
  patch: ['01 / 数组', '同样的数，换一个次序会怎样'],
  attention: ['02 / 位置', '重排内容时，位置跟着谁走'],
  modulation: ['03 / 条件', '同一份调制，广播到两个位置'],
  gradient: ['04 / 梯度', '头、门和分支，谁先收到信号'],
  budget: ['05 / 预算', '参数接近，计算可能差很多'],
  guidance: ['06 / 采样', '先看混合通道，再数实际调用']
}
const mode = computed(() => Object.hasOwn(titles, props.mode) ? props.mode : 'patch')
const title = computed(() => titles[mode.value])
const fmt = (x, digits = 4) => x === null ? '未测量' : (Number(x.toFixed(digits)) || 0).toLocaleString('zh-CN', { maximumFractionDigits: digits })
const vec = a => '(' + a.map(v => fmt(v)).join(', ') + ')'
const patch = ref(2), selected = ref(0), channel = ref(0), wrongOrder = ref(false)
watch(patch, () => { selected.value = 0 }, { flush: 'sync' })
const patches = computed(() => patchOrder({ patch: patch.value, selected: selected.value, wrongOrder: wrongOrder.value }))
const selectedCell = (y, x) => Math.floor(y / patch.value) * (4 / patch.value) + Math.floor(x / patch.value) === selected.value
const position = ref(true), permutation = ref('none'), focus = ref(1), query = ref(0)
const attention = computed(() => positionAttention({ position: position.value, permutation: permutation.value, focus: focus.value }))
const querySlot = computed(() => attention.value.order.indexOf(query.value))
const xy = slot => [80 + (slot % 2) * 260, 55 + Math.floor(slot / 2) * 110]
const scale0 = ref(1), shift0 = ref(.25), gate0 = ref(.5), gate1 = ref(0), epsilon = ref(1e-6)
const conditioned = computed(() => modulation({ scale0: scale0.value, shift0: shift0.value, gate0: gate0.value, gate1: gate1.value, epsilon: epsilon.value }))
const initialHead = ref(0), initialGate = ref(0), rate = ref(.25), rounds = ref(3), stage = ref(0)
watch(rounds, () => { stage.value = 0 }, { flush: 'sync' })
const gradient = computed(() => scalarGradient({ head: initialHead.value, gate: initialGate.value, rate: rate.value, steps: rounds.value }))
const row = computed(() => gradient.value.trace[stage.value])
const names = ['w：输出头', 'g：残差门', 'a：分支参数']
const modelId = ref(saved.models[0].id), unit = ref(1)
const model = computed(() => saved.models.find(m => m.id === modelId.value))
const budget = computed(() => modelBudget(model.value, saved.models[0]))
const scale = ref(1.5), channels = ref(3), entry = ref('author-ddp'), images = ref(50), world = ref(4), batch = ref(8), steps = ref(250)
const guidance = computed(() => cfgAndSampling({ scale: scale.value, channels: channels.value, entry: entry.value, images: images.value, world: world.value, batch: batch.value, steps: steps.value }))
const record = computed(() => {
  let input, result
  if (mode.value === 'patch') { input = { patch: patch.value, selected: selected.value, visible_channel: channel.value, wrongOrder: wrongOrder.value }; result = patches.value }
  else if (mode.value === 'attention') { input = { position: position.value, permutation: permutation.value, focus: focus.value, selected_query_original_id: query.value }; result = attention.value }
  else if (mode.value === 'modulation') { input = { scale0: scale0.value, shift0: shift0.value, gate0: gate0.value, gate1: gate1.value, epsilon: epsilon.value }; result = conditioned.value }
  else if (mode.value === 'gradient') { input = { head: initialHead.value, gate: initialGate.value, rate: rate.value, steps: rounds.value, displayed_step: stage.value + 1 }; result = gradient.value }
  else if (mode.value === 'budget') { input = { model: modelId.value, displayed_unit: unit.value === 1 ? 'MAC' : 'approximate principal FLOPs', baseline: saved.models[0].id }; result = budget.value }
  else { input = { scale: scale.value, channels: channels.value, entry: entry.value, images: images.value, world: world.value, batch: batch.value, steps: steps.value }; result = guidance.value }
  return teachingRecord(mode.value, input, result, saved.sources)
})
function reset() {
  if (mode.value === 'patch') { patch.value = 2; selected.value = 0; channel.value = 0; wrongOrder.value = false }
  else if (mode.value === 'attention') { position.value = true; permutation.value = 'none'; focus.value = 1; query.value = 0 }
  else if (mode.value === 'modulation') { scale0.value = 1; shift0.value = .25; gate0.value = .5; gate1.value = 0; epsilon.value = 1e-6 }
  else if (mode.value === 'gradient') { initialHead.value = 0; initialGate.value = 0; rate.value = .25; rounds.value = 3; stage.value = 0 }
  else if (mode.value === 'budget') { modelId.value = saved.models[0].id; unit.value = 1 }
  else { scale.value = 1.5; channels.value = 3; entry.value = 'author-ddp'; images.value = 50; world.value = 4; batch.value = 8; steps.value = 250 }
}
const copied = ref('')
watch(record, () => { copied.value = '' })
async function copy() {
  const snapshot = record.value
  try { await navigator.clipboard.writeText(snapshot); copied.value = snapshot === record.value ? '已复制当前记录' : '已复制点击时的记录，输入已改变' }
  catch { copied.value = '请展开下方记录，手动复制' }
}
</script>

<template>
  <section class="dit-lab" :data-dit-mode="mode" :aria-labelledby="uid + '-title'">
    <header><span class="eyebrow">{{ title[0] }}</span><span class="scope">解析算例 · 无模型运行</span></header>
    <h3 :id="uid + '-title'">{{ title[1] }}</h3>

    <template v-if="mode === 'patch'">
      <p>两通道4×4数组分别是0—15与100—115。先切块，再按输出头的顺序拼回；此处没有经过学习到的投影。</p>
      <div class="controls">
        <label :for="uid + '-patch'">patch边长<select :id="uid + '-patch'" v-model.number="patch"><option v-for="n in [1,2,4]" :key="n" :value="n">{{ n }}</option></select></label>
        <label :for="uid + '-block'">选中哪一块（从0计）<select :id="uid + '-block'" v-model.number="selected"><option v-for="n in (4/patch)**2" :key="n" :value="n-1">块 {{ n-1 }}</option></select></label>
        <label :for="uid + '-channel'">查看通道<select :id="uid + '-channel'" v-model.number="channel"><option :value="0">通道0 · 0—15</option><option :value="1">通道1 · 100—115</option></select></label>
      </div>
      <label class="check"><input v-model="wrongOrder" type="checkbox">故意把输出的 u,v,c 误读成 c,u,v</label>
      <div class="grids">
        <div><h4>原数组 · 通道{{ channel }}</h4><div class="matrix" role="img" :aria-label="'原数组 '+patches.input[channel].map(r=>r.join(',')).join(';')"><template v-for="(r,y) in patches.input[channel]" :key="y"><span v-for="(n,x) in r" :key="x" :class="{selected:selectedCell(y,x)}">{{ n }}</span></template></div></div>
        <div><h4>拼回后 · 通道{{ channel }}</h4><div class="matrix" role="img" :aria-label="'拼回数组 '+patches.restored[channel].map(r=>r.join(',')).join(';')"><template v-for="(r,y) in patches.restored[channel]" :key="y"><span v-for="(n,x) in r" :key="x" :class="{selected:selectedCell(y,x),wrong:n!==patches.input[channel][y][x]}">{{ n }}<i v-if="n!==patches.input[channel][y][x]" aria-hidden="true">×</i></span></template></div></div>
      </div>
      <p class="legend">蓝底是选中块；×表示数值没有回到原来的坐标。</p>
      <div class="ribbon"><small>输入展开 · c,u,v</small><code>{{ patches.selected.input_cuv.join(' · ') }}</code><small>输出头解释 · u,v,c</small><code>{{ patches.selected.output_uvc.join(' · ') }}</code></div>
      <div class="stats" aria-live="polite"><div><small>块数</small><strong>{{ patches.tokens }}</strong></div><div><small>每块原始数值数</small><strong>{{ patches.raw_patch_width }}</strong></div><div><small>两通道合计错位坐标</small><strong>{{ patches.mismatches }} / 32</strong></div></div>
      <p class="note">p=1时块内只剩一个位置，两种次序恰好相同；改成p=2再看。逆排成功只证明排列正确，不证明后续线性投影可逆。</p>
    </template>

    <template v-else-if="mode === 'attention'">
      <p>四个内容向量是四维单位向量。可加位置 (sin x, cos x, sin y, cos y)，令K=内容+位置、Q=kK；给定V只有两维，计算单头 QKᵀ/√4。</p>
      <div class="controls">
        <label :for="uid + '-query'">观察哪个原输入<select :id="uid + '-query'" v-model.number="query"><option v-for="n in 4" :key="n" :value="n-1">原输入 {{ n-1 }}</option></select></label>
        <label :for="uid + '-permutation'">重排方式<select :id="uid + '-permutation'" v-model="permutation"><option value="none">顺序 0、1、2、3</option><option value="paired">顺序 2、0、3、1，位置随内容走</option><option value="reassign">顺序 2、0、3、1，按新槽重给位置</option></select></label>
        <label :for="uid + '-focus'">Q倍率 k={{ fmt(focus,2) }}<input :id="uid + '-focus'" v-model.number="focus" type="range" min="0.25" max="3" step="0.25"></label>
      </div>
      <label class="check"><input v-model="position" type="checkbox">加入二维位置向量</label>
      <svg class="attention-map" viewBox="0 0 420 220" role="img" :aria-label="'原输入'+query+'对当前四个位置的权重 '+attention.weights[querySlot].map(v=>fmt(v)).join(',')">
        <template v-for="(id,slot) in attention.order" :key="id">
          <line v-if="slot!==querySlot" :x1="xy(querySlot)[0]" :y1="xy(querySlot)[1]" :x2="xy(slot)[0]" :y2="xy(slot)[1]" :stroke-width="1+8*attention.weights[querySlot][slot]" class="attention-edge"/>
        </template>
        <circle :cx="xy(querySlot)[0]" :cy="xy(querySlot)[1]" r="33" :stroke-width="1+8*attention.weights[querySlot][querySlot]" class="self-loop"/>
        <g v-for="(id,slot) in attention.order" :key="id"><circle :cx="xy(slot)[0]" :cy="xy(slot)[1]" r="23" :class="id===query?'query-node':'node'"/><text :x="xy(slot)[0]" :y="xy(slot)[1]+6" text-anchor="middle" :class="id===query?'query-label':'node-label'">{{ id }}</text><text :x="xy(slot)[0]+(slot%2===0?-42:42)" :y="xy(slot)[1]+6" :text-anchor="slot%2===0?'end':'start'" class="slot-label">槽{{ slot }}</text></g>
      </svg>
      <p class="legend">圆内是原输入编号，圆旁是当前槽位；线宽只表示所选query的权重，自环表示读取自己。</p>
      <div class="scroll" tabindex="0" aria-label="四个query的注意力权重表"><table class="weights"><thead><tr><th>Q读取K</th><th v-for="id in attention.order" :key="id">原输入{{ id }}</th></tr></thead><tbody><tr v-for="(id,i) in attention.order" :key="id" :class="{active:id===query}"><th>原输入{{ id }}</th><td v-for="(w,j) in attention.weights[i]" :key="j"><div class="weight"><span :style="{width:w*100+'%'}"></span><b>{{ fmt(w) }}</b></div></td></tr></tbody></table></div>
      <div class="stats" aria-live="polite"><div><small>原输入{{ query }}的加权V</small><strong>{{ vec(attention.outputs_by_original_id[query]) }}</strong></div><div><small>该行权重和</small><strong>{{ fmt(attention.weights[querySlot].reduce((a,b)=>a+b,0)) }}</strong></div></div>
      <p class="note">共同重排完整token与V时，同一个原输入的输出保持；重新分配位置则改变了输入。关闭位置后，再试两种重排。这里给定了Q/K/V规则，没有声称位置编码本身就等于训练后的注意力。</p>
    </template>

    <template v-else-if="mode === 'modulation'">
      <p>两个位置h分别为(1,3)、(2,6)。先逐位置LN，再做 (1+s)⊙LN(h)+b。为了单独看门，分支函数固定为恒等映射F；最后输出 h+g⊙F。</p>
      <div class="controls">
        <label :for="uid+'-scale0'">第一维缩放 s₀={{ fmt(scale0) }}<input :id="uid+'-scale0'" v-model.number="scale0" type="range" min="-1" max="2" step="0.25"></label>
        <label :for="uid+'-shift0'">第一维平移 b₀={{ fmt(shift0) }}<input :id="uid+'-shift0'" v-model.number="shift0" type="range" min="-2" max="2" step="0.25"></label>
        <label :for="uid+'-gate0'">第一维门 g₀={{ fmt(gate0) }}<input :id="uid+'-gate0'" v-model.number="gate0" type="range" min="-1" max="1" step="0.25"></label>
        <label :for="uid+'-gate1'">第二维门 g₁={{ fmt(gate1) }}<input :id="uid+'-gate1'" v-model.number="gate1" type="range" min="-1" max="1" step="0.25"></label>
        <label :for="uid+'-epsilon'">LN稳定项<select :id="uid+'-epsilon'" v-model.number="epsilon"><option :value="0.000001">ε=10⁻⁶ · 规范</option><option :value="0">ε=0 · 本题手算</option></select></label>
      </div>
      <div class="actions"><button type="button" @click="gate0=0;gate1=0">两门归零</button><button type="button" @click="scale0=-1">让第一维的 1+s₀=0</button></div>
      <p class="formula">s={{ vec(conditioned.scales) }}　b={{ vec(conditioned.shifts) }}　g={{ vec(conditioned.gates) }}</p>
      <div class="scroll" tabindex="0" aria-label="归一化、调制和残差逐位置计算"><table><thead><tr><th>位置</th><th>h</th><th>均值 / 方差</th><th>LN(h)</th><th>F：调制后</th><th>h+g⊙F</th></tr></thead><tbody><tr v-for="(r,i) in conditioned.rows" :key="i"><th>{{ i+1 }}</th><td>{{ vec(r.hidden) }}</td><td>{{ fmt(r.mean) }} / {{ fmt(r.variance) }}</td><td>{{ vec(r.normalized) }}</td><td>{{ vec(r.modulated) }}</td><td class="result">{{ vec(r.output) }}</td></tr></tbody></table></div>
      <div class="stats" aria-live="polite"><div><small>若L为全部输出坐标之和，∂L/∂g</small><strong>{{ vec(conditioned.summed_output_gate_gradient) }}</strong></div></div>
      <p class="note">同一条件的s/b/g沿位置轴广播；LN统计仍各算各的。门归零会让残差输出回到h，却不必让门自己的梯度归零。本演示的恒等分支不能当成真实DiT的注意力或MLP。</p>
    </template>

    <template v-else-if="mode === 'gradient'">
      <p>给定 h=1+ga、y=wh、L=(y−1)²/2，初始a=2。每轮在同一旧参数点求全部导数，再同时更新；这是一条标量演算。</p>
      <div class="controls">
        <label :for="uid+'-head'">初始输出头w<select :id="uid+'-head'" v-model.number="initialHead"><option :value="0">0 · 零头</option><option :value="0.25">0.25 · 非零头</option></select></label>
        <label :for="uid+'-gate'">初始残差门g<select :id="uid+'-gate'" v-model.number="initialGate"><option :value="0">0 · 零门</option><option :value="0.25">0.25 · 非零门</option></select></label>
        <label :for="uid+'-rate'">学习率<select :id="uid+'-rate'" v-model.number="rate"><option v-for="r in [.05,.1,.25]" :key="r" :value="r">{{ r }}</option></select></label>
        <label :for="uid+'-rounds'">演算轮数<select :id="uid+'-rounds'" v-model.number="rounds"><option :value="3">3</option><option :value="6">6</option></select></label>
      </div>
      <div class="steps" aria-label="查看哪一轮"><button v-for="r in gradient.trace" :key="r.step" type="button" :aria-pressed="stage===r.step-1" @click="stage=r.step-1">第{{ r.step }}轮</button></div>
      <div class="flow" role="img" :aria-label="'第'+row.step+'轮，h='+fmt(row.hidden)+'，y='+fmt(row.prediction)"><div><small>输入</small><b>1</b></div><div><small>残差 h=1+ga</small><b>{{ fmt(row.hidden) }}</b></div><div><small>预测 y=wh</small><b>{{ fmt(row.prediction) }}</b></div><div><small>目标</small><b>1</b></div></div>
      <div class="scroll" tabindex="0" aria-label="选定轮次的参数和梯度"><table><thead><tr><th>对象</th><th>更新前</th><th>本轮梯度</th><th>同时更新后</th></tr></thead><tbody><tr v-for="(name,i) in names" :key="i"><th>{{ name }}</th><td>{{ fmt(row.parameters[i],8) }}</td><td :class="row.gradients[i]===0?'zero':'result'">{{ fmt(row.gradients[i],8) }}</td><td>{{ fmt(row.next[i],8) }}</td></tr></tbody></table></div>
      <p class="note" aria-live="polite">第{{ row.step }}轮：{{ row.gradients.every(v=>v===0)?'三个梯度均为零':names.filter((_,i)=>row.gradients[i]!==0).join('、')+' 有非零梯度' }}。先切换轮次，再试非零头/门；出现信号的先后取决于当前计算图与初值，不是所有网络固定的“三步规律”。</p>
    </template>

    <template v-else-if="mode === 'budget'">
      <p>读取Lab110 B已冻结的7种预算对照。基准D64-L4-P2的主要矩阵前向为3,436,544 MAC/样本，固定4000更新、全局batch24。</p>
      <div class="controls">
        <label :for="uid+'-model'">选择骨干<select :id="uid+'-model'" v-model="modelId"><option v-for="m in saved.models" :key="m.id" :value="m.id">{{ m.id }}</option></select></label>
        <label :for="uid+'-unit'">前向显示单位<select :id="uid+'-unit'" v-model.number="unit"><option :value="1">MAC · 一次乘加计1</option><option :value="2">主要矩阵FLOPs · 约2×MAC</option></select></label>
      </div>
      <div class="compare-bars"><div v-for="field in ['parameters','MACs']" :key="field"><h4>{{ field==='parameters'?'可学习参数':'主要矩阵MAC/样本' }}</h4><div v-for="(m,i) in [saved.models[0],model]" :key="i"><small>{{ i===0?'基准':'所选' }} {{ fmt(m[field],0) }}</small><span class="bar-track"><span :class="i===0?'base-bar':'chosen-bar'" :style="{width:100*m[field]/Math.max(model[field],saved.models[0][field])+'%'}"></span></span></div></div></div>
      <p class="legend">同一栏两条使用相同尺度；参数栏与MAC栏之间不按条长比较。</p>
      <div class="stats" aria-live="polite"><div><small>参数 / 基准</small><strong>{{ fmt(budget.parameter_ratio) }}×</strong></div><div><small>前向MAC / 基准</small><strong>{{ fmt(budget.MAC_ratio) }}×</strong></div><div><small>同主要矩阵预算更新数</small><strong>{{ fmt(budget.equal_principal_budget_updates,0) }}</strong></div></div>
      <div class="scroll" tabindex="0" aria-label="模型预算明细"><table class="budget-table"><tbody><tr><th>所选前向 · {{ unit===1?'MAC':'近似主要矩阵FLOPs' }}</th><td>{{ fmt(budget.MACs*unit,0) }}</td></tr><tr><th>固定位置数值数（不训练）</th><td>{{ fmt(budget.fixed_values,0) }}</td></tr><tr><th>完整更新取整后的余量 · MAC/全局样本槽</th><td>{{ fmt(budget.unused_budget_per_global_sample,0) }}</td></tr><tr><th>声明的FP32状态张量下界 · 字节</th><td>{{ fmt(budget.FP32_state_tensor_lower_bytes,0) }}</td></tr></tbody></table></div>
      <p class="note">取整步数按MAC预算计算，换显示单位不改变它。状态式20P+8F含raw/梯度/Adam/EMA与两份固定位置，不含激活、临时区、通信桶。时间、峰值显存和生成分数均未测量；“同主要矩阵预算”不等于同真实训练成本。</p>
    </template>

    <template v-else>
      <p>给定条件噪声εc=(1,−2,3,4)，空条件ε∅=(0,1,1,−2)。先算 ε∅+s(εc−ε∅)，再看执行入口是否真的调用两分支。</p>
      <div class="controls">
        <label :for="uid+'-scale'">CFG强度 s={{ fmt(scale,2) }}<input :id="uid+'-scale'" v-model.number="scale" type="range" min="0" max="5" step="0.25"></label>
        <label :for="uid+'-channels'">代数混合的噪声通道<select :id="uid+'-channels'" v-model.number="channels"><option :value="3">前三通道；第4通道保留条件值</option><option :value="4">全部四通道</option></select></label>
        <label :for="uid+'-entry'">执行入口<select :id="uid+'-entry'" v-model="entry"><option value="author-ddp">作者批量：s≥1，s&gt;1双分支</option><option value="always-two">教学比较：固定双分支</option></select></label>
      </div>
      <div class="actions"><button type="button" @click="scale=0">观察s=0</button><button type="button" @click="scale=1">观察s=1</button><button type="button" @click="scale=1.5">观察s=1.5</button></div>
      <div class="scroll" tabindex="0" aria-label="CFG 代数混合与入口规则对照"><table><thead><tr><th>噪声通道</th><th>条件 / 空条件</th><th>代数混合</th><th>按入口规则计算</th></tr></thead><tbody><tr v-for="(v,i) in guidance.conditional" :key="i" :class="{fourth:i===3}"><th>{{ i+1 }} {{ i===3&&guidance.guided_channels===3?'· 保留':'' }}</th><td>{{ fmt(v) }} / {{ fmt(guidance.unconditional[i]) }}</td><td>{{ fmt(guidance.algebraic_mix[i]) }}</td><td class="result">{{ guidance.valid_execution?fmt(guidance.effective_noise[i]):'不执行' }}</td></tr></tbody></table></div>
      <p class="note" aria-live="polite"><template v-if="!guidance.valid_execution">作者批量入口要求s≥1，当前配置被拒绝，不进入采样。左列仍展示代数混合，不能把它当作该入口的输出。</template><template v-else-if="guidance.branches===1">此入口在s=1时只算条件分支，没有执行左边的双分支混合。</template><template v-else-if="entry==='author-ddp'">作者批量入口只混合前三个噪声通道。第四个取条件值 4。<span v-if="channels===4">要让四通道算式生效，请切到教学比较。</span></template><template v-else>教学比较按选中的 {{ channels }} 个通道混合。<span v-if="channels===3">即使 s=0，第四个仍取条件值 4。</span></template> 方差输出不参与这里的噪声混合。</p>
      <div class="controls compact">
        <label :for="uid+'-images'">请求图数<select :id="uid+'-images'" v-model.number="images"><option v-for="n in [50,70,1024,50000]" :key="n" :value="n">{{ n }}</option></select></label>
        <label :for="uid+'-world'">进程数<select :id="uid+'-world'" v-model.number="world"><option v-for="n in [1,2,4]" :key="n" :value="n">{{ n }}</option></select></label>
        <label :for="uid+'-batch'">每进程批量<select :id="uid+'-batch'" v-model.number="batch"><option :value="8">8</option><option :value="16">16</option></select></label>
        <label :for="uid+'-steps'">采样更新次数<select :id="uid+'-steps'" v-model.number="steps"><option v-for="n in [50,250,1000]" :key="n" :value="n">{{ n }}</option></select></label>
      </div>
      <div v-if="guidance.valid_execution" class="stats" aria-live="polite"><div><small>补齐后的图槽 / 额外槽</small><strong>{{ fmt(guidance.actual_images,0) }} / {{ fmt(guidance.extra_images,0) }}</strong></div><div><small>网络API调用</small><strong>{{ fmt(guidance.network_calls,0) }}</strong></div><div><small>单分支样本计算量</small><strong>{{ fmt(guidance.branch_sample_evaluations,0) }}</strong></div></div>
      <p v-else class="formula" role="status">采样预算不适用：所选入口拒绝当前强度。</p>
      <p class="legend"><template v-if="guidance.valid_execution">按作者整批补齐规则计量；保留请求图数，不丢掉额外槽的计算。当前每次调用{{ guidance.branches===1?'一':'两' }}分支。</template><template v-else>拒绝不等于一次实测零成本运行；这里只记录该入口没有执行这套采样。</template>这里没有实际采样，次数也没有指定DDPM或DDIM更新方程。</p>
    </template>

    <footer><span>显示值四舍五入；宽表可横向滚动，完整精度见记录</span><button type="button" @click="reset">复位本例</button><button type="button" @click="copy">复制当前记录</button></footer>
    <p class="copy-status" role="status">{{ copied }}</p>
    <details class="raw-record"><summary>查看完整输入、结果与来源</summary><pre tabindex="0">{{ record }}</pre></details>
  </section>
</template>

<style scoped>
.dit-lab{--ink:#0863c7;--warm:#965b20;--wash:var(--vp-c-brand-soft);margin:32px 0;padding:26px;border:1px solid var(--vp-c-divider);border-top:3px solid var(--ink);border-radius:6px;background:var(--vp-c-bg-soft);color:var(--vp-c-text-1);font-family:var(--vp-font-family-base);min-width:0}
header{display:flex;align-items:baseline;justify-content:space-between;gap:16px}.eyebrow{font:600 12px/1.6 var(--vp-font-family-mono);letter-spacing:.08em;color:var(--ink)}.scope{font-size:11px;color:var(--vp-c-text-2)}.dit-lab h3{margin:12px 0 18px;font-size:23px;line-height:1.45}.dit-lab h4{margin:12px 0;font-size:13px}.dit-lab p{margin:14px 0;font-size:14px;line-height:1.9}
.controls{display:flex;flex-wrap:wrap;gap:18px 22px;margin:20px 0}.controls>label{flex:1 1 175px;min-width:0}.compact>label{flex-basis:120px}label{display:block;font-size:13px;font-weight:600}input[type=range]{display:block;width:100%;min-height:40px;margin-top:8px;accent-color:var(--ink)}select{display:block;width:100%;min-height:44px;margin-top:7px;padding:8px 24px 8px 10px;border:1px solid var(--vp-c-divider);border-radius:4px;background:var(--vp-c-bg);color:var(--vp-c-text-1);font:inherit}button{min-height:44px;padding:9px 12px;border:1px solid var(--vp-c-divider);border-radius:4px;background:var(--vp-c-bg);color:var(--vp-c-text-1);font-size:13px;cursor:pointer}button:hover{border-color:var(--ink);color:var(--ink)}:is(button,input,select,summary,pre,.scroll):focus-visible{outline:2px solid var(--ink);outline-offset:3px}.check{display:flex;align-items:center;gap:10px;min-height:44px}.check input{accent-color:var(--ink);width:18px;height:18px;flex-shrink:0}.actions,.steps{display:flex;flex-wrap:wrap;gap:8px;margin:18px 0}.steps button[aria-pressed=true]{background:var(--ink);color:var(--vp-c-bg);border-color:var(--ink)}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:18px;margin:20px 0;padding:18px 0;border-block:1px solid var(--vp-c-divider)}.stats>div{min-width:0}.stats small{display:block;color:var(--vp-c-text-2);font-size:12px}.stats strong{display:block;font:600 24px/1.6 var(--vp-font-family-mono);color:var(--ink);overflow-wrap:anywhere}.dit-lab .note{border-left:3px solid var(--ink);padding:8px 12px;background:var(--wash);font-size:13px}.dit-lab .legend{font-size:12px;color:var(--vp-c-text-2)}.formula{font:500 14px/1.9 var(--vp-font-family-mono);padding:12px;background:var(--vp-c-bg);border:1px solid var(--vp-c-divider);overflow-wrap:anywhere}
.grids{display:grid;grid-template-columns:1fr 1fr;gap:20px;margin:20px 0}.matrix{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));border-top:1px solid var(--vp-c-divider);border-left:1px solid var(--vp-c-divider);background:var(--vp-c-bg)}.matrix>span{position:relative;display:grid;place-items:center;min-height:45px;border-right:1px solid var(--vp-c-divider);border-bottom:1px solid var(--vp-c-divider);font:600 14px var(--vp-font-family-mono)}.matrix .selected{background:var(--ink);color:var(--vp-c-bg)}.matrix .wrong{box-shadow:inset 0 0 0 2px var(--warm)}.matrix i{font:700 11px var(--vp-font-family-mono);position:absolute;top:1px;right:3px}.ribbon{padding:12px 14px;background:var(--vp-c-bg);border-left:2px solid var(--ink)}.ribbon small{display:block;margin:4px 0;color:var(--vp-c-text-2);font-size:12px}.ribbon code{display:block;padding:5px 0;white-space:normal;overflow-wrap:anywhere;font:13px/1.9 var(--vp-font-family-mono);color:var(--vp-c-text-1);background:none}
.scroll{max-width:100%;overflow:auto;margin:18px 0}.scroll table{display:table;width:100%;margin:0;white-space:nowrap;font-size:calc(var(--ev-table-unit) * 12);border-collapse:collapse}.scroll th,.scroll td{padding:11px 12px;border:1px solid var(--vp-c-divider)}.scroll th{background:var(--vp-c-bg-soft)}.scroll td{background:var(--vp-c-bg)}.scroll .result{font-weight:600;color:var(--ink)}.scroll .zero{color:var(--vp-c-text-2)}.scroll .active th{color:var(--ink);box-shadow:inset 3px 0 var(--ink)}.scroll .fourth th{color:var(--warm)}.scroll .budget-table{table-layout:fixed}.budget-table th{white-space:normal;width:65%;overflow-wrap:anywhere}.weights td{min-width:82px;text-align:center}.weight{position:relative;min-height:30px;display:grid;place-items:center}.weight>span{position:absolute;inset:0 auto 0 0;background:var(--wash);border-bottom:2px solid var(--ink)}.weight b{position:relative;font:600 calc(var(--ev-table-unit) * 13) var(--vp-font-family-mono)}
.attention-map{display:block;width:100%;max-height:250px;background:var(--vp-c-bg);border:1px solid var(--vp-c-divider);margin:18px 0}.attention-edge,.self-loop{stroke:var(--ink)}.self-loop{fill:none}.node{fill:var(--vp-c-bg);stroke:var(--vp-c-divider);stroke-width:2}.query-node{fill:var(--ink)}.node-label{fill:var(--vp-c-text-1)}.query-label{fill:var(--vp-c-bg)}.attention-map text{font:600 20px var(--vp-font-family-mono)}.attention-map .slot-label{fill:var(--vp-c-text-2);font-size:17px}
.flow{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin:22px 0}.flow>div{min-width:0;padding:12px;border-left:2px solid var(--ink);background:var(--vp-c-bg)}.flow small{font-size:12px;color:var(--vp-c-text-2)}.flow b{display:block;font:600 20px/1.8 var(--vp-font-family-mono);overflow-wrap:anywhere}.compare-bars{display:grid;grid-template-columns:1fr 1fr;gap:24px;margin:24px 0}.compare-bars>div{min-width:0}.compare-bars small{font:12px var(--vp-font-family-mono);display:block;margin:14px 0 7px}.bar-track{display:block;width:100%;height:12px;background:var(--vp-c-bg)}.bar-track>span{display:block;height:100%}.base-bar{background:var(--vp-c-divider)}.chosen-bar{background:var(--ink)}
footer{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-top:24px;padding-top:18px;border-top:1px solid var(--vp-c-divider);font-size:12px;color:var(--vp-c-text-2)}footer>span{flex:1 1 180px}.dit-lab .copy-status{font-size:12px}details{margin-top:12px;font-size:13px}summary{padding:10px 0;min-height:44px;cursor:pointer}.raw-record pre{max-height:280px;overflow:auto;white-space:pre;padding:14px;border:1px solid var(--vp-c-divider);background:var(--vp-c-bg);font:12px/1.7 var(--vp-font-family-mono)}.dark .dit-lab{--ink:#70b7ff;--warm:#e4b377}
@media(max-width:640px){.dit-lab{padding:18px 12px}.dit-lab h3{font-size:20px}.controls>label{flex-basis:100%}.scope{max-width:120px;text-align:right}.stats{grid-template-columns:1fr}.grids{gap:12px}.matrix>span{font-size:12px;min-height:38px}.matrix i{font-size:9px;right:2px}.flow{grid-template-columns:1fr 1fr}.compare-bars{grid-template-columns:1fr;gap:14px}.attention-map{max-height:240px}}
</style>
