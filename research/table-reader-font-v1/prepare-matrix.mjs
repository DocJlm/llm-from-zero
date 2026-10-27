import fs from 'node:fs'
const D='research/table-reader-font-v1/',template=fs.readFileSync(D+'matrix-template.js','utf8')
const specs=[
 ['custom-block','course/01-understanding-models/model-parameters-training','.custom-block table'],
 ['attention','course/06-transformer/causal-attention','.attention-lab table'],
 ['wide-retrieval','course/15-applications/retrieval-grounded-answers','widest'],
 ['resolution','course/16-multimodal/image-resolution-and-documents','widest'],
 ['alignment','course/16-multimodal/image-text-alignment','.pair-matrix'],
 ['speech-small','course/16-multimodal/speech-generation-dialogue','.codec-table'],
 ['chatglm','labs/chatglm-context-budget','.chatglm-context-lab table'],
 ['image-mask','papers/hunyuan-image30','.image-mask table'],
 ['reference-prefix','labs/reference-voice','.prefix-matrix'],
 ['proof','papers/seed-prover','.proof-phase-table table'],
 ['advantage','papers/seed-thinking','.seed-table table'],
 ['video','papers/seedance-audio-video','table.sv-table'],
 ['new-speech','papers/seed-asr','.sa-scroll table'],
 ['wide-lab','labs/gpt-oss','widest'],
 ['resources','resources/memory-ledger','widest'],
 ['replication','course/17-independent-research/reproducing-a-specific-claim','.rt-scroll table']
]
const files=[]
for(const [id,slug,target] of specs){const file='matrix-'+id+'.js';fs.writeFileSync(D+file,template.replace('__REQUEST__',JSON.stringify({id,slug,target})));files.push(file)}
fs.writeFileSync(D+'matrix-plan.json',JSON.stringify({cases:specs.length,font_sizes:[16,18,22],widths:[320,390,768,1365],themes:['light','dark'],files},null,2)+'\n')
fs.mkdirSync('output/playwright/table-reader-font-v1/matrix',{recursive:true})
console.log(JSON.stringify({cases:specs.length,states:specs.length*24,screenshots:specs.length*4+5}))
