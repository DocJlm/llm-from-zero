// Build a local lookup on the resource page. No file name or digest is sent by the reader.
import { createHash } from 'node:crypto'
import { readFileSync, readdirSync } from 'node:fs'
import { resolve } from 'node:path'
import { MAX_FILE_BYTES } from '../utils/lab-downloads.mjs'

const publicDir = 'docs/public/'
const origin = 'docs/.vitepress/media-packs.json'
const summary = 'research/first-edition-review/part16-voice-record/lesson.json'
const corpus = publicDir + 'labs/clock-asr-samples/samples.json'
const catalog = 'docs/.vitepress/theme/data/catalog.json'
const read = path => JSON.parse(readFileSync(resolve(path), 'utf8'))
const hex = data => createHash('sha256').update(data).digest('hex')
const check = (ok, name) => { if (!ok) throw Error('Media lookup: ' + name) }

// Longest matching path prefix wins. A related lesson is a reading destination,
// not a claim that every render size or older illustration is displayed there.
const guides = {
  'favicon.svg': ['navigation-home', '教材网站图标'],
  'images/architecture-scaling/': ['course-scaling-laws', '固定计算量下的分配示意'],
  'images/claude/': ['lab-constitutional-feedback', '偏好损失示意'],
  'images/deepseek-v3/': ['lab-deepseek-mechanisms', '路由示例'],
  'images/experiments/': ['lab-checkpoint-observer', '训练检查点的对照图'],
  'images/foundations/': ['course-model-parameters-training', '训练与推理示意'],
  'images/gemini/aggregation': ['lab-gemini', '聚合结果的对照图'],
  'images/gemini/routing': ['paper-gemini-1', '路由示意'],
  'images/math/classification': ['course-multiclass-softmax-cross-entropy', '分类训练记录'],
  'images/math/cross-entropy': ['course-logarithms-entropy-cross-entropy', '交叉熵示例'],
  'images/math/document': ['course-data-splits-generalization', '文档划分对照'],
  'images/math/probability': ['course-random-variables-distributions', '概率质量与密度'],
  'images/math/regression': ['course-linear-regression-gradient-descent', '回归与拟合'],
  'images/math/sigmoid': ['course-binary-logistic-regression', '二分类损失'],
  'images/math/': ['course-regularization-early-stopping', '正则化与早停'],
  'images/mimo/': ['model-mimo-v2-flash', 'MiMo 的注意力示意'],
  'images/neural-networks/batch': ['course-data-and-batches', '分批与平均'],
  'images/neural-networks/checkpoint': ['course-checkpoints-resume', '检查点与恢复'],
  'images/neural-networks/initialization': ['course-activations-initialization', '初始化时的信号'],
  'images/neural-networks/xor': ['course-two-layer-representations', '隐藏层坐标'],
  'images/resolution/': [1605, '文档与分辨率练习图'],
  'images/training/continued': ['course-continued-pretraining', '继续预训练的损失'],
  'images/training/first': ['course-reading-lm-training-results', '语言模型的训练记录'],
  'images/training/stability': ['course-training-stability', '训练稳定性'],
  'images/training-systems/profiler': ['course-training-profiling', '计时区间'],
  'images/training-systems/recompute': ['course-activation-recompute', '重计算分段'],
  'images/training-systems/roofline': ['course-compute-and-bandwidth', '假设设备的计算与带宽'],
  'labs/99-image-text-alignment/': [1603, '图文配对的几何图形'],
  'labs/102-instruction/': [1606, '多模态指令样例'],
  'labs/103-evidence/': [1607, '视觉证据对照图'],
  'labs/104-audio/': [1608, '采样与声道实验信号', 'ORIGIN.md'],
  'labs/114-evidence/': ['lab-multimodal-evidence-assistant', '证据笔记练习图', 'ORIGIN.txt'],
  'labs/133-index-pool/': ['lab-index-pool', '索引池实验', 'source-notes-v1.txt'],
  'labs/141-av-layout/': ['lab-av-layout', '画面与声音的位置', 'SOURCES-v1.txt'],
  'labs/142-music-hierarchy/': ['lab-music-hierarchy', '分层表示实验', 'SOURCES-v1.txt'],
  'labs/143-reference-voice/': ['lab-reference-voice', '参考信号对照', 'SOURCES-v1.txt'],
  'labs/150-faithful-cells/': ['lab-faithful-cells', '表格生成实验', 'SOURCES.md.txt'],
  'labs/151-preserve-edits/': ['lab-preserve-edits', '局部编辑实验', 'SOURCES.md.txt'],
  'labs/152-turning-boat/': ['lab-turning-boat', '转向与运动实验', 'SOURCES.md.txt'],
  'labs/153-beat-preservation/': ['lab-beat-preservation', '节拍保留实验', 'SOURCES.md.txt'],
  'labs/154-star-surface/': ['lab-star-surface', '多视角表面实验'],
  'labs/155-doorway-world/': ['lab-doorway-world', '门口场景实验'],
  'labs/chime-blocks/': ['lab-chime-blocks', '提示音分块实验'],
  'labs/cifar-chains/': [1612, 'CIFAR 扩散采样过程', 'CREDITS.txt'],
  'labs/clock-asr-samples/': [1609, 'LibriSpeech 朗读片段与采样对照', 'CREDITS.txt'],
  'labs/conditional-ddim/': [1613, '条件采样与中间状态', 'CREDITS.txt'],
  'labs/denoising-diagnostics/': [1613, '去噪结果诊断'],
  'labs/diffusion-oracle/': [1612, '扩散过程对照'],
  'labs/first-reconstruction/': [1613, '第一阶段重建对照'],
  'labs/generated-speech/': [1610, 'Kokoro 合成样例', 'CREDITS.txt'],
  'labs/latent-construction/': [1613, '向量量化的编码'],
  'labs/learned-denoising/': [1612, '去噪实验输出与数组'],
  'labs/study-controls/': ['model-gpt4-to-omni', '双声道提示信号'],
  'labs/training-repeats/': [1613, '自编码器训练重复实验'],
  'labs/video-motion/': [1616, '视频运动实验的像素数组'],
  'labs/video-selection/': [1611, '取帧练习与视频预览', 'CREDITS.txt'],
  'labs/vision-budget-previews/': [1605, '文档像素预算预览'],
  'labs/vision-input-previews/': [1603, '图文配对的输入与预处理']
}

