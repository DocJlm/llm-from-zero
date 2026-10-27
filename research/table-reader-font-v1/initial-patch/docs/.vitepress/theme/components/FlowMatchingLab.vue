<script setup>
import { computed, ref, useId, watch } from 'vue'
import saved from '../data/flow-examples.json'
import { pathExample, conditionalAverage, parameterization, couplingExample, solverBudget, denominatorExample, plotProjection, teachingRecord } from '../utils/flow.mjs'

const props = defineProps({ mode: { type: String, default: 'path' } }), uid = useId()
const titles = {
  path: ['01 / 时钟', '位置相同，速度为什么变了'],
  average: ['02 / 标签', '同一位置的两种答案，怎样取平均'],
  convert: ['03 / 输出', '预测误差怎样变成速度误差'],
  coupling: ['04 / 配对', '线段都很直，终点却可能配错'],
  solver: ['05 / 求解', '把同一个场走准，还差哪种误差'],
  denominator: ['06 / 分母', '分给几张卡，题目都应保持相同']
}
const mode = computed(() => Object.hasOwn(titles, props.mode) ? props.mode : 'path'), title = computed(() => titles[mode.value])
const fmt = (x, digits = 5) => x === null ? '未定义' : x !== 0 && Math.abs(x) < 1e-4 ? x.toExponential(3) : (Number(x.toFixed(digits)) || 0).toLocaleString('zh-CN', { maximumFractionDigits: digits })
const vec = a => '(' + a.map(v => fmt(v, 4)).join(', ') + ')'
const path = ref('linear'), clock = ref('forward'), s = ref(.25), h = ref(.1)
const pathInput = computed(() => ({ path: path.value, clock: clock.value, s: s.value, h: h.value }))
const motion = computed(() => pathExample(pathInput.value))
const motionPlot = computed(() => plotProjection([motion.value.path_points], [motion.value.euler_next, motion.value.exact_next]))
const p = ref(.75), prediction = ref(0)
const averageInput = computed(() => ({ p: p.value, prediction: prediction.value }))
const average = computed(() => conditionalAverage(averageInput.value))
const convertPath = ref('linear'), time = ref(.25), output = ref('noise'), residual = ref(.5)
const convertInput = computed(() => ({ path: convertPath.value, t: time.value, output: output.value, residual: residual.value }))
const converted = computed(() => parameterization(convertInput.value))
const kind = ref('fixed'), pairTime = ref(.5), teacherBias = ref(.5)
const couplingInput = computed(() => ({ kind: kind.value, t: pairTime.value, bias: teacherBias.value }))
const pairs = computed(() => couplingExample(couplingInput.value))
const pairPaths = computed(() => pairs.value.source.map((point, i) => [point, pairs.value.paired_target[pairs.value.permutation[i]]]))
const pairPlot = computed(() => plotProjection(pairPaths.value, pairs.value.desired_target))
const nfe = ref(16), bias = ref(0), selectedMethod = ref('euler')
const solverInput = computed(() => ({ nfe: nfe.value, bias: bias.value }))
const solved = computed(() => solverBudget(solverInput.value)), selected = computed(() => solved.value.rows.find(r => r.method === selectedMethod.value))
const solverPaths = computed(() => [selected.value.exact_paths.map(r => r.original), selected.value.exact_paths.map(r => r.used), selected.value.trace.map(r => r.point)])
const solverPlot = computed(() => plotProjection(solverPaths.value))
const world = ref(4), valid = ref(53), micro = ref(8), returned = ref(24), success = ref(20)
watch(returned, v => { success.value = Math.min(success.value, v) }, { flush: 'sync' })
const denominatorInput = computed(() => ({ world: world.value, valid: valid.value, micro: micro.value, returned: returned.value, success: success.value }))
const audit = computed(() => denominatorExample(denominatorInput.value))
const record = computed(() => {
  const selectedInput = { path: pathInput, average: averageInput, convert: convertInput, coupling: couplingInput, solver: solverInput, denominator: denominatorInput }[mode.value].value
  const result = { path: motion, average, convert: converted, coupling: pairs, solver: solved, denominator: audit }[mode.value].value
  const input = mode.value === 'solver' ? { ...selectedInput, displayed_method: selectedMethod.value } : selectedInput
  return teachingRecord(mode.value, input, result, saved.sources)
})
function reset() {
  if (mode.value === 'path') { path.value = 'linear'; clock.value = 'forward'; s.value = .25; h.value = .1 }
  else if (mode.value === 'average') { p.value = .75; prediction.value = 0 }
  else if (mode.value === 'convert') { convertPath.value = 'linear'; time.value = .25; output.value = 'noise'; residual.value = .5 }
  else if (mode.value === 'coupling') { kind.value = 'fixed'; pairTime.value = .5; teacherBias.value = .5 }
  else if (mode.value === 'solver') { nfe.value = 16; bias.value = 0; selectedMethod.value = 'euler' }
  else { world.value = 4; valid.value = 53; micro.value = 8; returned.value = 24; success.value = 20 }
}
const copied = ref('')
watch(record, () => { copied.value = '' })
async function copy() {
  const snapshot = record.value
  try { await navigator.clipboard.writeText(snapshot); copied.value = snapshot === record.value ? '已复制当前记录' : '已复制点击时的记录，输入已改变' }
  catch { copied.value = '请展开下方完整记录，手动复制' }
}
</script>

