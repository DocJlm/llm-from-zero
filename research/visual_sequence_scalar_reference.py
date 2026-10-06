"""Authoring-only scalar mathematical reference for Lab98 expected tables.

No NumPy, image libraries, tensor frameworks, processor imports or run outputs.
This is a reference calculation, not the laboratory implementation or training.
"""
from copy import deepcopy
from fractions import Fraction
import math


def dot(a,b): return math.fsum(x*y for x,y in zip(a,b))


def affine(rows,weight,bias):
    columns=list(zip(*weight))
    return [[dot(row,col)+b for col,b in zip(columns,bias)] for row in rows]


def layer_norm(rows,params,epsilon):
    output=[]
    for row in rows:
        mean=math.fsum(row)/len(row)
        variance=math.fsum((x-mean)**2 for x in row)/len(row)
        output.append([(x-mean)/math.sqrt(variance+epsilon)*g+b for x,g,b in zip(row,params['scale'],params['bias'])])
    return output


def add(a,b): return [[x+y for x,y in zip(r,s)] for r,s in zip(a,b)]


def attention(q,k,v,key_valid,causal=False):
    scores=[];probabilities=[];outputs=[]
    for i,row in enumerate(q):
        score=[dot(row,key)/math.sqrt(len(row)) for key in k]
        permitted=[valid and (not causal or j<=i) for j,valid in enumerate(key_valid)]
        allowed=[x for x,yes in zip(score,permitted) if yes]
        if not allowed:raise ValueError('reference contains an empty attention row')
        maximum=max(allowed)
        exponentials=[math.exp(x-maximum) if yes else 0.0 for x,yes in zip(score,permitted)]
        total=math.fsum(exponentials);p=[x/total for x in exponentials]
        scores.append(score);probabilities.append(p)
        outputs.append([dot(p,column) for column in zip(*v)])
    return dict(scores=scores,probabilities=probabilities,values=outputs)


def coordinate(i,old,new):
    return Fraction(i*(old-1),new-1) if new>1 else Fraction(old-1,2)


def position_grid(source,target):
    old_h,old_w=len(source),len(source[0]);new_h,new_w=target
    result=[]
    for y in range(new_h):
        sy=coordinate(y,old_h,new_h);y0=sy.numerator//sy.denominator;y1=min(y0+1,old_h-1);dy=sy-y0
        row=[]
        for x in range(new_w):
            sx=coordinate(x,old_w,new_w);x0=sx.numerator//sx.denominator;x1=min(x0+1,old_w-1);dx=sx-x0
            row.append([str((1-dy)*(1-dx)*Fraction(str(source[y0][x0][c]))+
                            (1-dy)*dx*Fraction(str(source[y0][x1][c]))+
                            dy*(1-dx)*Fraction(str(source[y1][x0][c]))+
                            dy*dx*Fraction(str(source[y1][x1][c]))) for c in range(len(source[0][0]))])
        result.append(row)
    return result


def encoder(rows,key_valid,params,heads,causal,epsilon):
    x=deepcopy(rows);stages=[];d=len(rows[0]);head_dim=d//heads
    for layer in params['layers']:
        normalized=layer_norm(x,layer['norm1'],epsilon)
        projections={name:affine(normalized,layer[name]['weight'],layer[name]['bias']) for name in ['q','k','v']}
        head_records=[]
        for head in range(heads):
            sliced={name:[row[head*head_dim:(head+1)*head_dim] for row in projections[name]] for name in projections}
            head_records.append(dict(q=sliced['q'],k=sliced['k'],v=sliced['v'],**attention(sliced['q'],sliced['k'],sliced['v'],key_valid,causal)))
        combined=[sum((head['values'][i] for head in head_records),[]) for i in range(len(rows))]
        projected=affine(combined,layer['out']['weight'],layer['out']['bias'])
        residual1=add(x,projected)
        normalized2=layer_norm(residual1,layer['norm2'],epsilon)
        hidden=affine(normalized2,layer['mlp1']['weight'],layer['mlp1']['bias'])
        activated=[[0.5*z*(1+math.erf(z/math.sqrt(2))) for z in row] for row in hidden]
        mlp=affine(activated,layer['mlp2']['weight'],layer['mlp2']['bias'])
        x=add(residual1,mlp)
        stages.append(dict(norm1=normalized,q=projections['q'],k=projections['k'],v=projections['v'],heads=head_records,
                           merged=combined,attention_projected=projected,residual1=residual1,norm2=normalized2,
                           mlp_hidden=hidden,gelu=activated,mlp_output=mlp,residual2=deepcopy(x)))
    final=layer_norm(x,params['final_norm'],epsilon)
    return stages,final


