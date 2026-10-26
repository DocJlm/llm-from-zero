"""Original standard-library teaching mechanisms. See SOURCES.md for scope."""
from fractions import Fraction

def integer(value,low,high,label):
    if type(value) is not int or not low<=value<=high:raise ValueError(label)

def vision_budget(fps=2,frameTokens=640,overhead=0,seconds=120,phaseMs=0,eventStartMs=280,eventDurationMs=80,budget=81920):
    if type(fps) is not int or fps not in [1,2,5]:raise ValueError('fps')
    if type(frameTokens) is not int or frameTokens not in [640,512,384,256,160,128]:raise ValueError('frame tokens')
    integer(overhead,0,16,'overhead');integer(seconds,1,600,'seconds');integer(budget,1,1000000,'budget')
    integer(eventDurationMs,1,1000,'duration');integer(eventStartMs,0,1000-eventDurationMs,'event start')
    period=1000//fps;integer(phaseMs,0,period-1,'phase')
    planned=list(range(phaseMs,seconds*1000,period))
    cost=frameTokens+overhead;capacity=budget//cost;kept=planned[:capacity]
    samples=[{'timeMs':t,'hit':eventStartMs<=t<eventStartMs+eventDurationMs} for t in kept if t<1000]
    return {'perFrame':cost,'requestedFrames':len(planned),'maximumFrames':capacity,'keptFrames':len(kept),
      'tokensNeeded':cost*len(planned),'tokensUsed':cost*len(kept),'allPlannedFramesFit':len(kept)==len(planned),
      'lastKeptTimeMs':kept[-1] if kept else None,'eventStartMs':eventStartMs,'eventEndMs':eventStartMs+eventDurationMs,
      'firstSecond':samples,'hitTimesMs':[p['timeMs'] for p in samples if p['hit']]}

def mask_grid(mode,same_document=True):
    if mode not in ['image','video'] or type(same_document) is not bool:raise ValueError('mask configuration')
    if not same_document:return [[0]*14 for _ in range(14)]
    groups=([('text',0,3),('noise',3,5),('clean',5,7),('vit',7,9),('text',9,12),('noise',12,14)]
            if mode=='image' else [('text',0,4),('video',4,8),('text',8,10),('video',10,14)])
    rows=[]
    for q in range(14):
        visible=set(range(q+1))
        for kind,start,stop in groups:
            if kind!='text' and start<=q<stop:visible.update(range(start,stop))
        for kind,start,stop in groups:
            if kind=='noise' and not start<=q<stop:visible.difference_update(range(start,stop))
        rows.append([int(k in visible) for k in range(14)])
    return rows

def flow_schedule(points=50,shift=3,lowerPercent=40):
    integer(points,2,200,'time points');integer(shift,1,8,'shift');integer(lowerPercent,0,99,'CFG lower')
    rows=[]
    for i in range(points):
        base=Fraction(points-1-i,points-1)
        t=shift*base/(1+(shift-1)*base)
        update=i+1<points
        rows.append({'index':i,'numerator':t.numerator,'denominator':t.denominator,'t':float(t),
                     'update':update,'guided':update and t>Fraction(lowerPercent,100)})
    updates=points-1;guided=sum(x['guided'] for x in rows)
    return {'points':points,'shift':shift,'lowerPercent':lowerPercent,'updates':updates,'guidedUpdates':guided,
            'textConditionForwards':updates+guided,'twoConditionForwards':updates+2*guided,'rows':rows}