<template>
  <section class="flow-lab" :data-flow-mode="mode" :aria-labelledby="uid+'-title'">
    <header><span class="eyebrow">{{ title[0] }}</span><span class="scope">解析算例 · 无模型运行</span></header>
    <h3 :id="uid+'-title'">{{ title[1] }}</h3>

    <template v-if="mode==='path'">
      <p>固定四坐标端点 (2,−1,0,3) 与 (0,3,2,−1)。滑动读者时钟 s，观察它对应的路径时间 t；速度须乘 dt/ds。</p>
      <div class="controls">
        <label :for="uid+'-path'">条件路径<select :id="uid+'-path'" v-model="path"><option value="linear">线性系数</option><option value="cosine">正弦 / 余弦系数</option></select></label>
        <label :for="uid+'-clock'">时钟关系<select :id="uid+'-clock'" v-model="clock"><option value="forward">t = s</option><option value="reverse">t = 1 − s</option><option value="square">t = s²</option></select></label>
        <label :for="uid+'-s'">读者时钟 s = {{ fmt(s,2) }}<input :id="uid+'-s'" v-model.number="s" type="range" min="0" max="1" step="0.01"></label>
        <label :for="uid+'-h'">请求步长 Δs = {{ fmt(h,2) }}<input :id="uid+'-h'" v-model.number="h" type="range" min="0" max="0.25" step="0.01"></label>
      </div>
      <svg class="diagram" viewBox="0 0 510 260" role="img" :aria-label="'第一、二坐标投影，当前位置'+vec(motion.current.slice(0,2))+'，Euler下一点'+vec(motion.euler_next.slice(0,2))">
        <path class="axes" d="M52 30 V218 H470" />
        <polyline class="reference-line" :points="motionPlot.polylines[0]" />
        <line class="step-line" :x1="motionPlot.project(motion.current)[0]" :y1="motionPlot.project(motion.current)[1]" :x2="motionPlot.project(motion.euler_next)[0]" :y2="motionPlot.project(motion.euler_next)[1]" />
        <circle class="exact-point" :cx="motionPlot.project(motion.exact_next)[0]" :cy="motionPlot.project(motion.exact_next)[1]" r="9" />
        <circle class="step-point" :cx="motionPlot.project(motion.euler_next)[0]" :cy="motionPlot.project(motion.euler_next)[1]" r="5" />
        <circle class="current-point" :cx="motionPlot.project(motion.current)[0]" :cy="motionPlot.project(motion.current)[1]" r="5" />
        <text x="52" y="245">{{ fmt(motionPlot.bounds.xmin,1) }}</text><text x="458" y="245" text-anchor="end">{{ fmt(motionPlot.bounds.xmax,1) }}</text>
        <text x="8" y="30">x₂</text><text x="475" y="221">x₁</text>
      </svg>
      <p class="legend">灰虚线：给定端点的路径；实心点：当前位置；橙色点：一步Euler；空心圈：直接代入下一时刻。坐标范围随输入变化，图只投影前两维。</p>
      <div class="stats" aria-live="polite"><div><small>路径时间 t / dt/ds</small><strong>{{ fmt(motion.t) }} / {{ fmt(motion.dt_ds) }}</strong></div><div><small>实际步长 Δs</small><strong>{{ fmt(motion.actual_h) }}</strong></div><div><small>四维局部误差 L2</small><strong>{{ fmt(motion.local_error) }}</strong></div></div>
      <div class="scroll" tabindex="0" role="region" aria-label="四坐标路径数值表"><table><thead><tr><th>坐标</th><th>当前位置</th><th>对s的速度</th><th>Euler下一点</th><th>准确下一点</th></tr></thead><tbody><tr v-for="i in 4" :key="i"><th>{{ i }}</th><td>{{ fmt(motion.current[i-1]) }}</td><td>{{ fmt(motion.clock_velocity[i-1]) }}</td><td>{{ fmt(motion.euler_next[i-1]) }}</td><td>{{ fmt(motion.exact_next[i-1]) }}</td></tr></tbody></table></div>
      <p class="note">接近s=1时，实际步长取请求值与剩余时间的较小者；到终点时不再前进。这是已知端点的条件路径，没有使用训练网络预测未知终点。</p>
    </template>

    <template v-else-if="mode==='average'">
      <p>两种端点配对在同一输入 x=0、t=1/2 相遇，速度标签分别是−2与+2。这里指定该输入处的条件概率，研究一次平方误差回归。</p>
      <div class="controls">
        <label :for="uid+'-p'">标签+2的概率 p = {{ fmt(p,2) }}<input :id="uid+'-p'" v-model.number="p" type="range" min="0" max="1" step="0.05"></label>
        <label :for="uid+'-prediction'">当前预测 a = {{ fmt(prediction,2) }}<input :id="uid+'-prediction'" v-model.number="prediction" type="range" min="-4" max="4" step="0.1"></label>
      </div>
      <div class="probabilities"><div><span>标签 −2</span><b>{{ fmt((1-p)*100,0) }}%</b><i :style="{width:(1-p)*100+'%'}" /></div><div><span>标签 +2</span><b>{{ fmt(p*100,0) }}%</b><i :style="{width:p*100+'%'}" /></div></div>
      <button type="button" @click="prediction=average.conditional_mean">把预测改为条件平均</button>
      <div class="stats" aria-live="polite"><div><small>最优预测 4p−2</small><strong>{{ fmt(average.conditional_mean) }}</strong></div><div><small>不可消除的标签方差</small><strong>{{ fmt(average.irreducible_loss) }}</strong></div><div><small>当前期望损失</small><strong>{{ fmt(average.expected_loss) }}</strong></div></div>
      <div class="loss-track" role="img" :aria-label="'期望损失由标签方差'+fmt(average.irreducible_loss)+'与额外误差'+fmt(average.excess_loss)+'相加'">
        <span class="irreducible" :style="{width:average.irreducible_loss/36*100+'%'}" /><span class="excess" :style="{width:average.excess_loss/36*100+'%'}" />
      </div>
      <p class="legend">共同刻度0—36；绿色段是标签方差，橙色段是预测偏离条件平均增加的损失。</p>
      <p class="formula">{{ fmt(average.expected_loss) }} = {{ fmt(average.irreducible_loss) }} + {{ fmt(average.excess_loss) }}</p>
      <p class="note">最优预测不必等于任意一张卡的标签。p不为0或1时，最小损失仍为正；这一个输入处的回归例子不构成完整分布路径的证明。</p>
    </template>

    <template v-else-if="mode==='convert'">
      <p>固定源噪声−1与数据3。给原生输出加一个可控误差，再用相应路径的公式转成速度；观察同样大小的误差在不同时刻怎样被放大。</p>
      <div class="controls">
        <label :for="uid+'-convert-path'">转换所用路径<select :id="uid+'-convert-path'" v-model="convertPath"><option value="linear">线性</option><option value="cosine">正弦 / 余弦</option></select></label>
        <label :for="uid+'-output'">原生预测对象<select :id="uid+'-output'" v-model="output"><option value="noise">噪声端点</option><option value="data">数据端点</option><option value="velocity">速度</option></select></label>
        <label :for="uid+'-time'">时间 t = {{ fmt(time,2) }}<input :id="uid+'-time'" v-model.number="time" type="range" min="0" max="1" step="0.01"></label>
        <label :for="uid+'-residual'">原生输出误差 = {{ fmt(residual,2) }}<input :id="uid+'-residual'" v-model.number="residual" type="range" min="-1" max="1" step="0.05"></label>
      </div>
      <div class="flow-strip"><div><small>中间位置 x</small><b>{{ fmt(converted.x) }}</b></div><div><small>正确速度</small><b>{{ fmt(converted.true_velocity) }}</b></div><div><small>原生预测</small><b>{{ fmt(converted.native_prediction) }}</b></div><div><small>转换后的速度</small><b>{{ fmt(converted.converted_velocity) }}</b></div></div>
      <p v-if="!converted.valid" class="note" role="status">{{ converted.reason }}。保持“未定义”，不人为加入一个小分母；即使原生误差为0，也不能把0/0当成有效转换。</p>
      <template v-else>
        <div class="stats" aria-live="polite"><div><small>原生平方误差</small><strong>{{ fmt(converted.native_squared_error) }}</strong></div><div><small>所需平方误差权重</small><strong>{{ fmt(converted.squared_error_weight) }}</strong></div><div><small>速度平方误差</small><strong>{{ fmt(converted.velocity_squared_error) }}</strong></div></div>
        <p class="formula">{{ fmt(converted.native_squared_error) }} × {{ fmt(converted.squared_error_weight) }} = {{ fmt(converted.weighted_native_error) }}</p>
      </template>
      <p class="legend">alpha={{ fmt(converted.alpha) }}，sigma={{ fmt(converted.sigma) }}，alpha导数={{ fmt(converted.da) }}，sigma导数={{ fmt(converted.ds) }}。这里采用已知端点标签；实际模型输出须按自己的训练目标解释。</p>
    </template>

    <template v-else-if="mode==='coupling'">
      <p>四个源点位于(±1,±1)，期望目标将它们全部右移3。比较固定倒序配对、这四点内的最小成本配对与一个有偏教师给定的终点。</p>
      <div class="controls">
        <label :for="uid+'-pairing'">端点怎样配对<select :id="uid+'-pairing'" v-model="kind"><option value="fixed">固定倒序：4、3、2、1</option><option value="optimal">四点批内最小平方成本</option><option value="teacher">给定教师：每点右移3+b</option></select></label>
        <label :for="uid+'-pair-time'">条件线段时间 t = {{ fmt(pairTime,2) }}<input :id="uid+'-pair-time'" v-model.number="pairTime" type="range" min="0" max="1" step="0.05"></label>
        <label :for="uid+'-teacher-bias'">给定教师偏差 b = {{ fmt(teacherBias,2) }}<input :id="uid+'-teacher-bias'" v-model.number="teacherBias" :disabled="kind!=='teacher'" type="range" min="-0.5" max="0.5" step="0.05"></label>
      </div>
      <svg class="diagram" viewBox="0 0 510 260" role="img" :aria-label="'四对条件直线，端点顺序'+pairs.permutation.map(i=>i+1).join('、')+'，总成本'+fmt(pairs.total_squared_cost)">
        <path class="axes" d="M52 30 V218 H470" />
        <polyline v-for="(line,i) in pairPlot.polylines" :key="i" class="reference-line" :points="line" />
        <rect v-for="(point,i) in pairs.desired_target" :key="'desired'+i" class="desired-point" :x="pairPlot.project(point)[0]-8" :y="pairPlot.project(point)[1]-8" width="16" height="16" />
        <g v-for="(point,i) in pairs.source" :key="'source'+i"><circle class="source-point" :cx="pairPlot.project(point)[0]" :cy="pairPlot.project(point)[1]" r="6" /><text :x="pairPlot.project(point)[0]-10" :y="pairPlot.project(point)[1]-14">{{ i+1 }}</text></g>
        <circle v-for="(point,i) in pairs.current" :key="'current'+i" class="current-point" :cx="pairPlot.project(point)[0]" :cy="pairPlot.project(point)[1]" r="5" />
        <circle v-for="(point,i) in pairs.paired_target" :key="'target'+i" class="step-point" :cx="pairPlot.project(point)[0]" :cy="pairPlot.project(point)[1]" r="4" />
        <text x="52" y="245">{{ fmt(pairPlot.bounds.xmin,1) }}</text><text x="458" y="245" text-anchor="end">{{ fmt(pairPlot.bounds.xmax,1) }}</text><text x="8" y="30">x₂</text><text x="475" y="221">x₁</text>
      </svg>
      <p class="legend">带编号空心点：源；方框：期望目标；橙点：本次配对终点；绿色实心点：中间位置。线段可能重合。这里画的是给定配对，不是学习后的边缘ODE。</p>
      <div class="stats" aria-live="polite"><div><small>四对总平方成本</small><strong>{{ fmt(pairs.total_squared_cost) }}</strong></div><div><small>对期望目标的最小批内成本</small><strong>{{ fmt(pairs.desired_batch_optimal_cost) }}</strong></div><div><small>终点均值对期望的偏移</small><strong>{{ fmt(pairs.endpoint_mean_error) }}</strong></div></div>
      <p class="note">三种设置的条件线段加速度都为0。直线不保证配对成本最低；若教师终点有偏，沿它画得再直也仍有偏。四点枚举24种排列，不声称求出了连续总体的全局OT。</p>
    </template>

    <template v-else-if="mode==='solver'">
      <p>准确高斯场的起点是(1,1)，真终点是(3,0)。可给第一坐标速度加常数b；三个求解器各用相同NFE，比较数值误差与场偏差。</p>
      <div class="controls">
        <label :for="uid+'-nfe'">每种方法的NFE<select :id="uid+'-nfe'" v-model.number="nfe"><option v-for="n in [4,8,16,32,64,128]" :key="n" :value="n">{{ n }}</option></select></label>
        <label :for="uid+'-bias'">第一坐标速度偏差 b = {{ fmt(bias,2) }}<input :id="uid+'-bias'" v-model.number="bias" type="range" min="-0.5" max="0.5" step="0.05"></label>
        <label :for="uid+'-method'">图中观察的方法<select :id="uid+'-method'" v-model="selectedMethod"><option value="euler">Euler</option><option value="midpoint">显式中点</option><option value="rk4">RK4 · 3/8规则</option></select></label>
      </div>
      <svg class="diagram" viewBox="0 0 510 260" role="img" :aria-label="'高斯轨迹；'+selectedMethod+'终点'+vec(selected.endpoint)+'，同场误差'+fmt(selected.solver_error)+'，总误差'+fmt(selected.total_error)">
        <path class="axes" d="M52 30 V218 H470" />
        <polyline class="reference-line" :points="solverPlot.polylines[0]" /><polyline class="exact-line" :points="solverPlot.polylines[1]" /><polyline class="step-line" :points="solverPlot.polylines[2]" />
        <circle class="exact-point" :cx="solverPlot.project(selected.true_endpoint)[0]" :cy="solverPlot.project(selected.true_endpoint)[1]" r="8" />
        <circle class="current-point" :cx="solverPlot.project(selected.used_field_exact_endpoint)[0]" :cy="solverPlot.project(selected.used_field_exact_endpoint)[1]" r="5" />
        <circle class="step-point" :cx="solverPlot.project(selected.endpoint)[0]" :cy="solverPlot.project(selected.endpoint)[1]" r="4" />
        <text x="52" y="245">{{ fmt(solverPlot.bounds.xmin,1) }}</text><text x="458" y="245" text-anchor="end">{{ fmt(solverPlot.bounds.xmax,1) }}</text><text x="8" y="30">x₂</text><text x="475" y="221">x₁</text>
      </svg>
      <p class="legend">灰虚线 / 空心圈：无偏准确场；绿线 / 实心点：加入b后的准确场；橙线 / 小点：数值轨迹。b=0时两条准确轨迹重合。坐标范围会随输入变化。</p>
      <div class="scroll" tabindex="0" role="region" aria-label="相同NFE求解器误差表"><table><thead><tr><th>方法</th><th>步数</th><th>实际NFE</th><th>对加偏场误差</th><th>对原真值总误差</th></tr></thead><tbody><tr v-for="r in solved.rows" :key="r.method" :class="{active:r.method===selectedMethod}"><th>{{ r.method }}</th><td>{{ r.steps }}</td><td>{{ r.nfe }}</td><td>{{ fmt(r.solver_error) }}</td><td>{{ fmt(r.total_error) }}</td></tr></tbody></table></div>
      <div class="stats" aria-live="polite"><div><small>三方法合计场调用</small><strong>{{ solved.total_field_calls }}</strong></div><div><small>给定场偏差造成的终点误差</small><strong>{{ fmt(selected.field_error) }}</strong></div></div>
      <p class="note">这是解析速度的计算，b是人为偏差，不是训练曲线。增加求解预算不会自动消除场偏差；完整记录中的误差向量可以相加，L2长度一般不能相加。</p>
    </template>

    <template v-else>
      <p>给定标量预测θ=1，标签 yᵢ=i mod 3−1，权重wᵢ交替为1、4。第i条有效记录循环分到i mod W号rank，比较全批梯度与按W/B缩放后的平均。</p>
      <div class="controls">
        <label :for="uid+'-world'">rank数 W<select :id="uid+'-world'" v-model.number="world"><option v-for="n in [1,2,4,8]" :key="n" :value="n">{{ n }}</option></select></label>
        <label :for="uid+'-micro'">每rank微批容量<select :id="uid+'-micro'" v-model.number="micro"><option v-for="n in [4,8,16]" :key="n" :value="n">{{ n }}</option></select></label>
        <label :for="uid+'-valid'">全局有效样本 B = {{ valid }}<input :id="uid+'-valid'" v-model.number="valid" type="range" min="1" max="64" step="1"></label>
      </div>
      <div class="ranks"><div v-for="r in audit.ranks" :key="r.rank"><small>rank {{ r.rank }} · {{ r.count }}条</small><b>{{ fmt(r.scaled_local_gradient,4) }}</b><span>已乘 W/B 的梯度</span></div></div>
      <div class="stats" aria-live="polite"><div><small>全批平均梯度</small><strong>{{ fmt(audit.global_gradient) }}</strong></div><div><small>rank梯度再平均</small><strong>{{ fmt(audit.averaged_rank_gradient) }}</strong></div><div><small>误用权重和作分母</small><strong>{{ fmt(audit.incorrectly_weight_normalized_gradient) }}</strong></div></div>
      <p class="formula">{{ world }} rank × {{ micro }} 容量 × {{ audit.accumulation }} 累积轮 = {{ audit.slots }}槽；{{ audit.masked_slots }}槽不计入有效分母{{ valid }}。</p>
      <p class="note">这里用算术模拟rank平均，没有运行DDP。空rank仍参与平均，贡献为0；把分母换成权重和会改变目标，而不是修复尾批。</p>
      <h4>生成评测：计划32个槽，失败留在哪里</h4>
      <div class="controls">
        <label :for="uid+'-returned'">返回有效输出 = {{ returned }}<input :id="uid+'-returned'" v-model.number="returned" type="range" min="0" max="32" step="1"></label>
        <label :for="uid+'-success'">其中满足条件 = {{ success }}<input :id="uid+'-success'" v-model.number="success" :disabled="returned===0" type="range" min="0" :max="returned" step="1"></label>
      </div>
      <div class="stats" aria-live="polite"><div><small>计划槽中的成功率</small><strong>{{ fmt(100*audit.planned_success_rate,2) }}%</strong></div><div><small>有效返回中的成功率</small><strong>{{ audit.returned_success_rate===null?'未定义':fmt(100*audit.returned_success_rate,2)+'%' }}</strong></div><div><small>失败或缺失槽</small><strong>{{ audit.failed_or_missing }}</strong></div></div>
      <p class="legend">改变“返回有效输出”时，成功数最多保持到新的有效数；这是题目计数，不是模型成绩。全部失败时有效子集比例未定义，计划成功率仍为0%。</p>
    </template>

    <footer><span>显示值经过舍入；宽表可横向滚动，完整精度见记录</span><button type="button" @click="reset">复位本例</button><button type="button" @click="copy">复制当前记录</button></footer>
    <p class="copy-status" role="status">{{ copied }}</p>
    <details class="raw-record"><summary>查看完整输入、结果与来源</summary><pre tabindex="0">{{ record }}</pre></details>
  </section>