def vision(case,source,weights,positions,config):
    """Scalar loops over author-declared source coordinates, not reshape code."""
    params=case['params'];ph,pw=params['patch'];prepared=[]
    for original in source['images']:
        if source['layout']=='CHW':
            image=[[[original[c][y][x] for c in range(len(original))] for x in range(len(original[0][0]))] for y in range(len(original[0]))]
        else:image=deepcopy(original)
        h,w=len(image),len(image[0]);policy=params['boundary']
        if policy=='valid':oh,ow=h//ph*ph,w//pw*pw
        elif policy=='pad':oh,ow=math.ceil(h/ph)*ph,math.ceil(w/pw)*pw
        elif policy=='canvas':oh,ow=params['canvas']
        else:oh,ow=h,w
        rows=[];coverage=[];boxes=[]
        for gy in range(oh//ph):
            for gx in range(ow//pw):
                vector=[];count=0
                for dy in range(ph):
                    for dx in range(pw):
                        y,x=gy*ph+dy,gx*pw+dx;inside=y<h and x<w
                        count+=int(inside)
                        pixel=image[y][x] if inside else [params['pad_value']]*3
                        vector.extend(Fraction(str(v))/Fraction(str(params['divide_by'])) for v in pixel)
                rows.append(vector);coverage.append(Fraction(count,ph*pw));boxes.append([gx*pw,gy*ph,(gx+1)*pw,(gy+1)*ph])
        embedding=weights['projections'][params['projection']]
        projected=[[sum(v*Fraction(str(embedding['weight'][j][c])) for j,v in enumerate(row))+Fraction(str(embedding['bias'][c])) for c in range(4)] for row in rows]
        item=dict(source_size=[h,w],canvas_size=[oh,ow],grid_size=[oh//ph,ow//pw],covered_size=[min(h,oh),min(w,ow)],
                  patch_boxes=boxes,coverage_rational=[str(v) for v in coverage],patch_valid=[v>0 for v in coverage],
                  patches_rational=[[str(v) for v in row] for row in rows],projection_rational=[[str(v) for v in row] for row in projected])
        if params['stop_after']=='projection':prepared.append(item);continue
        seq=params['sequence'];has_cls=seq['cls'];bank=positions[seq['position_bank']]
        if seq['position']=='none':pos=[[Fraction(0)]*4 for _ in rows]
        else:
            grid=position_grid(bank['grid'],item['grid_size'])
            pos=[[Fraction(v) for v in pixel] for row in grid for pixel in row]
        content=projected;valid=item['patch_valid'];permutation=seq['permutation'] or list(range(len(rows)))
        content=[content[i] for i in permutation];valid=[valid[i] for i in permutation]
        if seq['permute']=='all':pos=[pos[i] for i in permutation]
        if has_cls:
            content=[[Fraction(str(v)) for v in weights['encoder']['cls']]]+content
            cls_pos=[Fraction(str(v)) for v in bank['cls']] if seq['position']!='none' else [Fraction(0)]*4
            pos=[cls_pos]+pos;valid=[True]+valid
        sequence=[[a+b for a,b in zip(r,s)] for r,s in zip(content,pos)]
        item.update(content_rational=[[str(v) for v in r] for r in content],positions_rational=[[str(v) for v in r] for r in pos],
                    sequence_rational=[[str(v) for v in r] for r in sequence],sequence_valid=valid,
                    sequence_patch_indices=([None] if has_cls else [])+permutation)
        if params['stop_after']=='encoder':
            enc=params['encoder'];keys=valid if enc['mask']=='valid' else [True]*len(sequence)
            stages,final=encoder([[float(v) for v in r] for r in sequence],keys,weights['encoder'],enc['heads'],enc['causal'],config['epsilon'])
            if enc['pool']=='cls':pooled=final[0]
            else:
                ids=[i for i in range(int(has_cls),len(final)) if enc['pool']=='all_mean' or valid[i]]
                pooled=[math.fsum(final[i][c] for i in ids)/len(ids) for c in range(4)]
            logits=affine([pooled],weights['encoder']['classifier']['weight'],weights['encoder']['classifier']['bias'])[0]
            item.update(encoder=stages,encoded=final,pooled=pooled,logits=logits,attention_key_valid=keys)
        prepared.append(item)
    return dict(case_id=case['case_id'],kind='vision',status='completed',error_code=None,images=prepared)


def expected(case,inputs,weights,positions,config):
    if case['kind']=='vision':return vision(case,inputs[case['input_id']],weights,positions,config)
    if case['kind']=='position':
        bank=positions[case['params']['bank']];grid=position_grid(bank['grid'],case['params']['target'])
        return dict(case_id=case['case_id'],kind='position',status='completed',error_code=None,grid_size=case['params']['target'],grid_rational=grid,
                    cls_rational=[str(Fraction(str(x))) for x in bank['cls']])
    p=case['params'];a=inputs[case['input_id']]
    return dict(case_id=case['case_id'],kind='attention',status='completed',error_code=None,
                **attention(a['q'],a['k'],a['v'],p['key_valid'],p['causal']))
