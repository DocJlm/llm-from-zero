"""Independent standard-library loops: no torch, numpy or main-program import."""
import math


def rotate(vector, position, base, scale):
    answer=[]
    for pair in range(len(vector)//2):
        angle=position*base**(-2*pair/len(vector))/scale
        a,b=vector[2*pair:2*pair+2]
        answer.extend((a*math.cos(angle)-b*math.sin(angle),a*math.sin(angle)+b*math.cos(angle)))
    return answer


def calculate(inputs, weights, config, offset=0):
    batches,length,width=len(inputs),len(inputs[0]),len(inputs[0][0])
    heads,groups=config['query_heads'],config['kv_heads']
    kd,vd=config['key_width'],config['value_width']
    output=[]
    probabilities=[]
    for b in range(batches):
        rows=[]
        batch_prob=[[] for _ in range(heads)]
        for t in range(length):
            merged=[]
            for head in range(heads):
                group=head//(heads//groups)
                q=[math.fsum(inputs[b][t][j]*weights['q'][head*kd+c][j] for j in range(width)) for c in range(kd)]
                q=rotate(q,t+offset,config['rope_base'],config['rope_scale'])
                keys=[]
                values=[]
                for past in range(t+1):
                    k=[math.fsum(inputs[b][past][j]*weights['k'][group*kd+c][j] for j in range(width)) for c in range(kd)]
                    keys.append(rotate(k,past+offset,config['rope_base'],config['rope_scale']))
                    values.append([math.fsum(inputs[b][past][j]*weights['v'][group*vd+c][j] for j in range(width)) for c in range(vd)])
                scores=[math.fsum(a*b for a,b in zip(q,k))/math.sqrt(kd) for k in keys]
                exps=[math.exp(score-max(scores)) for score in scores]
                probs=[e/math.fsum(exps) for e in exps]
                batch_prob[head].append(probs+[0.0]*(length-t-1))
                merged.extend(math.fsum(probs[p]*values[p][c] for p in range(t+1)) for c in range(vd))
            rows.append([math.fsum(merged[j]*weights['o'][c][j] for j in range(heads*vd)) for c in range(width)])
        output.append(rows)
        probabilities.append(batch_prob)
    return output, probabilities


def flatten(value):
    if isinstance(value,list):
        for item in value:
            yield from flatten(item)
    else:
        yield value


def maximum_error(left,right):
    a,b=list(flatten(left)),list(flatten(right))
    if len(a)!=len(b):
        raise AssertionError('oracle result size mismatch')
    return max((abs(x-y) for x,y in zip(a,b)),default=0.0)
