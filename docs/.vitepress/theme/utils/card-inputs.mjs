const routes = [
  ['固定两项', false, false],
  ['只传卡号', true, false],
  ['只传版本', false, true],
  ['传入两项', true, true],
]

export function compareRequests(rows, card, version) {
  if (!['C01', 'C02'].includes(card) || !['card-v1', 'card-v2'].includes(version)) {
    throw new RangeError('请用练习中的卡号与版本')
  }
  return routes.map(([label, useCard, useVersion]) => {
    const card_id = useCard ? card : 'C01'
    const requested = useVersion ? version : 'card-v1'
    const hits = rows.filter(row => row.card_id === card_id && row.version === requested)
    if (hits.length !== 1) throw new Error('找不到唯一的查卡记录')
    const row = hits[0]
    const ignored = []
    if (card_id !== card) ignored.push('卡号')
    if (requested !== version) ignored.push('版本')
    const reason = {
      ok: '查到 C01',
      task_card_not_allowed: '卡号越界',
      task_version_mismatch: '版本不符',
    }[row.code]
    if (!reason) throw new Error('未识别的查卡结果')
    return { ...row, label, ignored, reason }
  })
}
