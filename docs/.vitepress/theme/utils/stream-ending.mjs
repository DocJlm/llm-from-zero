// A single archived text stream, with two independent endings varied on loopback.
export function streamEnding(blank, zero) {
  if (typeof blank !== 'boolean' || typeof zero !== 'boolean') throw new TypeError('Choose both endings')
  return {
    bytes: blank ? 31593 : 31592,
    events: blank ? 130 : 129,
    status: !zero ? 'client_error' : blank ? 'completed_length' : 'incomplete',
    why: !zero
      ? 'HTTP 少了零长度块。先查传输，即使读到停止原因也要记下读取错误。'
      : blank
        ? '两层都已收齐。模型用完了输出预算，还要检查文字是否写完、计算是否正确。'
        : 'HTTP 正常结束，最后一行却缺少分隔事件的空行。解析器不会替它补齐。'
  }
}
