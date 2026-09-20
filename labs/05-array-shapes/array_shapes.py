"""把三条原创练习记录转换成数值表，检查形状并应用手工线性规则。"""

import numpy as np


FEATURE_NAMES = ("question_count", "correct")
RECORDS = [
    {"id": "r001", "learner": "小林", "question_count": 10, "correct": 8},
    {"id": "r002", "learner": "小周", "question_count": 10, "correct": 6},
    {"id": "r003", "learner": "小陈", "question_count": 5, "correct": 4},
]


def feature_matrix(records):
    """返回行编号与 float64 表；空输入保留 (0, 2)，不修改输入记录。"""
    if not isinstance(records, list):
        raise TypeError("records 必须是记录列表")
    row_ids = []
    rows = []
    seen = set()
    for position, record in enumerate(records, start=1):
        if not isinstance(record, dict):
            raise TypeError(f"第 {position} 条记录必须是字典")
        for key in ("id", "learner", *FEATURE_NAMES):
            if key not in record:
                raise ValueError(f"第 {position} 条记录缺少 {key}")
        for key in ("id", "learner"):
            if not isinstance(record[key], str) or not record[key].strip():
                raise ValueError(f"第 {position} 条记录的 {key} 必须是非空文本")
        if record["id"] in seen:
            raise ValueError(f"记录编号重复：{record['id']}")
        questions = record["question_count"]
        correct = record["correct"]
        # bool 在 Python 中是 int 的子类，这里的题数不接受布尔值。
        if type(questions) is not int or type(correct) is not int:
            raise TypeError(f"第 {position} 条记录的题数必须是整数")
        if questions <= 0 or not 0 <= correct <= questions:
            raise ValueError(f"第 {position} 条记录的题目数或答对数不合法")
        # 明确教学程序的转换边界，避免超大整数转为 float64 后悄悄改值。
        if questions > 2**53:
            raise ValueError("教学数组只接受不超过 2**53 的题目数")
        seen.add(record["id"])
        row_ids.append(record["id"])
        rows.append([questions, correct])
    return row_ids, np.array(rows, dtype=np.float64).reshape(len(rows), 2)


def _check_array(array, name, ndim):
    """本实验只接受有限的实数 NumPy 数组，不隐式解析字符串。"""
    if not isinstance(array, np.ndarray):
        raise TypeError(f"{name} 必须是 NumPy 数组")
    if array.ndim != ndim:
        raise ValueError(f"{name} 需要 {ndim} 个轴，实际为 {array.shape}")
    if array.dtype.kind not in "fiu":
        raise TypeError(f"{name} 需要实数类型，实际为 {array.dtype}")
    if not np.isfinite(array).all():
        raise ValueError(f"{name} 不能含无穷或无效数值")


def paired_difference(predicted, actual):
    """逐条记录相减；允许同形的一维数组或列数组，不接受广播组合。"""
    if not isinstance(predicted, np.ndarray) or not isinstance(actual, np.ndarray):
        raise TypeError("预测与实际值都必须是 NumPy 数组")
    if predicted.ndim not in (1, 2):
        raise ValueError("预测需要一维数组或二维列数组")
    _check_array(predicted, "predicted", predicted.ndim)
    _check_array(actual, "actual", predicted.ndim)
    if predicted.shape != actual.shape:
        raise ValueError(f"必须逐条对应：{predicted.shape} 与 {actual.shape} 不同")
    if predicted.ndim == 2 and predicted.shape[1] != 1:
        raise ValueError("二维差值接口只接受一列")
    return predicted.astype(np.float64) - actual.astype(np.float64)


def matmul_by_loops(left, right):
    """逐元素公式的二维实现，供手算对照；不是性能实现。"""
    _check_array(left, "left", 2)
    _check_array(right, "right", 2)
    if left.shape[1] != right.shape[0]:
        raise ValueError("左边的列数必须等于右边的行数")
    # 先转 float64，避免两个整数先在原 dtype 中相乘而溢出。
    left = left.astype(np.float64)
    right = right.astype(np.float64)
    output = np.zeros((left.shape[0], right.shape[1]), dtype=np.float64)
    for i in range(left.shape[0]):
        for k in range(right.shape[1]):
            for j in range(left.shape[1]):
                output[i, k] += left[i, j] * right[j, k]
    return output


def linear_map(X, W, bias):
    """X:(n,d), W:(d,m), bias:(m,) -> (n,m)，包括偏置的仿射映射。"""
    _check_array(X, "X", 2)
    _check_array(W, "W", 2)
    _check_array(bias, "bias", 1)
    if X.shape[1] != W.shape[0]:
        raise ValueError("输入特征数与权重行数不同")
    if W.shape[1] != bias.shape[0]:
        raise ValueError("偏置必须为每个输出提供一个数")
    return X.astype(np.float64) @ W.astype(np.float64) + bias.astype(np.float64)


def main():
    row_ids, X = feature_matrix(RECORDS)
    print("行编号：", row_ids)
    print("特征顺序：", FEATURE_NAMES)
    print("X.shape：", X.shape)
    print("错题数：", X[:, 0] - X[:, 1])
    print("答对比例：", X[:, 1] / X[:, 0])
    print("每列均值：", np.round(X.mean(axis=0), 6))

    predicted = np.array([[7], [5], [4]], dtype=np.float64)
    actual = X[:, 1]
    print("未经检查相减的形状：", (predicted - actual).shape)
    try:
        paired_difference(predicted, actual)
    except ValueError:
        print("接口检查：已拒绝混用 (3, 1) 与 (3,)")
    print("逐条相减：", paired_difference(predicted[:, 0], actual))

    A = np.array([[1, 2, 3], [4, 5, 6]], dtype=np.float64)
    B = np.array([[1, 1], [1, 2], [1, 3]], dtype=np.float64)
    expected = np.array([[6, 14], [15, 32]], dtype=np.float64)
    C = matmul_by_loops(A, B)
    np.testing.assert_allclose(C, expected, rtol=0, atol=1e-12)
    np.testing.assert_allclose(A @ B, expected, rtol=0, atol=1e-12)
    print("2×3 乘 3×2：", C.tolist())

    W = np.array([[1, 0], [-1, 1]], dtype=np.float64)
    bias = np.array([1, 0], dtype=np.float64)
    print("错题数加 1、答对数：", linear_map(X, W, bias).tolist())
    print("权重与偏置个数：", W.size + bias.size)


if __name__ == "__main__":
    main()
