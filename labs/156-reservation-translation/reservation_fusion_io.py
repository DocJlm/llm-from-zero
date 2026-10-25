"""Input-only fusion serialization; candidate labels, provenance and scores are not features."""
from reservation_io import prompt
from reservation_candidates import validate_candidates,align_candidates

def fusion_prompt(row,candidates):
    validate_candidates(row,candidates)
    return prompt(row)+''.join('\n'+str(i+1)+':\n'+candidate['raw_response'] for i,candidate in enumerate(candidates['candidates']))

def encode_fusion(inputs,candidates,vocab,limit):
    records=align_candidates(inputs,candidates)
    return [vocab.encode(fusion_prompt(row,record),limit) for row,record in zip(inputs,records)]
