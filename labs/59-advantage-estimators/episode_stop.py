"""Two prompts, one fixed draw order. Only the deliberately broken rules step past EOS."""
import argparse
import json

SHARED = (3, 8, 2, 6, 1, 5)
PROMPTS = (3, 6)
STEPS = (8, 2, 1, 5)
RULES = ("either", "limit", "past")


def trace(cap, rule, separate, playback=None):
    if type(cap) is not int or cap not in (1, 2, 3):
        raise ValueError("cap must be 1, 2 or 3")
    if rule not in RULES or type(separate) is not bool:
        raise ValueError("unknown rule or stream")
    if playback is not None and not (isinstance(playback, list) and 1 <= len(playback) <= 4):
        raise ValueError("expected a nonempty recording of up to four actions")
    common = iter(SHARED)
    questions = iter(PROMPTS) if separate else common
    draws = iter(STEPS) if separate else common
    first = next(questions)
    events = []
    while True:
        step = len(events) + 1
        action = "answer" if step == 1 else "EOS"
        if playback is not None and playback[step-1] != action:
            raise ValueError("unexpected action for this two-step exercise")
        draw = next(draws)
        done = action == "EOS"
        # A deliberately faulty scorer would keep paying for a repeated EOS.
        events.append(dict(step=step,draw=draw,action=action,reward=2 if done else 1,
                           after_eos=step>2,over_budget=step>cap))
        if playback is not None:
            stop = done or step==len(playback)
        elif rule=="either":
            stop = done or step>=cap
        elif rule=="limit":
            stop = step>=cap
        else:
            stop = step>cap
        if stop:
            break
    return dict(first=first,events=events,score=sum(e["reward"] for e in events),
                at_eos=len(events)==2,next_prompt=next(questions))


def compare(cap=3, rule="past", separate=False):
    collected = trace(cap,rule,separate)
    actions = [e["action"] for e in collected["events"]]
    replay = trace(cap,rule,separate,actions)
    proper = trace(cap,"either",separate)
    return dict(cap=cap,rule=rule,separate=separate,collected=collected,replay=replay,
                expected_steps=len(proper["events"]),expected_score=proper["score"],
                same_next=collected["next_prompt"]==replay["next_prompt"],
                within_budget=len(actions)<=cap,exact_end=collected["at_eos"])


def examples():
    return [compare(cap,rule,separate) for separate in (False,True)
            for cap in (1,2,3) for rule in RULES]


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cap",type=int,choices=(1,2,3),default=3)
    parser.add_argument("--rule",choices=RULES,default="past")
    parser.add_argument("--separate",action="store_true")
    parser.add_argument("--all",action="store_true",help="Print all 18 settings")
    args = parser.parse_args()
    data = examples() if args.all else compare(args.cap,args.rule,args.separate)
    print(json.dumps(data,indent=2))
