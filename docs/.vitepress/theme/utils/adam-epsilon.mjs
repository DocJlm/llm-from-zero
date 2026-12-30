// A single coordinate receives the same positive gradient from step 1 through t.
// Both moments start at zero. These are signed decrements for this step only.
export const gradients = [1e-8, 1e-6, 2]
export const times = [1, 10, 1000]
export const betas = [.99, .999]
export const policies = ['same', 'first', 'each']
export const epsilon = 1e-8
export const rate = .1

export function compareAdam(gradient, step, beta2, policy) {
  if (!gradients.includes(gradient) || !times.includes(step) ||
      !betas.includes(beta2) || !policies.includes(policy)) {
    throw new RangeError('请选择题目列出的梯度、步数、二阶矩系数和换算方法')
  }
  const q = Math.sqrt(1 - beta2 ** step)
  const input = epsilon * (policy === 'each' ? q : policy === 'first' ? Math.sqrt(1 - beta2) : 1)
  const effective = input / q
  const torch = rate * gradient / (gradient + epsilon)
  const other = rate * gradient / (gradient + effective)
  return { q, input, effective, torch, other, difference: Math.abs(torch - other) }
}