</template>

<style scoped>
.flow-lab{--ink:#06736a;--warm:#9b521c;--wash:var(--vp-c-brand-soft);margin:32px 0;padding:26px;border:1px solid var(--vp-c-divider);border-top:3px solid var(--ink);border-radius:6px;background:var(--vp-c-bg-soft);color:var(--vp-c-text-1);min-width:0;font-family:var(--vp-font-family-base)}
header{display:flex;align-items:baseline;justify-content:space-between;gap:16px}.eyebrow{font:600 12px/1.6 var(--vp-font-family-mono);letter-spacing:.08em;color:var(--ink)}.scope{font-size:11px;color:var(--vp-c-text-2)}.flow-lab h3{margin:12px 0 18px;font-size:23px;line-height:1.45}.flow-lab h4{margin:26px 0 12px;font-size:17px}.flow-lab p{margin:14px 0;font-size:14px;line-height:1.9}
.controls{display:flex;flex-wrap:wrap;gap:18px 22px;margin:20px 0}.controls>label{flex:1 1 175px;min-width:0}label{display:block;font-size:13px;font-weight:600}input[type=range]{display:block;width:100%;min-height:40px;margin-top:8px;accent-color:var(--ink)}select{display:block;width:100%;min-height:44px;margin-top:7px;padding:8px 24px 8px 10px;border:1px solid var(--vp-c-divider);border-radius:4px;background:var(--vp-c-bg);color:var(--vp-c-text-1);font:inherit}button{min-height:44px;padding:9px 12px;border:1px solid var(--vp-c-divider);border-radius:4px;background:var(--vp-c-bg);color:var(--vp-c-text-1);font-size:13px;cursor:pointer}button:hover{border-color:var(--ink);color:var(--ink)}:is(button,input,select,summary,pre,.scroll):focus-visible{outline:2px solid var(--ink);outline-offset:3px}input:disabled{opacity:.5}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(145px,1fr));gap:18px;margin:20px 0;padding:18px 0;border-block:1px solid var(--vp-c-divider)}.stats>div{min-width:0}.stats small{display:block;color:var(--vp-c-text-2);font-size:12px}.stats strong{display:block;font:600 23px/1.6 var(--vp-font-family-mono);color:var(--ink);overflow-wrap:anywhere}.flow-lab .note{border-left:3px solid var(--ink);padding:8px 12px;background:var(--wash);font-size:13px}.flow-lab .legend{font-size:12px;color:var(--vp-c-text-2)}.formula{font:500 14px/1.9 var(--vp-font-family-mono);padding:12px;background:var(--vp-c-bg);border:1px solid var(--vp-c-divider);overflow-wrap:anywhere}
.diagram{display:block;width:100%;background:var(--vp-c-bg);border:1px solid var(--vp-c-divider);margin:20px 0}.diagram text{fill:var(--vp-c-text-2);font:14px var(--vp-font-family-mono)}.axes{fill:none;stroke:var(--vp-c-divider)}.reference-line{fill:none;stroke:var(--vp-c-text-2);stroke-width:2;stroke-dasharray:6 5}.exact-line{fill:none;stroke:var(--ink);stroke-width:3}.step-line{fill:none;stroke:var(--warm);stroke-width:2.5}.current-point{fill:var(--ink);stroke:var(--vp-c-bg);stroke-width:1}.source-point,.exact-point{fill:var(--vp-c-bg);stroke:var(--ink);stroke-width:2}.step-point{fill:var(--warm);stroke:var(--vp-c-bg);stroke-width:1}.desired-point{fill:none;stroke:var(--ink);stroke-width:2}
.probabilities{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin:20px 0}.probabilities>div{position:relative;display:flex;justify-content:space-between;min-height:56px;padding:12px 0;font:14px var(--vp-font-family-mono)}.probabilities i{position:absolute;left:0;bottom:4px;height:7px;background:var(--ink)}.loss-track{display:flex;width:100%;height:20px;background:var(--vp-c-bg);border:1px solid var(--vp-c-divider)}.irreducible{background:var(--ink)}.excess{background:var(--warm)}.flow-strip{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin:22px 0}.flow-strip>div,.ranks>div{min-width:0;padding:12px;border-left:2px solid var(--ink);background:var(--vp-c-bg)}.flow-strip small,.ranks small{font-size:12px;color:var(--vp-c-text-2)}.flow-strip b,.ranks b{display:block;font:600 19px/1.8 var(--vp-font-family-mono);overflow-wrap:anywhere}.ranks{display:grid;grid-template-columns:repeat(auto-fit,minmax(125px,1fr));gap:12px;margin:18px 0}.ranks span{font-size:11px;color:var(--vp-c-text-2)}
.scroll{max-width:100%;overflow:auto;margin:18px 0}.scroll table{display:table;width:100%;margin:0;white-space:nowrap;font-size:calc(var(--ev-table-unit) * 12);border-collapse:collapse}.scroll th,.scroll td{padding:11px 12px;border:1px solid var(--vp-c-divider)}.scroll th{background:var(--vp-c-bg-soft)}.scroll td{background:var(--vp-c-bg);font-family:var(--vp-font-family-mono)}.scroll .active th{color:var(--ink);box-shadow:inset 3px 0 var(--ink)}
footer{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-top:24px;padding-top:18px;border-top:1px solid var(--vp-c-divider);font-size:12px;color:var(--vp-c-text-2)}footer>span{flex:1 1 180px}.flow-lab .copy-status{font-size:12px}details{margin-top:12px;font-size:13px}summary{padding:10px 0;min-height:44px;cursor:pointer}.raw-record pre{max-height:280px;overflow:auto;white-space:pre;padding:14px;border:1px solid var(--vp-c-divider);background:var(--vp-c-bg);font:12px/1.7 var(--vp-font-family-mono)}.dark .flow-lab{--ink:#70d5be;--warm:#edbc88}
@media(max-width:640px){.flow-lab{padding:18px 12px}.flow-lab h3{font-size:20px}.controls>label{flex-basis:100%}.scope{max-width:120px;text-align:right}.stats{grid-template-columns:1fr}.flow-strip{grid-template-columns:1fr 1fr}.ranks{grid-template-columns:1fr 1fr}.diagram text{font-size:24px}}
</style>
