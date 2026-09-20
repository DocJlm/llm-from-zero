"""Record the root reader's completed, explicitly bounded reading and arithmetic."""
from pathlib import Path
import hashlib
import json
from fractions import Fraction

ROOT = Path(__file__).resolve().parents[1]
PDF = ROOT / '.references/linear-state/linear-transformers-v3'
REPO = ROOT / '.references/linear-state/fast-transformers'
COMMIT = '2ad36b97e64cb93862937bd21fcc9568d989561f'

def fingerprint(file):
    return {'path': file.relative_to(ROOT).as_posix(), 'bytes': file.stat().st_size,
            'sha256': hashlib.sha256(file.read_bytes()).hexdigest()}

def main():
    observations = [
        '摘要速度需回实验协议；引言不能作为通用速度倍率。',
        '相关工作区分权重压缩、上下文扩展与复杂度变化；引用未记被引全文。',
        '式1至6核映射维度与结合律；有限映射不是精确指数核的有限通用表示。',
        '式7至15包含分母状态、前缀状态和反向累加；固定累加器不等于训练总内存固定。',
        '式16至20及算法1已读；算法输出只含分子，归一化梯度需另外处理。',
        '图1随N改变batch并报告每样本；图2横轴梯度步，中途softmax更低不等于全程相同。',
        'MNIST固定epoch与CIFAR固定时间/不同训练batch；表1表2不脱离协议横比。',
        '图3图4条件补全与无条件采样分开；表3线性更快但PER高于softmax。',
        '致谢及参考文献第一部分全文文字；不扩大为被引原文已读。',
        '参考文献后半全文文字；未逐一访问参考文献。',
        '附录A逐元素Q导数只同位置，K/V涵盖全部后续分子输出。',
        '图5横轴epoch/墙钟区分；附录C.1添加带KV cache的softmax基线。',
        '表4/5原图核列，batch1缓存GPU延迟70.4对61.3；近6.6不是该同列比值。',
        '图6四方法MNIST网格，LSH重复形态可见；有限展示不能代替多样性统计。',
        '图7六列补全/原图对照，同一遮挡输入支持多种续接。',
        '图8CIFAR无条件网格，不将肉眼印象替代总体指标。',
        '图9遮挡、四方法补全与原图六列全幅已看，不当本项目生成。',
    ]
    viewed = set(range(3, 9)) | set(range(11, 18))
    rows = []
    for page, note in enumerate(observations, 1):
        record = {'reader': '/root', 'date': '2026-09-20', 'kind': 'paper_page',
                  'url': 'https://arxiv.org/pdf/2006.16236v3', 'page': page,
                  'status': 'full_page_text_read', 'observation': note,
                  'text': fingerprint(PDF / f'page-{page:03}.txt')}
        if page in viewed:
            record['visual'] = fingerprint(PDF / f'page-{page:03}.png')
            record['visual_status'] = 'full_rendered_page_viewed'
        rows.append(record)
    code = {
        'attention/linear_attention.py': '非因果聚合、all_ones mask合同、key padding与eps。',
        'attention/causal_linear_attention.py': '下三角合同、K cumsum分母、扩展分子及eps；不支持任意块mask。',
        'recurrent/attention/self_attention/linear_attention.py': '状态S/Z先更新再读、形状与grad_fn原地分支；无通用文档mask。',
        'feature_maps/base.py': 'ELU+1及feature map重采样接口，默认无操作。',
        'causal_product/__init__.py': 'autograd保留QKV、CPU/CUDA导入与输出dtype未显式继承。',
        'causal_product/causal_product_cpu.cpp': '正向分子、正向Q梯度/逆向KV梯度，固定float访问器。',
        'recurrent/_utils.py': 'memory向state兼容与弃用提示。',
    }
    for name, note in code.items():
        file = REPO / 'fast_transformers' / name
        rows.append({'reader': '/root', 'date': '2026-09-20', 'kind': 'source_file',
                     'url': f'https://github.com/idiap/fast-transformers/blob/{COMMIT}/fast_transformers/{name}',
                     'commit': COMMIT, 'status': 'full_file_read_not_executed',
                     'lines': len(file.read_text(encoding='utf-8').splitlines()),
                     'observation': note, **fingerprint(file)})
    output = ROOT / 'research/reading/linear-state-source-records.jsonl'
    with output.open('x', encoding='utf-8') as stream:
        stream.writelines(json.dumps(row, ensure_ascii=False) + '\n' for row in rows)
    values = {'cifar_throughput_linear_over_cached': Fraction('17.85') / Fraction('.32'),
              'cifar_batch1_gpu_softmax_over_linear': Fraction('300.1') / Fraction('61.3'),
              'cifar_batch1_gpu_cached_over_linear': Fraction('70.4') / Fraction('61.3'),
              'cifar_cross_device_possible_text_ratio': Fraction('300.1') / Fraction('45.1'),
              'speech_epoch_time_ratio': Fraction(2711, 824)}
    result = {'scope': 'Arithmetic from published tables; no throughput measurement or upstream execution.',
              'paper': fingerprint(PDF / 'source.pdf'),
              'values': {key: {'fraction': str(value), 'decimal': float(value)} for key, value in values.items()}}
    with (ROOT / 'research/reading/linear-state-source-arithmetic.json').open('x', encoding='utf-8') as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
    print(json.dumps({'reading_records': len(rows), **result}, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()
