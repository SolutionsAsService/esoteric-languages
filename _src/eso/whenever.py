"""Whenever (David Morgan-Mar): a to-do list language with no flow control.

A reference interpreter. run() returns (output, steps). Each numbered line is an
item on a to-do list; the real interpreter picks an item at random. This one
fixes the choice so every run is the same: it always takes the lowest-numbered
line that is on the list and is not deferred. A step is one line executed
(a pick that is deferred is not a step and does nothing).

Lines are  number [defer(e)] [again(e)] [forget(e)] statement;  where a
statement is print(e) or a comma list of line items: e (add that line, or
remove it if negative, 0 does nothing) or e#n (do it n times). Expressions:
integers, "strings", + - * / % (integer division truncates), == != < <= > >=,
&& || !, parentheses, N(n) (copies of line n on the list) and U(n) (the
character with code n). A line number used as a boolean is true if it is on the
list. + joins strings if either side is one; a string used as a number is its
leading integer or 0. print adds a newline. A line is counted as still on the
list while its own statement runs, and one copy is removed afterwards unless an
again(..) clause is true. The list starts with every line once; the program
ends when the list is empty.

Not supported: read() and the math functions (WheneverError). If every line on
the list is deferred the real language would loop forever; this raises
WheneverError. More than max_steps steps stops with WheneverError.
"""
import re


class WheneverError(ValueError):
    pass


TOK = re.compile(r'\s*(?:(\d+)|("[^"]*")|(&&|\|\||==|!=|<=|>=|[-+*/%<>!(),#;])|([A-Za-z_]\w*))')


def tokenize(s):
    toks, i = [], 0
    while i < len(s):
        if s[i:].strip() == '':
            break
        m = TOK.match(s, i)
        if not m:
            raise WheneverError(f'cannot read {s[i:i + 12]!r}')
        i = m.end()
        if m.group(1):
            toks.append(('num', int(m.group(1))))
        elif m.group(2):
            toks.append(('str', m.group(2)[1:-1]))
        elif m.group(3):
            toks.append(('op', m.group(3)))
        else:
            toks.append(('id', m.group(4)))
    return toks


class Parser:
    """Turns tokens into nested tuples; expressions are evaluated later."""

    def __init__(self, toks):
        self.t, self.p = toks, 0

    def peek(self):
        return self.t[self.p] if self.p < len(self.t) else (None, None)

    def eat(self, val=None):
        k, v = self.peek()
        if k is None or (val is not None and v != val):
            raise WheneverError(f'expected {val!r}')
        self.p += 1
        return k, v

    def binary(self, ops, sub):
        left = sub()
        while self.peek()[0] == 'op' and self.peek()[1] in ops:
            op = self.eat()[1]
            left = ('bin', op, left, sub())
        return left

    def expr(self):
        return self.binary(('||',), lambda: self.binary(('&&',), lambda: self.binary(
            ('==', '!='), lambda: self.binary(('<', '<=', '>', '>='), lambda: self.binary(
                ('+', '-'), lambda: self.binary(('*', '/', '%'), self.unary))))))

    def unary(self):
        k, v = self.peek()
        if k == 'op' and v in ('!', '-'):
            self.eat()
            return ('un', v, self.unary())
        return self.primary()

    def primary(self):
        k, v = self.eat()
        if k in ('num', 'str'):
            return ('lit', v)
        if k == 'op' and v == '(':
            e = self.expr()
            self.eat(')')
            return e
        if k == 'id' and v in ('N', 'U'):
            self.eat('(')
            e = self.expr()
            self.eat(')')
            return (v, e)
        raise WheneverError(f'unexpected {v!r} in an expression')


