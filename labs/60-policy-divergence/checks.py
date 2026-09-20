"""One execution of the 28 mathematical/protocol checks, without optimization."""
import mechanisms
import oracle


def run(fixture):
    observations = mechanisms.measure(fixture)
    expected = oracle.expected(fixture)
    differences = oracle.difference_records(fixture, observations)
    checks = oracle.core_checks(observations, expected, differences)
    return observations, differences, checks
