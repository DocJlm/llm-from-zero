"""Independent strict parsing and scoring. Does not import codec or generator."""
import json,re,random,collections

def parse(tokens,mode):
    if type(tokens) is not list or not 0<len(tokens)<=256:raise ValueError('budget')
    if not all(type(t) is int and (t==5 or t==18 or 40<=t<=134) for t in tokens):raise ValueError('allowed tokens')
    if tokens[-1]!=5 or tokens.count(5)!=1:raise ValueError('EOS')
    text=''.join(chr(t-8) for t in tokens[:-1]);cells=[]
    if mode=='READ':
        parts=text.split('|')
        if len(parts)!=6:raise ValueError('six fields')
        for field in parts:
            if field=='_':cells.append([None,None])
            elif field=='?':cells.append(['?',None])
            elif re.fullmatch('[A-Z]{4} [0-9]{2}',field):cells.append([field[:4],field[5:]])
            else:raise ValueError('cell text')
    elif mode=='CELLS':
        try:rows=json.loads(text)
        except ValueError as e:raise ValueError('JSON') from e
        if type(rows) is not list or len(rows)!=6 or json.dumps(rows,separators=(',',':'))!=text:raise ValueError('canonical JSON')
        for i,row in enumerate(rows):
            if type(row) is not list or len(row)!=4:raise ValueError('tuple')
            r,c,a,b=row
            if type(r) is not int or type(c) is not int or [r,c]!=[i//3,i%3]:raise ValueError('coordinates')
            if (a is None and b is None) or (a=='?' and b is None):cells.append([a,b])
            elif type(a) is str and type(b) is str and re.fullmatch('[A-Z]{4}',a) and re.fullmatch('[0-9]{2}',b):cells.append([a,b])
            else:raise ValueError('values')
    else:raise ValueError('mode')
    return text,cells

def distance(a,b):
    previous=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        current=[i]
        for j,y in enumerate(b,1):current.append(min(current[-1]+1,previous[j]+1,previous[j-1]+(x!=y)))
        previous=current
    return previous[-1]
def cell_text(cell):return '' if cell is None else '_' if cell[0] is None else '?' if cell[0]=='?' else cell[0]+' '+cell[1]
def one(tokens,mode,reference,normal=None):
    raw=''.join(chr(t-8) if type(t) is int and 8<=t<136 else '<'+str(t)+'>' for t in tokens if t!=5)
    error=None
    try:text,pred=parse(tokens,mode)
    except (ValueError,TypeError) as e:error=str(e);text=raw;pred=[None]*6
    truth=reference['cells'];matches=[p==g for p,g in zip(pred,truth)];edit=distance(text,reference['answer'])
    labels=sum(p is not None and p[0]==g[0] for p,g in zip(pred,truth));quantities=sum(p is not None and p[1]==g[1] for p,g in zip(pred,truth))
    specials={}
    for name,value in [('blank',None),('occluded','?')]:
        expected=[g[0]==value for g in truth];observed=[p is not None and p[0]==value for p in pred]
        specials[name]={'tp':sum(a and b for a,b in zip(expected,observed)),'fp':sum(not a and b for a,b in zip(expected,observed)),'fn':sum(a and not b for a,b in zip(expected,observed))}
    category=None;untouched_distance=0;untouched_chars=0
    if reference['variant'] in ['word-edit','digit-edit']:
        i=reference['operation']['index'];p=pred[i]
        category='invalid_protocol' if error else 'correct' if p==truth[i] else 'original_value' if normal is not None and p==normal[i] else 'omitted' if p is None or p[0] is None else 'other'
        for j in range(6):
            if j!=i:
                target=cell_text(truth[j]);untouched_distance+=distance(cell_text(pred[j]),target);untouched_chars+=len(target)
    return {'protocol_ok':error is None,'failure':error,'cell_correct':sum(matches),'label_correct':labels,'quantity_correct':quantities,'card_correct':all(matches) and error is None,'edit_distance':edit,'reference_chars':len(reference['answer']),'normalized_character_score':1-edit/max(1,len(text),len(reference['answer'])),'specials':specials,'modified_category':category,'untouched_distance':untouched_distance,'untouched_chars':untouched_chars}

def summarize(rows):
    def aggregate(items):
        n=len(items);special={}
        for key in ['blank','occluded']:
            totals={k:sum(r['metrics']['specials'][key][k] for r in items) for k in ['tp','fp','fn']}
            totals['precision']=totals['tp']/(totals['tp']+totals['fp']) if totals['tp']+totals['fp'] else None;totals['recall']=totals['tp']/(totals['tp']+totals['fn']) if totals['tp']+totals['fn'] else None;special[key]=totals
        refchars=sum(r['metrics']['reference_chars'] for r in items)
        return {'requests':n,'protocol_ok':sum(r['metrics']['protocol_ok'] for r in items),'card_correct':sum(r['metrics']['card_correct'] for r in items),'cell_correct':sum(r['metrics']['cell_correct'] for r in items),'cell_denominator':6*n,'character_error_rate':sum(r['metrics']['edit_distance'] for r in items)/refchars if refchars else None,'specials':special,'modified_categories':dict(collections.Counter(r['metrics']['modified_category'] for r in items if r['metrics']['modified_category'] is not None)),'untouched_distance':sum(r['metrics']['untouched_distance'] for r in items),'untouched_chars':sum(r['metrics']['untouched_chars'] for r in items)}
    regular=[r for r in rows if r['world'] is not None];controls=[r for r in rows if r['world'] is None];worlds={}
    for r in regular:worlds.setdefault(r['world'],[]).append(r)
    interval=None
    if len(worlds)>=2:
        rng=random.Random(150);keys=list(worlds);values=[]
        for _ in range(500):
            selection=[r for key in rng.choices(keys,k=len(keys)) for r in worlds[key]];agg=aggregate(selection);values.append(agg['cell_correct']/agg['cell_denominator'])
        values.sort();interval=[values[12],values[487]]
    return {'all':aggregate(rows),'documents':aggregate(regular),'no_text_controls':aggregate(controls),'by_mode':{mode:aggregate([r for r in rows if r['mode']==mode]) for mode in ['READ','CELLS']},'by_variant':{v:aggregate([r for r in rows if r['variant']==v]) for v in sorted({r['variant'] for r in rows})},'worlds':len(worlds),'world_cluster_cell_accuracy_95pct':interval,'cluster_groups_keep_observed_modes_styles_variants_together':True,'all_world_groups_have_24_requests':bool(worlds) and all(len(v)==24 for v in worlds.values()),'failed_requests_remain_in_denominator':True}
