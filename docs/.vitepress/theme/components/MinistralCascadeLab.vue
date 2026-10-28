<script setup>
import { computed, ref, useId, watch } from 'vue'
import { cascadeState } from '../utils/ministral3.mjs'
const uid = useId(), target = ref('small'), path = ref('cascade'), replaceTeacher = ref(false)
const state = computed(() => cascadeState(target.value, path.value, replaceTeacher.value))
const names = { 'teacher-fixed': '固定的 6 层教师', 'medium-recovered': '恢复训练后的 4 层学生' }
watch([target, path], () => { if (target.value !== 'small' || path.value !== 'cascade') replaceTeacher.value = false })
function reset() { target.value = 'small'; path.value = 'cascade'; replaceTeacher.value = false }
</script>
<template>
  <section class="ministral-lab" data-ministral-cascade :aria-labelledby="uid + '-title'">
    <header>02 / 初始化来源与教学来源<span>Lab161 训练方案示意；没有训练结果</span></header>
    <h3 :id="uid + '-title'">小学生继承谁的参数，跟谁学答案</h3>
    <div class="mn-controls">
      <label :for="uid + '-target'">当前要得到的学生<select :id="uid + '-target'" v-model="target" data-cascade-target><option value="small">2 层小学生</option><option value="medium">4 层中学生</option></select></label>
      <label :for="uid + '-path'">小学生的初始化路线<select :id="uid + '-path'" v-model="path" data-cascade-path :disabled="target === 'medium'"><option value="cascade">中学生恢复后再剪小</option><option value="direct">直接从教师剪小</option></select></label>
    </div>
    <p v-if="target === 'medium'" class="mn-note">中学生是第一阶段，初始化直接来自教师；两种小学生路线尚未分叉。</p>
    <div class="mn-route" aria-label="两条不同的数据流">
      <div><span>参数从这里开始</span><b data-cascade-source>{{ names[state.source] }}</b><p>剪枝初始化 → {{ target === 'small' ? '2' : '4' }} 层学生</p></div>
      <div><span>软目标由这里提供</span><b data-cascade-teacher>{{ names[state.teacher] }}</b><p>同一问题前缀 → 33 类概率分布</p></div>
    </div>
    <label class="mn-check"><input v-model="replaceTeacher" data-cascade-replace type="checkbox" :disabled="!state.cascaded" />错误对照：把中学生同时换成教师</label>
    <div :class="state.fixedTeacher ? 'mn-result' : 'mn-warning'" role="status" aria-live="polite">
      <b data-cascade-status>{{ state.fixedTeacher ? '教师身份保持固定' : '教师也变了，监督目标随之改变' }}</b>
      <p>{{ state.fixedTeacher ? '初始化可以沿学生逐级缩小；每个阶段仍向原教师的分布学习。' : '这可以另做实验，但不再只比较直接剪枝与级联初始化。不能把变化全部归因于初始化路线。' }}</p>
    </div>
    <div class="mn-scroll" role="region" tabindex="0" aria-label="计划更新步数，窄屏可横向滚动">
      <table><caption>计划预算要把前级也列出来</caption><thead><tr><th scope="col">阶段</th><th scope="col">计划更新步</th><th scope="col">如何计入</th></tr></thead><tbody>
        <tr><th scope="row">原教师训练</th><td>{{ state.teacherSteps }}</td><td>共同前置投入，不能消失</td></tr>
        <tr><th scope="row">先恢复中学生</th><td>{{ state.priorStudentSteps }}</td><td>{{ state.cascaded ? '计入级联路线总投入' : '当前路线没有此前级' }}</td></tr>
        <tr><th scope="row">当前学生恢复</th><td>{{ state.currentStudentSteps }}</td><td>单列本阶段</td></tr>
        <tr><th scope="row">学生阶段合计</th><td data-cascade-steps>{{ state.studentSteps }}</td><td>步数加和，不是 FLOPs 或用时</td></tr>
      </tbody></table>
    </div>
    <p class="mn-note">不同尺寸每步计算量不同；教师前向也有成本。这里没有测量速度、能耗或准确率，也不是原论文披露的训练步数。</p>
    <button type="button" data-cascade-reset @click="reset">恢复小学生级联路线</button>
  </section>
</template>
<style scoped src="./ministral3-lab.css"></style>
