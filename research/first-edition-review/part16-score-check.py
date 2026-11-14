"""Recompute the two retrieval directions from saved CPU embeddings (NumPy only)."""
from pathlib import Path
import json
import numpy as np

HERE = Path(__file__).resolve().parent
RECORD = HERE/'part16-vision-record'
DATA = HERE.parents[1]/'labs/99-image-text-alignment/real-model-inputs/dataset.json'


def evaluate(matrix, query_ids, candidate_ids, positives, ks):
    ranks = [sorted(range(len(candidate_ids)),key=lambda j:(-float(row[j]),candidate_ids[j]))
             for row in matrix]
    summary = {}
    for k in ks:
        hits, recovered = 0, 0
        for q,order in zip(query_ids,ranks):
            count = sum((q,candidate_ids[j]) in positives for j in order[:k])
            hits += int(count>0)
            recovered += count
        summary[k] = dict(queries_hit=hits,queries=len(query_ids),positives_covered=recovered,positives=len(positives))
    return summary


def check():
    data = json.loads(DATA.read_bytes())
    images = [r['image_id'] for r in data['images']]
    captions = [r['caption_id'] for r in data['captions']]
    positive = {(r['image_id'],r['caption_id']) for r in data['positive_pairs']}
    pairs = json.loads((RECORD/'alignment.json').read_bytes())['models']
    result = {}
    for model in ['clip','siglip']:
        folder=RECORD/model
        meta=json.loads((folder/'score-check.json').read_bytes())
        control=json.loads((folder/'controls.json').read_bytes())
        assert images==meta['image_ids'] and captions==meta['caption_ids']
        with np.load(folder/'cpu-arrays.npz',allow_pickle=False) as a:
            image=a['raw_image'].astype(np.float64)
            text=a['raw_text'].astype(np.float64)
            unit=image/np.linalg.norm(image,axis=1,keepdims=True)
            other=text/np.linalg.norm(text,axis=1,keepdims=True)
            logits=unit@other.T*meta['multiplier']+meta['bias']
            np.testing.assert_allclose(logits,a['logits'],atol=meta['atol'],rtol=meta['rtol'])
            np.testing.assert_array_equal(a['logits'],pairs[model]['scores'])
            np.testing.assert_allclose(a['logits'][:2,:3],a['direct_logits'],atol=meta['atol'],rtol=meta['rtol'])
            def probability(x):
                if model=='siglip':return 1/(1+np.exp(-x))
                exp=np.exp(x-x.max(axis=1,keepdims=True))
                return exp/exp.sum(axis=1,keepdims=True)
            np.testing.assert_allclose(probability(logits),a['probability'],atol=1e-5,rtol=1e-4)
            dup=probability(np.column_stack([logits,logits[:,0]]))
            np.testing.assert_allclose(dup[:,0],control['red_circle_probability_after'],atol=1e-5,rtol=1e-4)
            # Use the saved FP32 scores and the protocol's ID tie rule for retrieval.
            scores=a['logits']
            result[model]=dict(image_to_text=evaluate(scores,images,captions,positive,[1,3]),
                               text_to_image=evaluate(scores.T,captions,images,{(t,i) for i,t in positive},[1,2,4]),
                               max_abs_rebuilt=float(abs(logits-scores).max()))
        with np.load(folder/'diagnostics.npz',allow_pickle=False) as a:
            vectors=a['template_vectors'].astype(np.float64)
            vectors/=np.linalg.norm(vectors,axis=1,keepdims=True)
            means=vectors.reshape(6,3,-1).mean(axis=1)
            proto=means/np.linalg.norm(means,axis=1,keepdims=True)
            np.testing.assert_allclose(proto,a['prototypes'],atol=1e-5,rtol=1e-4)
            np.testing.assert_allclose(unit@proto.T*meta['multiplier']+meta['bias'],control['template_logits'],atol=1e-5,rtol=1e-4)
    return result


if __name__=='__main__':
    print(json.dumps(check(),indent=2))
