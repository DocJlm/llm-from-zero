import argparse,copy,math,random
from common import fresh,save,digest,file_sha
from reference import pick,support,attention,combine,to_csr,from_csr,checkpoint,restore,teacher_distribution,kl_teacher_student,softmax

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',required=True);a=ap.parse_args();out=fresh(a.output);rng=random.Random(140)
    records=[];errors=[];csr_cases=[]
    for qlens,klens,offsets in [([1,5,9],[1,5,9],[0,0,0]),([2,3],[11,17],[9,14]),([7,4,1],[7,4,1],[0,0,0])]:
        for bs in [1,4,8]:
            for topk in [1,2,4]:
                scores=[[[[rng.uniform(-10,10) for _ in range(klens[b])] for _ in range(qlens[b])] for g in range(2)] for b in range(len(qlens))]
                sel=[[[pick(row,q+offsets[b],bs,topk) for q,row in enumerate(gs)] for gs in batch] for b,batch in enumerate(scores)]
                c=to_csr(sel,qlens,klens,offsets,bs,topk);recovered=from_csr(c);assert recovered==sel and restore(checkpoint(c))==c
                csr_cases.append(c)
                for b,batch in enumerate(scores):
                    for g,queries in enumerate(batch):
                        for q,index_scores in enumerate(queries):
                            ids=support(sel[b][g][q],q+offsets[b],bs)
                            assert ids and max(ids)<=q+offsets[b] and len(ids)==len(set(ids))
                            for head in range(2):
                                logits=[rng.uniform(-15,15) for _ in index_scores];v=[rng.uniform(-5,5) for _ in logits]
                                o,z=attention(logits,v,ids);parts=[attention(logits,v,support([block],q+offsets[b],bs)) for block in sel[b][g][q]]
                                merged,mz=combine(parts);errors.extend([abs(o-merged),abs(z-mz)])
                                # Independent explicit selected-mask reference, with one global denominator.
                                m=max(logits[j] for j in ids);den=sum(math.exp(logits[j]-m) for j in ids)
                                direct=sum(math.exp(logits[j]-m)*v[j] for j in ids)/den
                                assert abs(o-direct)<1e-12
                records.append({'q_lengths':qlens,'kv_lengths':klens,'offsets':offsets,'block_size':bs,'topk':topk,'CSR_sha256':digest(c)})
    assert max(errors)<1e-10
    # Query identities must remain local to their own batch even with equal IDs.
    case=csr_cases[4];bad=[]
    for name in ['sha','row_order','bool_row','duplicate_query','out_of_batch_query','nonmonotone_ptr','missing_current','bad_offset','extra_key']:
        e=checkpoint(copy.deepcopy(case));c=e['state']
        if name=='sha':e['sha256']='0'*64
        elif name=='row_order':c['row_keys'][0],c['row_keys'][1]=c['row_keys'][1],c['row_keys'][0]
        elif name=='bool_row':c['row_keys'][0][0]=False
        elif name=='duplicate_query':
            g=0;j=next(j for j in range(len(c['row_keys'])) if c['row_ptr'][g][j+1]-c['row_ptr'][g][j]>=2)
            start=c['row_ptr'][g][j];c['query_indices'][g][start+1]=c['query_indices'][g][start]
        elif name=='out_of_batch_query':c['query_indices'][0][0]=999
        elif name=='nonmonotone_ptr':c['row_ptr'][0][1]=-1
        elif name=='missing_current':
            c['query_indices'][0]=[];c['row_ptr'][0]=[0]*len(c['row_ptr'][0])
        elif name=='bad_offset':c['offsets'][0]=999
        else:c['extra']=1
        if name!='sha':e['sha256']=digest(c)
        try:restore(e)
        except ValueError:bad.append(name)
        else:raise AssertionError('accepted bad checkpoint')
    heads=[[math.log(.8),math.log(.1),math.log(.1)],[math.log(.1),math.log(.2),math.log(.7)]]
    target=teacher_distribution(heads,[0,1]);assert abs(target[0]-11/18)<1e-14
    z=[-.4,.2];p=softmax(z);fd=[]
    for i in range(2):
        l=z.copy();r=z.copy();l[i]-=1e-6;r[i]+=1e-6
        d=(kl_teacher_student(target,r)-kl_teacher_student(target,l))/2e-6
        fd.append(abs(d-(p[i]-target[i])))
    assert max(fd)<1e-8
    save(out/'csr-example.json',checkpoint(case))
    save(out/'results.json',{'passed':True,'CSR_scenarios':len(records),'scenarios':records,'attention_combine_comparisons':len(errors)//2,'max_absolute_error':max(errors),'KL_gradient_errors':fd,'teacher_distribution':target,'corruption_rejections':bad,'scope':'standard library scalar/reference andstrictCSR only;noGPU ormodel','source_sha256':file_sha(__file__)})
    print({'passed':True,'CSR_scenarios':len(records),'attention_comparisons':len(errors)//2,'max_error':max(errors),'negative':len(bad)})
if __name__=='__main__':main()
