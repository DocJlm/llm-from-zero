"""Local expressions and a hypothetical service, without executing upstream snippets."""
import json
import sys


def numeric_cases():
    try:
        "7" + 2
    except TypeError as exc:
        rejected = type(exc).__name__
    else:
        raise AssertionError("Unexpected successful concatenation")
    mixed = 7 + 2.5
    def twice(number: int) -> int:
        return number + number
    repeated = twice("7")
    assert mixed == 9.5 and isinstance(mixed, float) and repeated == "77"
    return dict(python=sys.version.split()[0], string_plus_int=rejected, int_plus_float=mixed,
                result_type=type(mixed).__name__, annotated_int_called_with_string=repeated)


def latency():
    # One serial request at a time. No queueing, parallelism, or measured network.
    def average(hits):
        return (hits * 102 + (100-hits)*105)/100
    assert average(80)==102.6 and average(90)==102.3
    return dict(scope="Hypothetical sequential requests, no benchmark", requests=100, fixed_ms=100,
                hit_extra_ms=2, miss_extra_ms=5, mean_80_hits_ms=average(80), mean_90_hits_ms=average(90),
                speedup=average(80)/average(90))


if __name__ == "__main__":
    print(json.dumps(dict(expressions=numeric_cases(), cache=latency()), indent=2))
