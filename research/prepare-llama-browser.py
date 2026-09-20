"""Adapt the established article UI check to this eight-page integration."""
from pathlib import Path

root = Path(__file__).resolve().parents[1]
source = (root / 'research/check-olmo-topic-browser.py').read_text(encoding='utf-8')
source = source.replace('default=4216', 'default=4218')
source = source.replace("('models/olmo-history','papers/olmo-1','papers/olmo-2','labs/olmo-training','models/olmo-3','papers/olmo-3','labs/olmo-rl')", "('models/llama-history','models/llama-4','papers/llama-1','papers/llama-2','papers/code-llama','papers/llama-3','labs/llama-supervision','labs/llama-routing')")
source = source.replace('research/olmo-topic-browser-', 'research/llama-topic-browser-')
with (root / 'research/check-llama-topic-browser.py').open('x', encoding='utf-8', newline='\n') as stream:
    stream.write(source)