function* files(dir = '') {
  for (const file of readdirSync(publicDir + dir, { withFileTypes: true })) {
    if (file.isDirectory()) yield* files(dir + file.name + '/')
    else if (/\.(png|svg|wav|flac|mp4|rgb|f32)$/i.test(file.name)) {
      check(file.isFile(), file.name)
      yield dir + file.name
    }
  }
}

function sources(index) {
  const descriptions = {}
  function add(file, hash, description) {
    check(index[hash]?.paths.includes(file) && !descriptions[hash], file)
    descriptions[hash] = description
  }
  const modes = { original: '原音转 WAV', resampled: '实际重采样', relabelled: '只改采样率标记' }
  for (const item of read(corpus).rows) {
    for (const [type, audio] of Object.entries(item.audio)) {
      check(Object.hasOwn(modes, type), type)
      add('labs/clock-asr-samples/' + audio.file, audio.sha256,
        '《' + item.title.replace(/\.$/, '') + '》 · ' + item.reader + ' 朗读 · ' + modes[type] + ' · ' + audio.rate + ' Hz')
    }
  }
  for (const sample of read(summary).samples) {
    for (const trial of sample.variants) {
      if (trial.status !== 'generated') continue
      add('labs/generated-speech/' + trial.file, trial.file_sha256,
        '模型合成 · 预置声线 ' + sample.voice + ' · 语速参数 ' + trial.speed + '。权重的许可与输出的使用范围需分开核对。')
    }
  }
  // Only read authored files during the build. The reader supplies a digest, never SVG to parse.
  for (const [hash, item] of Object.entries(index)) {
    for (const file of item.paths) {
      if (file === 'favicon.svg' || !file.endsWith('.svg')) continue
      const chart = readFileSync(publicDir + file, 'utf8')
      const title = chart.match(/<title id="chart-title">([^<&]+)<\/title>/)
      const desc = chart.match(/<desc id="chart-description">([^<&]+)<\/desc>/)
      check(title && desc && chart.includes('<text '), 'chart description ' + file)
      add(file, hash, title[1] + '　' + desc[1])
    }
  }
  return descriptions
}

