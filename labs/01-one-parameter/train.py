"""One-parameter regression using only Python's standard library.

The two rows are constructed teaching data, not observations from a real study.
Run from the repository root:
    python labs/01-one-parameter/train.py --steps 4 --rate 0.1 --input 3
"""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import asdict, dataclass


DATA = ((1.0, 2.0), (2.0, 4.0))


def require_finite(value: float, name: str) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number")


def predict(weight: float, input_value: float) -> float:
    require_finite(weight, "weight")
    require_finite(input_value, "input")
    result = weight * input_value
    require_finite(result, "prediction")
    return result


@dataclass(frozen=True)
class State:
    weight: float
    loss: float
    gradient: float


def inspect(weight: float, data: tuple = DATA) -> State:
    require_finite(weight, "weight")
    if not data:
        raise ValueError("at least one training row is required")
    squared_errors = []
    derivatives = []
    for x, y in data:
        require_finite(x, "data input")
        require_finite(y, "data target")
        error = predict(weight, x) - y
        squared_error = error * error
        derivative = 2 * x * error
        require_finite(squared_error, "squared error")
        require_finite(derivative, "derivative")
        squared_errors.append(squared_error)
        derivatives.append(derivative)
    loss = sum(squared_errors) / len(data)
    gradient = sum(derivatives) / len(data)
    require_finite(loss, "loss")
    require_finite(gradient, "gradient")
    return State(weight, loss, gradient)


def step(weight: float, rate: float, data: tuple = DATA) -> State:
    require_finite(rate, "learning rate")
    if rate <= 0:
        raise ValueError("learning rate must be positive")
    before = inspect(weight, data)
    return inspect(weight - rate * before.gradient, data)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--steps", type=int, default=4, help="number of full-data updates, 0 to 10000")
    parser.add_argument("--rate", type=float, default=0.1, help="positive learning rate")
    parser.add_argument("--weight", type=float, default=0.0, help="initial weight")
    parser.add_argument("--input", type=float, default=3.0, help="a new nonnegative box count for inference")
    parser.add_argument("--json", action="store_true", help="emit an inspectable record instead of a table")
    args = parser.parse_args()
    try:
        if not 0 <= args.steps <= 10000:
            raise ValueError("steps must be between 0 and 10000")
        require_finite(args.rate, "learning rate")
        if args.rate <= 0:
            raise ValueError("learning rate must be positive")
        require_finite(args.input, "input")
        if args.input < 0:
            raise ValueError("this box-count example uses nonnegative inference inputs")
        states = [inspect(args.weight)]
        for _ in range(args.steps):
            states.append(step(states[-1].weight, args.rate))
        # Inference reuses the final weight. It does not append a training step.
        prediction = predict(states[-1].weight, args.input)
    except (ValueError, OverflowError) as error:
        parser.error(str(error))

    if args.json:
        record = {
            "schema_version": 1,
            "data_kind": "constructed_teaching_data",
            "data": [{"x": x, "y": y} for x, y in DATA],
            "config": {"initial_weight": args.weight, "learning_rate": args.rate, "steps": args.steps},
            "history": [{"step": index, **asdict(state)} for index, state in enumerate(states)],
            "inference": {"input": args.input, "prediction": prediction, "weight": states[-1].weight},
        }
        print(json.dumps(record, ensure_ascii=False, allow_nan=False, indent=2))
        return

    print("step       weight         loss     gradient")
    for index, state in enumerate(states):
        print(f"{index:4d} {state.weight:12.6f} {state.loss:12.6f} {state.gradient:12.6f}")
    print(f"inference: {states[-1].weight:.6f} * {args.input:g} = {prediction:.6f}")


if __name__ == "__main__":
    main()
