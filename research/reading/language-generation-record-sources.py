"""Save explicit reading scopes after actual reading; acquisition is separate."""
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
path=ROOT/'research/manifests/language-generation-primary.json'
manifest=json.loads(path.read_text(encoding='utf-8'))
notes={
 'perplexity.md': {
  'scope':'Full 8,587-byte Markdown prose, formulas, all example code and comments; three linked animated GIFs not visually inspected; external links not read.',
  'knowledge':['PPL is exp of mean autoregressive NLL; tokenizer changes units.','Sliding windows reuse preceding context and mask already scored positions.','Fixed example subtracts batch_size from valid labels even where first label was already ignored; counterexample shows undercount.'],
  'caveats':['Text/code read completely, image coverage incomplete; whole illustrated article remains partial.','Published GPT-2 figures are not this project measurements; do not run download examples.'],
  'mapping':['506 NLL/PPL aggregation','506 windows and shifted label count'],
 },
 'logits_process.py': {
  'scope':'TemperatureLogitsWarper lines 231-294, TopPLogitsWarper 464-528, TopKLogitsWarper 531-581, including full docstrings/examples; other classes not fully read.',
  'knowledge':['Temperature divides scores by a strictly positive value; zero rejected.','TopK threshold keeps ties, sometimes more than k tokens.','TopP removes ascending tail cumulative <=1-p and preserves minimum candidates; teaching version uses descending cumulative prefix.'],
  'caveats':['Tie rules and floating boundary matter; pedagogical exact-ID ordering is disclosed.','Doc examples are historical outputs and are not executed or reused as own model results.'],
  'mapping':['505 temperature/top-k/top-p'],
 },
 'utils.py': {
  'scope':'Lines 1208-1367 around sampling-processor order and stopping-criteria assembly; complete _sample lines 2688-2878. Other generation and cache functions unread.',
  'knowledge':['Sampling processor order includes temperature then top-k then top-p; other processors may follow.','Each loop gets final-position logits, modifies scores, softmax+multinomial or argmax, appends selected token, then checks stopping.','Raw logits and processed scores can be separately retained.'],
  'caveats':['Only the bounded paths are read; not claiming the whole file or generation framework reviewed.','No model download, remote-code execution, GPU call or upstream test executed.'],
  'mapping':['505 autoregressive generation loop','505 raw versus decode distribution'],
 },
 'stopping_criteria.py': {
  'scope':'MaxLengthCriteria lines 59-85 and EosTokenCriteria 452-473 complete; unrelated classes not systematically read.',
  'knowledge':['MaxLength uses full input sequence length, including decoder-only prompt.','EOS criterion checks the last generated token against one or multiple EOS IDs.'],
  'caveats':['Lab uses max_new_tokens with explicitly different counting; not copying a full framework API.','String-stop matching and speculative decoding criteria remain outside the chapter.'],
  'mapping':['505 stop reasons and length budget'],
 },
 'python-random.html': {
  'scope':'Documentation overview, seed/getstate/setstate, random/choice/choices and Notes on Reproducibility; other distribution functions not used as chapter evidence; bottom-level C not read.',
  'knowledge':['Local Random objects maintain independent generator state.','random returns values in [0,1); cumulative intervals can implement categorical choices.','Identical seed does not promise identical sequences across different APIs or changed call order; compatible random() seeding has explicit guarantees.'],
  'caveats':['HTML snapshot SHA fixes this read; not claiming all random module implementation read.','No cross-platform GPU determinism claim follows from Python local RNG.'],
  'mapping':['505 reproducible sampling'],
 },
 'loss_utils.py': {
  'scope':'fixed_cross_entropy and ForCausalLMLoss complete definitions, lines 28-68; other losses unread.',
  'knowledge':['Default fixed_cross_entropy uses mean; supplied num_items_in_batch switches sum with explicit denominator.','Causal loss pads labels on the right with ignore_index then uses labels[...,1:], so an already ignored first label does not reduce valid count again.'],
  'caveats':['Only default path without external shift_labels or custom item count supports the stated example contract.','Loss source is read, not run; standard-library synthetic labels verify the counting identity.'],
  'mapping':['506 shifted labels and effective denominator'],
 },
 'modeling_gpt2.py': {
  'scope':'Complete GPT2LMHeadModel.forward method (including labels documentation, transformer/output head call, loss delegation and return), read in lines 1021-1125 display; other GPT2 modules unread.',
  'knowledge':['Labels are documented as internally shifted, and loss delegates logits/labels/vocab_size to self.loss_function.','Default logits_to_keep=0 retains all positions for the ordinary label example.'],
  'caveats':['This is bounded loss-contract verification, not a GPT-2 architecture code review.','No GPT-2 weights loaded or benchmark executed.'],
  'mapping':['506 fixed-version source contract'],
 },
}
records=[]
for source in manifest['sources']:
    file=ROOT/source['cache_path']
    assert hashlib.sha256(file.read_bytes()).hexdigest()==source['sha256']
    note=notes[file.name]
    record={'source':source['url'],'version':source['version'],'commit':source.get('commit'),
            'sha256':source['sha256'],'status':'partial','read_scope':note['scope'],
            'knowledge_points':note['knowledge'],
            'writing_observations':['Teach from disclosed small numeric inputs and separately label source claims, derived quantities and measured script outputs.'],
            'technical_caveats':note['caveats'],'course_mapping':note['mapping']}
    records.append(record)
    source['state']='partial_read_explicit_scope'
    source['read_scope']=note['scope']
    source['reading_record']='research/reading/language-generation-source-records.jsonl'
manifest['reading_checked_date']='2026-09-19'
path.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
(ROOT/'research/reading/language-generation-source-records.jsonl').write_text(
    ''.join(json.dumps(record,ensure_ascii=False)+'\n' for record in records),encoding='utf-8')
print(f'Checked hashes and saved {len(records)} explicit partial scopes.')
