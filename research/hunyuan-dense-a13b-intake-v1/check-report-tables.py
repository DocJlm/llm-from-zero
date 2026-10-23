from pathlib import Path
import json
from decimal import Decimal
D=Path(__file__).resolve().parent
# Transcribed from actual GitHub PDF page8 pixels, not the shifted PDF text table.
table=[['MMLU','88.40','86.10','87.81','88.17'],['MMLU-Pro','60.20','58.10','68.18','67.23'],['MMLU-Redux','87.47','83.90','87.40','87.67'],['BBH','86.30','85.80','88.87','87.56'],['SuperGPQA','38.90','36.20','44.06','41.32'],['EvalPlus','75.69','65.93','77.60','78.64'],['MultiPL-E','59.13','60.50','65.94','69.33'],['MBPP','72.60','76.00','81.40','83.86'],['CRUX-I','57.00','57.63',None,'70.13'],['CRUX-O','60.63','66.20','79.00','77.00'],['MATH','69.80','62.12','71.84','72.35'],['CMATH','91.30','84.80',None,'91.17'],['GSM8k','92.80','91.50','94.39','91.83'],['GPQA','25.18','45.90','47.47','49.12']]
comparisons={}
for index,label in [(1,'Large'),(2,'Qwen2.5-72B'),(3,'Qwen3-A22B')]:
 valid=[r for r in table if r[index] is not None];wins=[r[0] for r in valid if Decimal(r[4])>Decimal(r[index])];losses=[r[0] for r in valid if Decimal(r[4])<Decimal(r[index])];comparisons[label]={'available':len(valid),'wins':wins,'losses':losses,'ties':len(valid)-len(wins)-len(losses)}
assert len(comparisons['Large']['wins'])==11 and len(comparisons['Qwen3-A22B']['wins'])==7
# PDF page9: common benchmarks only, ArtifactsBench andMcEval are different tasks.
mode=[['AIME2024','87.3','30.6'],['AIME2025','76.8','19.2'],['MATH','94.3','85.4'],['GPQA-Diamond','71.2','61.8'],['OlympiadBench','82.7','64.1'],['LiveCodeBench','63.9','27.4'],['FullstackBench','67.8','58.3'],['BBH','89.1','87'],['DROP','91.1','86.5'],['ZebraLogic','84.7','36.5'],['IF-Eval','84.7','84.4'],['SysBench','76.1','70.2'],['LengthCtrl','55.4','53.9'],['InsCtrl','71.9','68.9'],['ComplexNLU','61.2','54.5'],['Word-Task','62.9','53.4'],['BFCL-v3','78.3','65.9'],['tau-Bench','54.7','42.6'],['ComplexFuncBench','61.2','74.0'],['C3-Bench','63.5','65.4']]
fast_wins=[r[0] for r in mode if Decimal(r[2])>Decimal(r[1])];assert fast_wins==['ComplexFuncBench','C3-Bench']
ruler=[]
for name,avg,points in [('Gemini2.5Pro','81.7',['83.2','80.0','83.3','80.2']),('DeepSeekR1','72.0',['75.4','72.1','72.1','65.6']),('Qwen3A22B','73.0',['76.6','72.8','72.9','66.6']),('HunyuanA13B','76.7',['78.7','75.3','78.0','73.9'])]:
 mean=sum(map(Decimal,points))/4;ruler.append({'model':name,'reported_avg':avg,'four_values':points,'equal_weight_mean':str(mean),'equal_mean_rounded_matches':mean.quantize(Decimal('.1'))==Decimal(avg),'interpretation':'Weights of official Avg are unspecified; mismatch does not prove an incorrect weighted calculation'})
result={'passed':True,'scope':'Exact arithmetic on manually transcribed reported values; no model reevaluation','base_rows':table,'base_comparisons':comparisons,'prose_claim_Large_wins':12,'table_Large_wins':11,'CMATH_bold_not_max':True,'mode_common_rows':mode,'fast_higher_tasks':fast_wins,'matched_mode_token_budgets_available':False,'ruler':ruler,'throughput_table':{'hardware_and_card_count_specified':False,'batch_values':[1,16,32,32],'input_length':[2048]*4,'output_length':[14336,14336,14336,22528],'tokens_per_second':['190.84','1246.54','1981.99','1725.95'],'scope':'Authors reported values,not local measurements'}}
with (D/'table-check.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print({'passed':True,'base_rows':14,'common_mode_rows':20,'Large_wins':11,'Qwen3_wins':7,'fast_higher':fast_wins})
