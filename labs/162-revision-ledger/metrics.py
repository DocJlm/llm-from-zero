"""Explicit overlapping slices and four-view question groups for rule behavior."""
from common import RULES,SPLITS,VIEWS,SLICES
def specs():
    out=[('all',{})]
    out += [(f'split={s}',{'split':s}) for s in SPLITS]
    out += [(f'view={v}',{'view':v}) for v in VIEWS]
    out += [(f'split={s}|view={v}',{'split':s,'view':v}) for s in SPLITS for v in VIEWS]
    out += [(f'slice={t}',{'slice':t}) for t in SLICES]
    out += [(f'split={s}|view={v}|slice={t}',{'split':s,'view':v,'slice':t}) for s in SPLITS for v in VIEWS for t in SLICES]
    return out
def matches(case,query):return all(case['slices'][v] if k=='slice' else case[k]==v for k,v in query.items())
class Metrics:
    def __init__(self):
        self.specs=specs()
        self.groups={(r,k):dict(cases=0,format_valid=0,value_correct=0,reference_correct=0,exact=0,unknown_true=0,unknown_pred=0,unknown_tp=0,world_ids=set()) for r in RULES for k,_ in specs()}
        self.quartets={};self.lengths={v:[] for v in VIEWS}
    def add(self,case,predictions):
        self.lengths[case['view']].append(len(case['input_ids']))
        selected=[key for key,query in self.specs if matches(case,query)]
        for row in predictions:
            r=row['rule'];qkey=(r,case['world_id'],case['entity'],case['split']);self.quartets.setdefault(qkey,[]).append((row['exact'],tuple(row['answer_ids'])))
            for key in selected:
                c=self.groups[r,key];c['cases']+=1;c['world_ids'].add(case['world_id'])
                for field in ['format_valid','value_correct','reference_correct','exact']:c[field]+=int(row[field])
                truth_unknown=case['answer_ids'][1]==9;pred_unknown=row['answer_ids'][1]==9
                c['unknown_true']+=truth_unknown;c['unknown_pred']+=pred_unknown;c['unknown_tp']+=truth_unknown and pred_unknown
    def finish(self):
        rows=[]
        for (rule,group),counts in self.groups.items():
            c={k:v for k,v in counts.items() if k!='world_ids'};c.update(rule=rule,group=group,worlds=len(counts['world_ids']))
            c['accuracy']=c['exact']/c['cases'] if c['cases'] else None
            c['unknown_precision']=c['unknown_tp']/c['unknown_pred'] if c['unknown_pred'] else None
            c['unknown_recall']=c['unknown_tp']/c['unknown_true'] if c['unknown_true'] else None
            rows.append(c)
        quartets=[]
        for rule in RULES:
            for split in ['all',*SPLITS]:
                selected=[v for (r,w,e,s),v in self.quartets.items() if r==rule and (split=='all' or s==split)]
                if any(len(x)!=4 for x in selected):raise ValueError('four_view_group_size')
                quartets.append({'rule':rule,'split':split,'questions':len(selected),'all_four_exact':sum(all(x[0] for x in group) for group in selected),'all_four_predictions_identical':sum(len({x[1] for x in group})==1 for group in selected)})
        return {'scope':'deterministic rule behavior, not trained model accuracy','rows':rows,'four_view_groups':quartets,'input_lengths':{v:{'min':min(a),'max':max(a),'sum':sum(a),'cases':len(a)} for v,a in self.lengths.items()},'slices_overlap':True}
