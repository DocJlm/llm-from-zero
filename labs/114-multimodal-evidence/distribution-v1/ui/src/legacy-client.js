export const makeId = (prefix) => `${prefix}-${crypto.randomUUID()}`
export const requestObject = (kind, fields) => ({ schema_version: 'lab96.v1', kind, ...fields })

export function createClient(getToken) {
  return async function api(path, body) {
    if (!path.startsWith('/api/')) throw new Error('无效的本地接口路径')
    const sentToken = getToken()
    const response = await fetch(path, {
      method: body === undefined ? 'GET' : 'POST',
      headers: { Authorization: `Bearer ${sentToken}`, ...(body === undefined ? {} : { 'Content-Type': 'application/json; charset=utf-8' }) },
      body: body === undefined ? undefined : JSON.stringify(body),
      cache: 'no-store', redirect: 'error', credentials: 'omit',
    })
    const value = await response.json()
    if (getToken() !== sentToken) {
      const error = new Error('连接已变化，请重新加载。'); error.code = 'connection_changed'; throw error
    }
    if (!response.ok) {
      const error = new Error(value.message || '本地程序没有接受这个请求。')
      error.code = value.error_code
      error.correlation = value.correlation_id
      throw error
    }
    return value
  }
}

export const statusLabels = { queued: '排队中', running: '处理中', completed: '检查完成', failed: '未完成', cancelled: '已取消', interrupted: '已中断' }
export const reviewLabels = { unreviewed: '语义待审', not_applicable: '不适用', supported: '支持', partial: '部分支持', unsupported: '不支持', unknown: '无法判断' }
export const stageLabels = { request: '接收问题', allowed_view: '核对范围', retrieve: '检索原文', pack: '组装材料', tokenize: '分词预检', generate: '等待生成', extract: '提取原文', replay: '固定响应重放', check: '逐层检查', persist: '记录草稿', recovery: '恢复记录' }
export const errorLabels = {
  deadline: '这次尝试超过了总等待时限。', cancelled: '本地接收已取消。', parent_interrupted: '上次程序中断，保留了已记录的部分。',
  backend_not_configured: '尚未配置本地模型，可以先使用原文摘录。', no_evidence: '当前资料没有匹配片段，未发送模型生成请求。',
  input_budget: '材料超过输入预算，未发送生成请求。', backend_not_sent: '未能连接本地模型，生成请求尚未发送。',
  tokenize_not_sent: '分词预检无法连接，生成请求尚未发送。', backend_incomplete: '响应没有完整收到，保留了实际到达的原件。',
  backend_length: '模型因长度限制结束，没有得到可保存的完整候选。', backend_outcome_unknown: '生成请求可能已提交，结果暂时无法确认。',
  source_stale: '资料版本已更新，请重新计算后再保存。', source_forbidden: '资料范围已变化，原内容已隐藏。',
  candidate_schema: '候选不符合回答结构，未生成可保存草稿。', worker_protocol: '本地通信检查失败，请展开诊断原件。',
}
