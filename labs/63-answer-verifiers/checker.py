"""A deliberately small numeric-answer contract, not a general math judge."""
from fractions import Fraction
import re
import unicodedata

# Full match matters: accepting just a numeric prefix would hide trailing text.
PAYLOAD = re.compile(
    r"(?P<number>[+-]?(?:[0-9]+/[0-9]+|[0-9]+(?:\.[0-9]+)?))"
    r"[ \t]*(?P<unit>[^\d\s+\-*/.]{0,8})"
)


def rational_string(value):
    """Keep saved arithmetic exact and readable: '4' or '1/2'."""
    return str(value)


def outcome(status, contract, **details):
    format_ok = status in ("correct", "incorrect")
    correct = status == "correct"
    correctness_reward = Fraction(contract["reward"]["correct"]) * correct
    format_reward = Fraction(contract["reward"]["format_ok"]) * format_ok
    return {
        "status": status,
        "format_ok": format_ok,
        "correct": correct,
        "reward": {
            "correctness": rational_string(correctness_reward),
            "format": rational_string(format_reward),
            "total": rational_string(correctness_reward + format_reward),
        },
        **details,
    }


def grade(task, text, contract):
    """Grade a complete string; the caller owns timeout/truncation metadata.

    Task metadata is trusted exercise configuration. Model output is only data.
    The parser neither evaluates expressions nor follows instructions in text.
    """
    if not isinstance(text, str):
        raise TypeError("grade expects a complete string, not missing output")
    limit = contract["max_text_chars"]
    if len(text) > limit:
        return outcome("too_long", contract, stage="raw_length", chars=len(text))
    normalized = unicodedata.normalize("NFKC", text)
    if len(normalized) > limit:
        return outcome("too_long", contract, stage="normalized_length", chars=len(normalized))

    lines = [line.strip() for line in normalized.splitlines() if line.strip()]
    final_lines = [i for i, line in enumerate(lines) if line.startswith("答案:")]
    if len(final_lines) > 1:
        return outcome("ambiguous", contract, final_line_count=len(final_lines))
    if not final_lines or final_lines[0] != len(lines) - 1:
        return outcome("format_error", contract, final_line_count=len(final_lines))

    payload = lines[-1][len("答案:"):].strip()
    match = PAYLOAD.fullmatch(payload)
    if match is None:
        return outcome("invalid_number", contract, reason="unsupported_payload_syntax")
    number_text = match["number"]
    if sum(c in "0123456789" for c in number_text) > contract["max_numeric_digits"]:
        return outcome("invalid_number", contract, reason="numeric_digit_bound")
    try:
        # Length and grammar have been checked before Fraction sees the text.
        value = Fraction(number_text)
    except (ValueError, ZeroDivisionError):
        return outcome("invalid_number", contract, reason="not_a_finite_rational")
    unit = match["unit"]
    if unit not in task["units"]:
        return outcome("unit_mismatch", contract, value=str(value), unit=unit)

    factor = Fraction(task["units"][unit])
    gold = Fraction(task["gold"])
    atol, rtol = Fraction(task["atol"]), Fraction(task["rtol"])
    if factor <= 0 or atol < 0 or rtol < 0:
        raise ValueError("task requires positive conversion and nonnegative tolerances")
    converted = value * factor
    error = abs(converted - gold)
    threshold = atol + rtol * abs(gold)
    status = "correct" if error <= threshold else "incorrect"
    return outcome(
        status, contract, value=str(value), unit=unit,
        converted=str(converted), gold=str(gold),
        absolute_error=str(error), threshold=str(threshold),
    )


def case_text(case):
    """Expand an explicitly authored long-input fixture, without sampling."""
    if "text" in case:
        return case["text"]
    repeat = case["text_repeat"]
    return repeat["prefix"] * repeat["count"] + repeat["suffix"]
