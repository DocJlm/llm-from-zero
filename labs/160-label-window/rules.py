"""Search rules, not trained models; reads only token input to predict."""
from common import BASELINES

def predict(tokens, baseline):
    width = None if baseline=='full' else 1+2*(int(baseline[6:])-1)
    lower = 0 if width is None else max(0,len(tokens)-width)
    target = tokens[-2]
    # Reverse scan complete KEY VAL SEP records visible in the allowed suffix.
    for start in range(len(tokens)-6, max(0,lower-1), -3):
        if tokens[start]==target and tokens[start+2]==3:
            return tokens[start+1]
    return None

def predictions(problems):
    return [{'id':p['id'],'baseline':b,'prediction':predict(p['tokens'],b)}
            for b in BASELINES for p in problems]

def summarize(problems, answers, prediction_rows):
    gold = {a['id']:a['answer'] for a in answers}
    pred = {(r['baseline'],r['id']):r['prediction'] for r in prediction_rows}
    result = []
    for baseline in BASELINES:
        groups = [('all','all')]+list(dict.fromkeys((p['split'],p['stratum']) for p in problems))
        for split,stratum in groups:
            subset = [p for p in problems if split=='all' or (p['split'],p['stratum'])==(split,stratum)]
            correct = sum(pred[baseline,p['id']]==gold[p['id']] for p in subset)
            abstained = sum(pred[baseline,p['id']] is None for p in subset)
            worlds = {}
            for p in subset: worlds.setdefault(p['world'],[]).append(p['id'])
            pairs_correct = sum(all(pred[baseline,i]==gold[i] for i in ids) for ids in worlds.values())
            result.append({'baseline':baseline,'split':split,'stratum':stratum,'examples':len(subset),
                'correct':correct,'abstained':abstained,'wrong':len(subset)-correct-abstained,
                'accuracy':correct/len(subset),'worlds':len(worlds),'pairs_correct':pairs_correct,
                'pair_accuracy':pairs_correct/len(worlds)})
    return {'kind':'deterministic_rule_results_not_neural_scores','rows':result}
