<script setup>
import { computed, ref, useId } from 'vue'
import observed from '../data/seed-oss-observation.json'
const uid = useId(), selected = ref('interrupted')
const row = computed(() => observed.recovery.find(r => r.key === selected.value))
</script>
<template>
 <section class="branch-lab oss-lab" data-oss-recovery :aria-labelledby="uid+'-title'">
  <header>03 / 恢复账本 <small>六请求实际CPU记录</small></header>
  <h3 :id="uid+'-title'">同样的答案前缀，不同的计算账单</h3>
  <label :for="uid+'-run'">选择已完成的恢复检查</label><select :id="uid+'-run'" v-model="selected" data-control="oss-recovery"><option v-for="r in observed.recovery" :key="r.key" :value="r.key">{{r.label}}</option></select>
  <p class="branch-condition">三条路径最终均提交528枚生成token、3枚强制、2枚预填。H-0无生成但占一次完成事务，因此共有529次事务。</p>
  <div class="oss-ledger" data-value="oss-recovery-cost" aria-live="polite"><p>实际前向次数<strong>{{row.actual_forward_calls}}</strong></p><p>实际输入位置<strong>{{row.actual_input_token_positions}}</strong></p><p>其中前缀重算位置<strong>{{row.prefix_recompute_positions}}</strong></p><p>模型加载次数<strong>{{row.model_loads}}</strong></p></div>
  <p>已提交账本记录{{row.forward_calls}}次前向、{{row.input_token_positions}}个输入位置；另计终止前未提交的{{row.lost_generated_tokens}}枚生成token及同数前向/输入位置。生成token数与处理的输入位置是不同单位，不能混成一个长度。</p>
  <ol class="oss-timeline"><li>检查点保存到事务127</li><li>第128次计算完成，响应文件写出</li><li>状态还没提交，进程被终止</li><li>保留未提交副本，从127继续</li></ol>
  <p>上面是实际终止检查的故障窗口。跨进程没有保存KV，需要重算前缀；不会把重算当成新生成。保留的输出ID与事件来源相同，分段概率最大差约2.38×10⁻⁷，原始概率未改写。</p>
  <p class="branch-note">完成后再次打开：0新前向、0加载。这里核验一个明确的响应/状态提交窗口，不扩称训练任意中断或掉电持久性证明；六请求的完整答案仍0/6。</p>
 </section>
</template>
<style scoped src="./seed-oss-lab.css"></style>
