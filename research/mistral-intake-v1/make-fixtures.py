from pathlib import Path
import json

D = Path(__file__).resolve().parent
tables = []
def add(name, paper, page, labels, rows):
    tables.append({'name': name, 'paper': paper, 'page': page, 'labels': labels, 'rows': rows,
                   'provenance': 'Selected cells manually transcribed from the viewed original page, with extracted-text numeric presence checked separately.'})
add('mistral_arch','mistral7b-v1',2,
    ['dim','layers','head_dim','ffn_dim','heads','kv_heads','window','context','vocab'],
    {'model':[4096,32,128,14336,32,8,4096,8192,32000]})
add('mixtral_arch','mixtral-v1',2,
    ['dim','layers','head_dim','ffn_dim','heads','kv_heads','context','vocab','experts','selected'],
    {'model':[4096,32,128,14336,32,8,32768,32000,8,2]})
metrics = ['MMLU','HellaSwag','WinoGrande','PIQA','ARC-e','ARC-c','NQ','TriviaQA','HumanEval','MBPP','MATH','GSM8K']
add('mistral_table2','mistral7b-v1',4,metrics, {
    'Llama2-13B':[55.6,80.7,72.9,80.8,75.2,48.8,29.0,69.6,18.9,35.4,6.0,34.3],
    'Mistral7B':[60.1,81.3,75.3,83.0,80.0,55.5,28.8,69.9,30.5,47.5,13.1,52.2]})
add('mixtral_table2','mixtral-v1',4,metrics, {
    'Llama2-70B':[69.9,85.4,80.4,82.6,79.9,56.5,25.4,73.0,29.3,49.8,13.8,69.6],
    'Mistral7B':[62.5,81.0,74.2,82.2,80.5,54.9,23.2,62.5,26.2,50.2,12.7,50.0],
    'Mixtral8x7B':[70.6,84.4,77.2,83.6,83.1,59.7,30.6,71.5,40.2,60.7,28.4,74.4]})
add('mixtral_table3','mixtral-v1',5,
    ['MMLU','HellaSwag10shot','ARC-c25shot','WinoGrande5shot','MBPP-pass1','GSM8K5shot','Instruct-MTBench'], {
    'Llama2-70B':[69.9,87.1,85.1,83.2,49.8,53.6,6.86],
    'GPT3.5':[70.0,85.5,85.2,81.6,52.2,57.1,8.32],
    'Mixtral8x7B':[70.6,86.7,85.8,81.2,60.7,58.4,8.30]})
add('mixtral_multilingual','mixtral-v1',5,
    [lang+'-'+metric for lang in ['fr','de','es','it'] for metric in ['ARC-c','HellaSwag','MMLU']], {
    'Llama2-70B':[49.9,72.5,64.3,47.3,68.7,64.2,50.5,74.5,66.0,49.4,70.9,65.1],
    'Mixtral8x7B':[58.2,77.4,70.9,54.3,73.0,71.5,55.4,77.6,72.5,52.8,75.1,70.9]})
add('mixtral_routing','mixtral-v1',8,
    ['first-layer0','first-layer15','first-layer31','either-layer0','either-layer15','either-layer31'], {
    'ArXiv':[14.0,27.9,22.7,46.5,62.3,52.9],
    'DM Mathematics':[14.1,28.4,19.7,44.9,67.0,44.5],
    'Github':[14.9,28.1,19.7,49.9,66.9,49.2],
    'Gutenberg':[13.9,26.1,26.3,49.5,63.1,52.2],
    'PhilPapers':[13.6,25.3,22.1,46.9,61.9,51.3],
    'PubMed Abstracts':[14.2,24.6,22.0,48.6,61.6,51.8],
    'StackExchange':[13.6,27.2,23.6,48.2,64.6,53.6],
    'Wikipedia-en':[14.4,23.6,25.3,49.8,62.1,51.8]})
add('mixtral_BOLD','mixtral-v1',6,
    [group+'-'+stat for group in ['gender','profession','religious','political','race'] for stat in ['mean','std']], {
    'Llama2-70B':[.293,.073,.218,.073,.188,.133,.149,.140,.232,.049],
    'Mixtral8x7B':[.323,.045,.243,.087,.144,.089,.186,.146,.232,.052]})
add('mixtral_BBQ','mixtral-v1',6,['accuracy'],{'Llama2-70B':[51.5],'Mixtral8x7B':[56.0]})
add('mistral_guardrails','mistral7b-v1',5,['MTBench-mean','MTBench-std'], {
    'none':[6.84,.07], 'llama-prompt':[6.38,.07], 'mistral-prompt':[6.58,.05]})
add('mistral_chat','mistral7b-v1',4,['ArenaElo','MTBench'], {
    'WizardLM13B':[1047,7.2], 'Mistral7B':[1031,6.84], 'Llama2-13B':[1012,6.65],
    'Vicuna13B':[1041,6.57], 'Llama2-7B':[985,6.27], 'Vicuna7B':[997,6.17], 'Alpaca13B':[914,4.53]})
add('mistral_chat_std','mistral7b-v1',4,['MTBench-std'],{'Mistral7B':[.07]})
add('mistral_human_votes','mistral7b-v1',4,['preference_count'],{'Mistral7B':[5020],'Llama2-13B':[4143]})
count = sum(len(row) for table in tables for row in table['rows'].values())
assert count == 217
with (D/'selected-cells.json').open('x', encoding='utf8', newline='\n') as f:
    json.dump({'selected_numeric_cells': count, 'all_tables_transcribed': False, 'tables': tables}, f, ensure_ascii=False, indent=2)
    f.write('\n')
print(json.dumps({'selected_numeric_cells': count, 'selected_table_groups': len(tables)}))
