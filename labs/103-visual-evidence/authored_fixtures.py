"""Construct clearly labeled author fixtures, never simulated model predictions."""
from copy import deepcopy

from evidence_eval import (HERE, ContractError, identity, make_header, read_json, require, sha)

CASES_SHA = 'c107706a22ca83f2d9303a06f2e6cdc9ccf7859ab53dac2abe5d486201972688'


def cases():
    path = HERE/'evaluation-cases-v1.json'
    require(sha(path.read_bytes()) == CASES_SHA, 'prior author cases changed')
    return read_json(path)


def make_fixture(name, materials, shards=1, reverse=False):
    require(name in ('oracle','always_yes','always_no','always_unknown','empty','mixed'), 'unknown author fixture')
    require(type(shards) is int and 1 <= shards <= len(materials['rows']), 'fixture shard count')
    declarations = cases()
    header = make_header(materials,'authored_fixture','fixture-'+name,dict(producer='Lab103 authored fixtures; no model executed',revision=identity(HERE/'authored_fixtures.py')['sha256'],settings=dict(fixture=name,author_cases_sha256=CASES_SHA,no_model=True)))
    packages = [dict(header=deepcopy(header),shard=dict(index=i,count=shards),predictions=[]) for i in range(shards)]
    mixed = next(x for x in declarations['aggregate'] if x['fixture']=='mixed')
    overrides = {x['id']:x for x in mixed['overrides']}
    for position,(reference,request) in enumerate(zip(materials['rows'],materials['registry'],strict=True)):
        if name=='empty' or name=='mixed' and reference['id'] in mixed['omit']:
            continue
        raw = name.removeprefix('always_') if name.startswith('always_') else str(reference['gold'])
        row = dict(**request,attempt=1,status='ok',raw_text=raw,finish_reason='stop',error=None)
        if name=='mixed' and row['id'] in overrides:
            row.update(overrides[row['id']])
        packages[position%shards]['predictions'].append(row)
    if reverse:
        for package in packages:
            package['predictions'].reverse()
        packages.reverse()
    return packages
