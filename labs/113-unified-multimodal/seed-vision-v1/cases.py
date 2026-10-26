from itertools import product

def inputs(f):
    if f['schema']!='seed-vision-fixtures-v1':raise ValueError('fixture schema')
    b=f['budget'];budgets=[]
    for fps,tokens,seconds,overhead,start,phase in product(b['fps'],b['frame_tokens'],b['seconds'],b['overhead'],b['event_start_ms'],b['phase']):
        if phase not in ['zero','event_center']:raise ValueError('phase preset')
        p=0 if phase=='zero' else (start+b['event_duration_ms']//2)%(1000//fps)
        budgets.append({'id':f'{fps}/{tokens}/{seconds}/{overhead}/{start}/{phase}',
          'params':{'fps':fps,'frameTokens':tokens,'seconds':seconds,'overhead':overhead,'eventStartMs':start,
                    'eventDurationMs':b['event_duration_ms'],'phaseMs':p,'budget':b['token_budget']}})
    masks=[{'id':f'{mode}/{same}','mode':mode,'same_document':same} for mode,same in product(f['mask']['modes'],f['mask']['same_document'])]
    schedules=[{'id':f'{n}/{s}/{lo}','params':{'points':n,'shift':s,'lowerPercent':lo}}
               for n,s,lo in product(f['flow']['points'],f['flow']['shift'],f['flow']['lower_percent'])]
    return {'budgets':budgets,'masks':masks,'schedules':schedules}

SOURCE_FILES=['README.md','DESIGN.md','SOURCES.md','LICENSE.md','fixtures.json','mechanisms.py','cases.py','run.py','verify_saved.py']
