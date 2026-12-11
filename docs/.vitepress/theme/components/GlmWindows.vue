<script setup>
import { computed, ref } from 'vue'
import records from '../data/glm-windows.json'

const props = defineProps({ mode: { type: String, required: true } })
const title = { leak: '看未来的信号从哪一层回来', step: '对照三种词嵌入更新', cache: '逐步数已经写入缓存的位置' }
const tracks = ['原条件', '只缩梯度', '只缩学习率']
const seed = ref(17)
const selected = ref(0)
const broken = ref(1)
const metric = ref(2)
const choice = ref(0)
const now = ref(2)
const trace = computed(() => records.traces[seed.value])
const values = computed(() => props.mode === 'leak'
  ? trace.value.leak.map(x => broken.value ? x : 0)
  : trace.value.tracks.map(series => series[selected.value][metric.value]))
const axis = computed(() => props.mode === 'leak'
  ? Math.max(...trace.value.leak)
  : Math.max(...values.value))
const config = [[8, 2], [8, 4], [32, 2], [32, 4]]
const n = computed(() => config[choice.value][0])
const groups = computed(() => config[choice.value][1])
const tokens = computed(() => records.tokens[choice.value])
const cached = computed(() => n.value + now.value)
const fraction = computed(() => values.value.slice(1).map(x => (100*x/values.value[0]).toFixed(2)))
</script>

<template>
  <section class="window-lab" :data-walk="mode" :aria-label="title[mode]">
    <template v-if="mode !== 'cache'">
      <div class="controls">
        <label>初始化种子
          <select v-model.number="seed"><option v-for="id in [17,29,43]" :key="id" :value="id">{{ id }}</option></select>
        </label>
        <label v-if="mode === 'leak'">上下文 A 能读谁
          <select v-model.number="broken">
            <option value="0">只读 A</option>
            <option value="1">误读 A 和 B</option>
          </select>
        </label>
        <template v-else>
          <label>第几次更新
            <select v-model.number="selected">
              <option v-for="(pair,j) in records.counts" :key="j" :value="j">{{ j+1 }}（{{ pair[0]+pair[1] }} 个目标）</option>
            </select>
          </label>
          <label>对比哪一个量
            <select v-model.number="metric">
              <option value="0">裁剪前的梯度范数</option>
              <option value="1">裁剪后的梯度范数</option>
              <option value="2">参数改变量的范数</option>
              <option value="3">全局裁剪系数</option>
            </select>
          </label>
        </template>
      </div>
      <div aria-live="polite">
        <div class="legend" v-if="mode === 'leak'">第 47 号输入从 138 换成 139，观察第 46 号位置的最大绝对差。</div>
        <div class="legend" v-else>每行显示同一个量，以当前最大值为满格。</div>
        <div v-for="(v,i) in values" :key="i" class="reading" :class="{accent: mode === 'leak' ? broken && i > 0 : i === 1}">
          <div class="line">
            <span>{{ mode === 'leak' ? '第 '+(i+1)+' 层' : tracks[i] }}</span>
            <strong>{{ v.toFixed(8) }}</strong>
          </div>
          <div class="meter" aria-hidden="true"><i :style="{width:100*v/axis+'%'}"></i></div>
        </div>
        <p v-if="mode === 'leak'" class="note">{{ broken ? '第一层的当前位置没变，第二层开始有差异。再切到只读 A，看看这条路径还在不在。' : '四层的差都为零。即使换了后面的输入，第 46 号位置也读不到它。' }}</p>
        <p v-else class="note">把原条件记作 100%，只缩梯度为 <b>{{ fraction[0] }}%</b>，只缩输入学习率为 <b>{{ fraction[1] }}%</b>。{{ selected === 0 ? '这一步三组从相同的权重出发。' : '这一步三组读同一批输入，起点已由前面的更新各自改变。' }}</p>
      </div>
    </template>
    <template v-else>
      <div class="controls">
        <label>提示与分组
          <select v-model.number="choice">
            <option v-for="([size,g],i) in config" :key="i" :value="i">{{ size }} 个输入 · {{ g }} 组</option>
          </select>
        </label>
        <label>刚生成第几个符号
          <select v-model.number="now">
            <option v-for="j in 3" :key="j" :value="j-1">第 {{ j }} 个</option>
          </select>
        </label>
      </div>
      <div aria-live="polite">
        <div class="legend">提示已经处理完。看新生成的符号中，哪些又被送回了模型。</div>
        <div class="strip">
          <div v-for="(id,j) in tokens" :key="j" :class="{past:j<now, last:j===now}">
            <span>第 {{ j+1 }} 个</span><strong>{{ j <= now ? id : '—' }}</strong>
            <span>{{ j < now ? '已回送' : j === now ? '刚选出' : '待生成' }}</span>
          </div>
        </div>
        <div class="line balance">已缓存 <strong>{{ n }} + {{ now }} = {{ cached }}</strong></div>
        <div class="line">K 和 V 载荷 <strong>{{ 2*2*cached*groups*4*8 }} 字节</strong></div>
        <p class="note">最后选出的编号 {{ tokens[now] }} 还没送回。这里有两层，每组宽 4，每个数占 8 字节，只数 K 和 V 的元素。</p>
      </div>
    </template>
  </section>
</template>

<style scoped>
.window-lab {
  --cool:#00695e; --warm:#9a4809;
  container-type:inline-size;
  border-block:2px solid var(--vp-c-divider);
  margin:1.5em 0; padding:1em 0;
  line-height:1.55; font-variant-numeric:tabular-nums;
}
.dark .window-lab { --cool:#70e0c8; --warm:#ffbd79; }
.controls { display:grid; gap:.8em; grid-template-columns:repeat(2,minmax(0,1fr)); }
.controls label { display:grid; min-width:0; gap:.3em; font-weight:600; }
.controls label:nth-child(3) { grid-column:1/-1; }
.controls select {
  appearance:auto; font:inherit; min-width:0; width:100%; color:inherit;
  padding:.4em; background:var(--vp-c-bg); border:1px solid var(--vp-c-divider); border-radius:4px;
}
.controls select:focus-visible { outline:3px solid var(--vp-c-brand-1); outline-offset:2px; }
.legend { color:var(--vp-c-text-2); font-size:.92em; margin:1.1em 0 .85em; }
.reading { --tone:var(--cool); margin:.7em 0; }
.reading.accent { --tone:var(--warm); }
.line { display:flex; align-items:baseline; flex-wrap:wrap; justify-content:space-between; gap:.25em; }
.line strong { color:var(--tone, var(--cool)); }
.meter { height:.52em; margin-top:.25em; background:var(--vp-c-default-soft); }
.meter i { display:block; height:100%; background:var(--tone); }
.window-lab .note { margin:1.1em 0 0; padding:.7em .8em; font-size:.96em; background:var(--vp-c-bg-soft); }
.note b { white-space:nowrap; }
.strip { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:.35em; }
.strip div {
  border-top:3px dashed var(--vp-c-divider); color:var(--vp-c-text-2);
  padding:.55em 0; text-align:center; font-size:.9em;
}
.strip strong { display:block; font-size:1.4em; margin:.15em 0; }
.strip .past, .strip .last {
  color:var(--cool); background:color-mix(in srgb,currentColor 8%,var(--vp-c-bg)); border-top:3px solid;
}
.strip .last { color:var(--warm); }
.balance { margin:.9em 0 .25em; }
@container (max-width: 26em) {
  .controls { grid-template-columns:minmax(0,1fr); }
  .strip div { font-size:.85em; }
}
</style>
