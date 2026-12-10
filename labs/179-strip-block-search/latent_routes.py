"""Run a four-coordinate MoE example using only the Python standard library."""
from itertools import product


def relu_squared(x):
    return max(0, x) ** 2


def route(x):
    # Compare two full-width linear scores. The first score wins a tie.
    return int(x[2] > x[0])


def layer(x):
    expert = route(x)
    a, b = x[:2]
    if expert == 0:
        p, q = relu_squared(a), relu_squared(b)
    else:
        p, q = relu_squared(b), relu_squared(a - b)
    # The first three outputs come from the up-projection. The shared path copies x[3].
    return (p, q, p - q, x[3])


def dispatch_by_expert(inputs):
    # Group jobs by destination, then put each result back at its original token position.
    result = [None] * len(inputs)
    for expert in (0, 1):
        for token, x in enumerate(inputs):
            if route(x) != expert:
                continue
            z = x[:2]
            intermediate = z if expert == 0 else (z[1], z[0] - z[1])
            u, v = map(relu_squared, intermediate)
            result[token] = (u, v, u - v, x[3])
    return result


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O to keep the checks enabled.")
    examples = [(2, 1, 0, 0), (2, 1, 3, 4), (2, 1, 3, 5)]
    assert list(map(layer, examples)) == [(4, 1, 3, 0), (1, 1, 0, 4), (1, 1, 0, 5)]
    for x in examples:
        print(x, "->", x[:2], "expert", route(x), "->", layer(x))
    grid = list(product((-1, 0, 1, 2), repeat=4))
    assert dispatch_by_expert(grid) == list(map(layer, grid))
    print("checked", len(grid), "full-width inputs")