def parse(src):
    prog = {}
    for raw in src.splitlines():
        if not raw.strip():
            continue
        m = re.match(r'\s*(\d+)\s+(.*?)\s*;\s*$', raw)
        if not m:
            raise WheneverError(f'not a line: {raw!r}')
        n = int(m.group(1))
        if n <= 0 or n in prog:
            raise WheneverError(f'line number {n} is not a unique positive integer')
        ps = Parser(tokenize(m.group(2)))
        clauses = []
        while ps.peek() == ('id', 'defer') or ps.peek() in (('id', 'again'), ('id', 'forget')):
            kind = ps.eat()[1]
            ps.eat('(')
            clauses.append((kind, ps.expr()))
            ps.eat(')')
        if ps.peek() == ('id', 'print'):
            ps.eat()
            ps.eat('(')
            body = ('print', ps.expr())
            ps.eat(')')
        elif ps.peek() == ('id', 'read'):
            raise WheneverError('read() is not supported')
        else:
            items = []
            while True:
                a = ps.expr()
                times = ('lit', 1)
                if ps.peek() == ('op', '#'):
                    ps.eat()
                    times = ps.expr()
                items.append((a, times))
                if ps.peek() == ('op', ','):
                    ps.eat()
                else:
                    break
            body = ('items', items)
        if ps.peek()[0] is not None:
            raise WheneverError(f'junk at the end of line {n}')
        prog[n] = (clauses, body)
    return prog


def to_num(v):
    if isinstance(v, str):
        m = re.match(r'\s*[-+]?\d+', v)
        return int(m.group()) if m else 0
    return int(v)


def to_str(v):
    return v if isinstance(v, str) else str(int(v))


def run(src, max_steps=1_000_000):
    prog = parse(src)
    todo = {n: 1 for n in prog}
    out, steps = [], 0

    def ev(e):
        k = e[0]
        if k == 'lit':
            return e[1]
        if k == 'N':
            return todo.get(to_num(ev(e[1])), 0)
        if k == 'U':
            return chr(to_num(ev(e[1])))
        if k == 'un':
            v = to_num(ev(e[2]))
            return int(not v) if e[1] == '!' else -v
        _, op, l, r = e
        a, b = ev(l), ev(r)
        if op == '+' and (isinstance(a, str) or isinstance(b, str)):
            return to_str(a) + to_str(b)
        if op == '||':
            return int(bool(to_num(a)) or bool(to_num(b)))
        if op == '&&':
            return int(bool(to_num(a)) and bool(to_num(b)))
        a, b = to_num(a), to_num(b)
        if op in ('/', '%'):
            if b == 0:
                raise WheneverError('division by zero')
            q = abs(a) // abs(b) * (1 if (a < 0) == (b < 0) else -1)
            return q if op == '/' else a - q * b
        return {'+': a + b, '-': a - b, '*': a * b, '==': int(a == b), '!=': int(a != b),
                '<': int(a < b), '<=': int(a <= b), '>': int(a > b), '>=': int(a >= b)}[op]

    def truth(e):
        # a bare line number used as a boolean means "is on the list"
        if e[0] == 'lit' and isinstance(e[1], int):
            return e[1] > 0 and todo.get(e[1], 0) > 0
        if e[0] == 'bin' and e[1] in ('||', '&&'):
            a, b = truth(e[2]), truth(e[3])
            return (a or b) if e[1] == '||' else (a and b)
        if e[0] == 'un' and e[1] == '!':
            return not truth(e[2])
        return bool(to_num(ev(e)))

    def change(n, times):
        if n == 0 or times == 0:
            return
        if times < 0:
            n, times = -n, -times
        if n > 0:
            if n not in prog:
                raise WheneverError(f'there is no line {n}')
            todo[n] = todo.get(n, 0) + times
        else:
            n = -n
            for _ in range(times):
                if todo.get(n, 0):
                    todo[n] -= 1

    while any(todo.values()):
        for n in sorted(todo):
            if todo[n] and not any(k == 'defer' and truth(c) for k, c in prog[n][0]):
                break
        else:
            raise WheneverError('every line on the list is deferred, so it would never finish')
        clauses, body = prog[n]
        forget = any(k == 'forget' and truth(c) for k, c in clauses)
        again = any(k == 'again' and truth(c) for k, c in clauses)
        steps += 1
        if steps > max_steps:
            raise WheneverError('step limit reached')
        if not forget:
            if body[0] == 'print':
                out.append(to_str(ev(body[1])) + '\n')
            else:
                for a, times in body[1]:
                    change(to_num(ev(a)), to_num(ev(times)))
        if not again and todo[n]:
            todo[n] -= 1
    return ''.join(out), steps