function load() {
  const packs = read(origin)
  const lessons = read(catalog)
  const prefixes = Object.keys(guides).sort((a, b) => b.length - a.length)
  const routes = {}
  const index = {}
  const inventory = createHash('sha256')
  const names = [...files()].sort()
  for (const path of names) {
    const data = readFileSync(publicDir + path)
    check(data.length > 0 && data.length <= MAX_FILE_BYTES, path)
    const hash = hex(data)
    inventory.update(path + '\t' + data.length + '\t' + hash + '\n')
    const item = index[hash] ??= { bytes: data.length, paths: [] }
    check(item.bytes === data.length && !item.paths.includes(path), path)
    item.paths.push(path)
    const prefix = prefixes.find(key => path.startsWith(key))
    check(prefix, 'no guide for ' + path)
    if (routes[prefix]) continue
    const [id, topic, note] = guides[prefix]
    const page = lessons.find(p => typeof id === 'string' ? p.id === id : p.kind === 'course' && p.order === id)
    check(page?.link && page?.title, prefix)
    const record = { topic, title: page.title, link: page.link }
    if (note) {
      record.credit = '/' + prefix + note
      check(readFileSync(publicDir + prefix + note).length, note)
    }
    routes[prefix] = record
  }
  check(prefixes.every(key => Object.hasOwn(routes, key)), 'unused category')
  check(inventory.digest('hex') === packs.inventory && names.length === packs.files &&
    Object.keys(index).length === packs.distinct, 'recheck scripts/index-media-packs.py')
  const table = readFileSync(publicDir + 'labs/archive-checksums.txt')
  check(hex(table) === packs.checksums, 'package list changed')
  const active = new Set(table.toString().trim().split(/\r?\n/).map(line => line.slice(0, 64)))
  for (const [zip, files] of Object.entries(packs.archives)) {
    check(active.has(zip) && files.length === new Set(files).size, zip)
    for (const hash of files) {
      check(index[hash], hash)
      const entries = index[hash].archives ??= []
      entries.push(zip)
    }
  }
  const previews = read('docs/.vitepress/diffusion-images.json')
  const paths = Object.entries(index).flatMap(([hash, entry]) => entry.paths
    .filter(path => /^labs\/(?:conditional-ddim|cifar-chains)\/.+\.png$/.test(path))
    .map(path => path + '\t' + hash + '\n'))
  check(hex(paths.sort().join('')) === previews.inventory, 'rerun scripts/check-diffusion-images.py')
  check(hex(readFileSync('docs/.vitepress/diffusion-scores.json')) === previews.scores, 'preview scores')
  for (const item of previews.archives) check(active.has(item.sha256), item.name)
  // The built-in examples work offline. Never request a URL derived from the selected digest.
  const embedded = {}
  for (const path of ['labs/conditional-ddim/S-KL-101-n16-s1-r11-c0s1p0.png', 'labs/cifar-chains/ddim100-0-final.png']) {
    const raw = readFileSync(publicDir + path)
    check(index[hex(raw)]?.paths.includes(path) && raw.length < 16384, path)
    embedded[hex(raw)] = 'data:image/png;base64,' + raw.toString('base64')
  }
  return { index, routes, prefixes, embedded, descriptions: sources(index) }
}

export default {
  watch: ['./catalog.json','../../media-packs.json','../../../public/labs/archive-checksums.txt',
    '../../diffusion-images.json','../../diffusion-scores.json','../../../public/labs/*/CREDITS.txt',
    '../../../public/labs/clock-asr-samples/samples.json','../../../public/**/*.{png,svg,wav,flac,mp4,rgb,f32}',
    '../../../../research/first-edition-review/part16-voice-record/lesson.json'],
  load
}
