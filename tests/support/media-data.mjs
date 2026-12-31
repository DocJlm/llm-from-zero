import { packs, omittedArchives } from './download-data.mjs'
import { buildMediaIndex } from '../../docs/.vitepress/theme/data/media-index.data.js'
import { skippedInputs, readInput } from './sparse-inputs.mjs'

const root='docs/public/'
const assets=skippedInputs([root],file=>/\.(png|svg|wav|flac|mp4|rgb|f32)$/i.test(file))
const mediaBytes = new Map([...assets].map(([path,bytes])=>[path.slice(root.length),bytes]))
const example='labs/first-four-labs/first-four-labs.zip'
const first=skippedInputs([root+example],name=>name===root+example)
export { packs }
export const media=buildMediaIndex(mediaBytes)
export const data=name=>Buffer.from(readInput(root+name,name===example?first:assets))
export const omitted={archives:omittedArchives,media:assets.size}
