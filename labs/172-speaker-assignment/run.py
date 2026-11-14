"""Compare transcript word order, speaker grouping and keyphrase recall on a parcel handoff."""
import argparse
from itertools import permutations
import json

REFERENCE = (('A', 'bring jade'), ('B', 'hold amber'), ('A', 'scan jade'), ('B', 'pack amber'))
CASES = ('exact', 'renamed', 'one-turn-moved', 'merged', 'split', 'word-omitted', 'wrong-term', 'extra-term')
TERMS = {'jade', 'amber'}
DISTRACTORS = {'opal'}


def candidate(case):
    turns = list(REFERENCE)
    if case == 'renamed':
        return [('Y' if speaker == 'A' else 'X', words) for speaker, words in turns]
    if case == 'one-turn-moved':
        turns[2] = ('B', turns[2][1])
    elif case == 'merged':
        turns = [('X', text) for _, text in turns]
    elif case == 'split':
        turns[2] = ('C', turns[2][1])
    elif case == 'word-omitted':
        turns[0] = ('A', 'bring')
    elif case == 'wrong-term':
        turns = [(s, t.replace('amber','opal')) for s, t in turns]
    elif case == 'extra-term':
        turns[-1] = ('B', 'pack amber opal')
    elif case != 'exact':
        raise ValueError('Unknown candidate')
    return turns


def distance(a, b):
    previous = list(range(len(b)+1))
    for i, word in enumerate(a, 1):
        current = [i]
        for j, other in enumerate(b, 1):
            current.append(min(current[-1]+1, previous[j]+1, previous[j-1]+(word != other)))
        previous = current
    return previous[-1]


def by_speaker(turns):
    streams = {}
    for speaker, text in turns:
        streams.setdefault(speaker, []).extend(text.split())
    return streams


def score(case):
    turns = candidate(case)
    ref = by_speaker(REFERENCE)
    hyp = by_speaker(turns)
    n = max(len(ref), len(hyp))
    rkeys = list(ref) + [None]*(n-len(ref))
    hkeys = list(hyp) + [None]*(n-len(hyp))
    matrix = [[distance(ref.get(r, []), hyp.get(h, [])) for h in hkeys] for r in rkeys]
    choices = [(sum(matrix[i][j] for i,j in enumerate(p)),p) for p in permutations(range(n))]
    errors, match = min(choices)
    ordered = [w for _, t in turns for w in t.split()]
    reference_words = [w for _, t in REFERENCE for w in t.split()]
    found = set(ordered)
    return dict(case=case, turns=turns, reference_labels=rkeys, candidate_labels=hkeys,
                cost_matrix=matrix, assignment=[(rkeys[i],hkeys[j]) for i,j in enumerate(match)],
                tied_best=sum(v == errors for v,_ in choices), speaker_errors=errors,
                plain_errors=distance(reference_words, ordered), reference_words=len(reference_words),
                target_types_recalled=sorted(TERMS & found), target_types=len(TERMS),
                distractor_types_present=sorted(DISTRACTORS & found))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--case', choices=CASES)
    args = parser.parse_args()
    print(json.dumps([score(k) for k in ([args.case] if args.case else CASES)], indent=2))
