"""A finite-context language model for a controlled code infilling exercise."""
from collections import Counter, defaultdict
from dataclasses import dataclass
from hashlib import sha256
import ast
import math

BOS, PRE, SUF, MID, END = '<bos>', '<pre>', '<suf>', '<mid>', '<end>'
EVENTS = {'入库': '+', '退回仓库': '+', '出库': '-', '领走': '-'}
FORMATS = ('ar', 'psm', 'spm')


@dataclass(frozen=True)
class Card:
    parent: int
    event: str
    amount: int

    @property
    def symbol(self):
        return EVENTS[self.event]

    @property
    def prefix(self):
        return ['def ', 'stock_', *f'{self.parent:02}', '(count):\n    return ', 'count', ' ']

    @property
    def suffix(self):
        return [' ', str(self.amount), '\n# ', self.event]


def split_parents():
    parents = sorted(range(72), key=lambda n: sha256(f'stock-fim-v1:{n}'.encode()).digest())
    return {'train': parents[:48], 'dev': parents[48:60], 'test': parents[60:]}


def cards(parents):
    return [Card(parent, event, parent % 9 + 1) for parent in parents for event in EVENTS]


def prompt(card, mode):
    if mode == 'ar':
        return [BOS, *card.prefix]
    if mode == 'psm':
        return [BOS, PRE, *card.prefix, SUF, *card.suffix, MID]
    if mode == 'spm':
        return [BOS, PRE, SUF, *card.suffix, MID, *card.prefix]
    raise ValueError(f'Unknown input format: {mode}')


def sequence(card, mode):
    tokens = prompt(card, mode) + [card.symbol]
    if mode == 'ar':
        tokens.extend(card.suffix)
    return tokens + [END]


class Counts:
    """Next-token counts with longest observed context backoff and additive smoothing."""
    def __init__(self, vocabulary, order=2, alpha=0.1):
        self.vocabulary = sorted(vocabulary)
        self.order = order
        self.alpha = alpha
        self.table = defaultdict(Counter)

    def fit(self, document):
        for position in range(1, len(document)):
            for size in range(min(self.order, position) + 1):
                key = tuple(document[position-size:position])
                self.table[key][document[position]] += 1

    def counts(self, history):
        for size in range(min(self.order, len(history)), -1, -1):
            key = tuple(history[len(history)-size:])
            if key in self.table:
                return self.table[key]
        raise ValueError('No training observations')

    def predict(self, history):
        counts = self.counts(history)
        return min(counts, key=lambda token: (-counts[token], token))

    def nll(self, history, target):
        counts = self.counts(history)
        return math.log((counts.total() + self.alpha * len(self.vocabulary)) / (counts[target] + self.alpha))


def generate(model, history, limit):
    result = []
    for _ in range(limit):
        token = model.predict([*history, *result])
        if token == END:
            return result, True
        result.append(token)
    return result, False


def interpret(node, stock):
    if isinstance(node, ast.Name) and node.id == 'count':
        return stock
    if isinstance(node, ast.Constant) and type(node.value) is int and abs(node.value) <= 999:
        return node.value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        value = interpret(node.operand, stock)
        return value if isinstance(node.op, ast.UAdd) else -value
    if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub)):
        a, b = interpret(node.left, stock), interpret(node.right, stock)
        return a + b if isinstance(node.op, ast.Add) else a - b
    raise ValueError('Outside the arithmetic exercise')


def score(card, middle):
    text = ''.join(card.prefix) + middle + ''.join(card.suffix)
    exact = middle == card.symbol
    try:
        program = ast.parse(text)
    except (SyntaxError, ValueError):
        return {'exact': exact, 'parses': False, 'behavior': False}
    allowed = (len(program.body) == 1 and isinstance(program.body[0], ast.FunctionDef)
               and len(program.body[0].body) == 1 and isinstance(program.body[0].body[0], ast.Return))
    behavior = False
    if allowed:
        expression = program.body[0].body[0].value
        delta = card.amount if card.symbol == '+' else -card.amount
        try:
            behavior = all(interpret(expression, x) == x + delta for x in (-5, 0, 7, 101))
        except ValueError:
            pass
    return {'exact': exact, 'parses': True, 'behavior': behavior}
