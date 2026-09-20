"""Small scalar loops for the analytic candidates, never used by Torch references."""
import math


def zeros(rows, columns):
    return [[0.0 for _ in range(columns)] for _ in range(rows)]


def transpose(matrix):
    return [list(row) for row in zip(*matrix)]


def matmul(left, right, sink, key):
    result = zeros(len(left), len(right[0]))
    sink[key] = result
    sink[key + "_complete"] = False
    for i in range(len(left)):
        for j in range(len(right[0])):
            for k in range(len(right)):
                result[i][j] += left[i][k] * right[k][j]
    sink[key + "_complete"] = True
    return result


def special(name, value, costs):
    counter = costs["candidate_scalar_math"][name]
    counter["attempted"] += 1
    result = {"sqrt": math.sqrt, "erf": math.erf, "exp": math.exp}[name](value)
    counter["completed"] += 1
    return result


def gelu_forward(u, sink, sqrt_two, costs):
    sink["H"], sink["cdf"] = zeros(len(u), len(u[0])), zeros(len(u), len(u[0]))
    sink["H_complete"] = sink["cdf_complete"] = False
    for i, row in enumerate(u):
        for j, value in enumerate(row):
            sink["cdf"][i][j] = 0.5 * (1.0 + special("erf", value / sqrt_two, costs))
            sink["H"][i][j] = value * sink["cdf"][i][j]
    sink["H_complete"] = sink["cdf_complete"] = True


def gelu_backward(u, cdf, dh, sink, normalizer, costs):
    sink["gelu_derivative"], sink["dU"] = zeros(len(u), len(u[0])), zeros(len(u), len(u[0]))
    sink["gelu_derivative_complete"] = sink["dU_complete"] = False
    for i, row in enumerate(u):
        for j, value in enumerate(row):
            derivative = cdf[i][j] + value * special("exp", -0.5 * value * value, costs) / normalizer
            sink["gelu_derivative"][i][j] = derivative
            sink["dU"][i][j] = dh[i][j] * derivative
    sink["gelu_derivative_complete"] = sink["dU_complete"] = True


def matrix_sum(parts, sink, key):
    result = zeros(len(parts[0]), len(parts[0][0]))
    sink[key] = result
    sink[key + "_complete"] = False
    for part in parts:
        for i, row in enumerate(part):
            for j, value in enumerate(row):
                result[i][j] += value
    sink[key + "_complete"] = True
    return result


def upstream(numerators, token_count):
    return [[value / token_count for value in row] for row in numerators]


def row_sum(matrix):
    return [sum(row[j] for row in matrix) for j in range(len(matrix[0]))]


def linear_loss(output, numerator, token_count):
    return sum(value * numerator[i][j] for i, row in enumerate(output)
               for j, value in enumerate(row)) / token_count
