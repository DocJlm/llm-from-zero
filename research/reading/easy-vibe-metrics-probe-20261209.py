"""Arithmetic and boundary examples for the translated chapters. Local examples, no upstream execution."""
import json
from pathlib import Path


def storage():
    rows = 100_000_000 // 100 * 365 * 5
    payload = rows * 100
    cases = {n: [rule for rule, hit in (("push", n < 10000), ("pull", n > 10000)) if hit]
             for n in (9999, 10000, 10001)}
    assert payload == 182_500_000_000 and cases == {9999:["push"], 10000:[], 10001:["pull"]}
    return dict(days=365*5, records=rows, bytes_per_record=100, raw_bytes=payload, decimal_GB=payload/1e9,
                GiB=payload/2**30, one_fifth_decimal_GB=payload/5e9, threshold_branches=cases)


def lineage():
    # Same valid-looking input type. The upstream unit changes while a consumer still expects minor units.
    old = [{"id":"A","amount":1200}, {"id":"B","amount":800}]
    new = [{"id":"A","amount":12}, {"id":"B","amount":8}]
    def total(rows, unit_scale):
        assert len({r["id"] for r in rows}) == len(rows)
        assert all(isinstance(r["amount"], int) and r["amount"] > 0 for r in rows)
        return sum(r["amount"] for r in rows)/unit_scale
    values = [total(old,100), total(new,100), total(new,1)]
    assert values == [20, 0.2, 20]
    events = [("A","view"), ("A","view"), ("B","view"), ("B","send"), ("C","view")]
    active = {u for u, _ in events}
    sent = {u for u, e in events if e == "send"}
    assert len(events) == 5 and len(active) == 3 and len(sent) == 1
    return dict(before=old, after=new, denominator_before=100, denominator_after=1,
                reported=[dict(input_unit=u, divisor=d, total=v) for (u,d),v in zip(
                   [("minor",100),("major",100),("major",1)], values, strict=True)],
                one_month_events=events, unique_any_event=sorted(active), unique_send=sorted(sent))


if __name__ == "__main__":
    result = dict(scope="Exact arithmetic under stated assumptions and two invented counterexamples. No services or components.",
                  system_design=storage(), data_governance=lineage())
    print(json.dumps(result, indent=2))
