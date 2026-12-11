"""GolfScript (Darren Smith, 2007): a stack language built for very short programs.

A reference-style interpreter for a subset of GolfScript, ported from the
structure of the reference interpreter (golfscript.rb). run() returns
(output, steps). A step is one token executed: a number, string, variable or
operator name, an assignment (`:x`), or a block literal being pushed (white
space and comments are not tokens that run). Tokens
inside a block count each time the block runs. The built-in prelude (n, puts,
p, and, or, xor) is compiled before counting starts, but running one of those
words runs its definition token by token, so it counts too.

Supported: integers (arbitrary size), "double" and 'single' quoted strings
(escapes \\n \\t \\r \\0 \\e \\\\ \\" \\' and \\xHH only; no Ruby #{...}), arrays
[ ... ], blocks { ... }, variables and `:name`, # comments, and these words:
  ; . \\ @ ! ~ ` , + - * / % < > = ( ) & | ^ $ ?
  abs print p puts n if do while until and or xor zip base
Types are integer, array, string and block, with the reference coercions.
When the program ends the whole stack is printed with no separators and a
newline, exactly as the reference does. The program gets no input (the
initial stack holds one empty string). Not supported: rand, Ruby code inside
strings, stdin, negative exponents, and block arguments to - | & ^ (blocks
only support +, *, /, %, ~, $, ,, ? and the loop words).
"""
import re
import functools


class GolfScriptError(ValueError):
    pass


MAX_STEPS = 2_000_000
MAX_LEN = 2_000_000


class Limit(GolfScriptError):
    pass


# ---------------------------------------------------------------- values
# integer: Python int; array: Arr; string: Str (Arr subclass); block: Blk.

class Arr:
    cid = 1

    def __init__(self, val=None):
        self.val = list(val) if val is not None else []
        if len(self.val) > MAX_LEN:
            raise Limit('array too long')

    def factory(self, val):
        return Arr(val)

    def __eq__(self, o):
        return isinstance(o, Arr) and self.val == o.val

    def __hash__(self):
        return hash(tuple(self.val))

    def __lt__(self, o):
        if not isinstance(o, Arr):
            raise GolfScriptError('cannot compare')
        return self.val < o.val

    def __gt__(self, o):
        if not isinstance(o, Arr):
            raise GolfScriptError('cannot compare')
        return self.val > o.val


def flat(items, out):
    for i in items:
        if isinstance(i, int):
            out.append(i)
        else:
            flat(i.val, out)
    return out


class Str(Arr):
    cid = 2

    def __init__(self, val=None):
        if isinstance(val, str):
            val = list(val.encode('utf-8'))
        elif isinstance(val, Arr):
            val = flat(val.val, [])
        super().__init__(val if val is not None else [])

    def factory(self, val):
        return Str(val)

    def text(self):
        return bytes(i % 256 for i in self.val).decode('utf-8', 'replace')


class Blk(Arr):
    cid = 3

    def __init__(self, code, src):
        super().__init__(list(src.encode('utf-8')))
        self.code = code

    def factory(self, val):
        return compile_src(bytes(i % 256 for i in val).decode('utf-8', 'replace'))


class Native:
    def __init__(self, fn):
        self.fn = fn


def cid(x):
    return 0 if isinstance(x, int) else x.cid


def to_gs(x):
    if isinstance(x, int):
        return Str(str(x))
    if isinstance(x, Blk):
        return Str('{' + Str(x.val).text() + '}')
    if isinstance(x, Str):
        return x
    s = Str('')
    for i in x.val:
        s = Str(s.val + to_gs(i).val)
    return s


def ruby_inspect(s):
    out = ['"']
    for i, c in enumerate(s):
        ch = chr(c)
        if ch in '"\\':
            out.append('\\' + ch)
        elif ch == '#' and i + 1 < len(s) and chr(s[i + 1]) in '{$@':
            out.append('\\#')
        elif ch == '\n':
            out.append('\\n')
        elif ch == '\t':
            out.append('\\t')
        elif ch == '\r':
            out.append('\\r')
        elif ch == '\x1b':
            out.append('\\e')
        elif 32 <= c < 127:
            out.append(ch)
        else:
            out.append('\\x%02X' % c)
    out.append('"')
    return ''.join(out)


def ginspect(x):
    if isinstance(x, int):
        return Str(str(x))
    if isinstance(x, Blk):
        return to_gs(x)
    if isinstance(x, Str):
        return Str(ruby_inspect(x.val))
    parts = [ginspect(i).val for i in x.val]
    out = [ord('[')]
    for k, p in enumerate(parts):
        if k:
            out.append(32)
        out += p
    out.append(ord(']'))
    return Str(out)


# ---------------------------------------------------------------- machine

class Machine:
    def __init__(self):
        self.stack = [Str('')]
        self.lb = []
        self.vars = {}
        self.out = []
        self.steps = 0
        self.depth = 0

    # stack
    def pop(self):
        for i in range(len(self.lb) - 1, -1, -1):
            if self.lb[i] < len(self.stack):
                break
            self.lb[i] -= 1
        if not self.stack:
            raise GolfScriptError('the stack is empty')
        return self.stack.pop()

    def push(self, x):
        if x is not None:
            self.stack.append(x)

    # execution
    def go(self, v):
        if v is None:
            return
        if isinstance(v, Blk):
            self.run_code(v.code)
        elif isinstance(v, Native):
            v.fn(self)
        elif isinstance(v, int) or isinstance(v, Arr):
            self.stack.append(v)

    def tick(self):
        self.steps += 1
        if self.steps > MAX_STEPS:
            raise Limit('step limit')

    def run_code(self, code):
        self.depth += 1
        if self.depth > 200:
            raise GolfScriptError('blocks nested too deeply')
        try:
            for kind, a, b in code:
                self.tick()
                if kind == 'var':
                    self.go(self.vars.get(a))
                elif kind == 'blk':
                    self.stack.append(b)
                else:  # assign
                    self.vars[a] = self.stack[-1] if self.stack else None
        finally:
            self.depth -= 1


TOKEN = re.compile(r"""[a-zA-Z_][a-zA-Z0-9_]*|'(?:\\.|[^'])*'?|"(?:\\.|[^"])*"?|-?[0-9]+|#[^\n\r]*|.""", re.S)

ESC = {'n': '\n', 't': '\t', 'r': '\r', '0': '\0', 'e': '\x1b', 'a': '\a',
       'b': '\b', 'f': '\f', 'v': '\v', 's': ' '}


def parse_string(t):
    q = t[0]
    if len(t) < 2 or t[-1] != q:
        raise GolfScriptError('unterminated string')
    body = t[1:-1]
    out, i = [], 0
    while i < len(body):
        c = body[i]
        if c == '\\' and i + 1 < len(body):
            d = body[i + 1]
            if q == "'":
                if d in "\\'":
                    out.append(d)
                    i += 2
                else:
                    out.append(c)
                    i += 1
            elif d == 'x':
                m = re.match(r'[0-9a-fA-F]{1,2}', body[i + 2:])
                if not m:
                    raise GolfScriptError('bad \\x escape')
                out.append(chr(int(m.group(), 16)))
                i += 2 + len(m.group())
            elif d in ESC:
                out.append(ESC[d])
                i += 2
            elif d == '\n':
                i += 2
            else:
                out.append(d)
                i += 2
        else:
            if q == '"' and c == '#' and i + 1 < len(body) and body[i + 1] in '{$@':
                raise GolfScriptError('Ruby interpolation is not supported')
            out.append(c)
            i += 1
    return Str(''.join(out))


_machine = None


def compile_src(src):
    toks = TOKEN.findall(src)
    code, rest = compile_tokens(toks)
    return Blk(code, ''.join(toks[:len(toks) - len(rest)]))


def compile_tokens(toks):
    m = _machine
    code = []
    i = 0
    n = len(toks)
    consumed_close = False
    while i < n:
        t = toks[i]
        i += 1
        if t == '{':
            sub, rest = compile_tokens(toks[i:])
            used = len(toks[i:]) - len(rest)
            src = ''.join(toks[i:i + used - (1 if used and toks[i + used - 1] == '}' else 0)])
            # the block's own source excludes its closing brace
            blk = Blk(sub, src)
            i += used
            code.append(('blk', None, blk))
        elif t == '}':
            consumed_close = True
            break
        elif t == ':':
            if i >= n:
                raise GolfScriptError('assignment without a name')
            code.append(('set', toks[i], None))
            i += 1
        elif t[0] in '"\'':
            m.vars.setdefault(t, parse_string(t))
            code.append(('var', t, None))
        elif re.fullmatch(r'-?[0-9]+', t):
            m.vars.setdefault(t, int(t))
            code.append(('var', t, None))
        elif t.isspace() or t[0] == '#':
            continue
        else:
            code.append(('var', t, None))
    return code, toks[i:]


# ---------------------------------------------------------------- operators

def coerce(a, b):
    """Return (a', b') as the reference does for mixed types."""
    if isinstance(a, int):
        if isinstance(b, int):
            return a, b
        if type(b) is Arr:
            return Arr([a]), b
        if type(b) is Str:
            return to_gs(a), b
        return compile_src(to_gs(a).text()), b
    if isinstance(a, Blk):
        x, y = coerce(b, a)
        return y, x
    if type(a) is Arr:
        if isinstance(b, int):
            x, y = coerce(b, a)
            return y, x
        if type(b) is Str:
            return Str(a), b
        return compile_src(Str(join_arr(a, Str(' '))).text()), b
    # Str
    if isinstance(b, Blk):
        return compile_src(a.text()), b
    x, y = coerce(b, a)
    return y, x


def same_class(a, b):
    return type(a) is type(b)


def add(a, b):
    if not same_class(a, b):
        a, b = coerce(a, b)
    if isinstance(a, int):
        return a + b
    if isinstance(a, Blk):
        return compile_src(Str(a.val + [32] + b.val).text())
    return a.factory(a.val + b.val)


def setop(op, a, b):
    if isinstance(a, Blk) or isinstance(b, Blk):
        raise GolfScriptError('not supported on blocks')
    if not same_class(a, b):
        a, b = coerce(a, b)
        return setop(op, a, b)
    if isinstance(a, int):
        return {'-': a - b, '|': a | b, '&': a & b, '^': a ^ b}[op]
    x, y = a.val, b.val
    if op == '-':
        r = [i for i in x if i not in y]
    elif op == '|':
        r = uniq(x + y)
    elif op == '&':
        r = uniq([i for i in x if i in y])
    else:
        r = uniq([i for i in x if i not in y] + [i for i in y if i not in x])
    return a.factory(r)


def uniq(xs):
    out = []
    for i in xs:
        if i not in out:
            out.append(i)
    return out


def join_arr(a, sep):
    """a * sep for an array (or string) a and a non-integer sep."""
    if type(a) is Str and type(sep) is Arr:
        return join_arr(sep, a)
    if type(a) is Str:
        a = Arr([Str([c]) for c in a.val])
    if not a.val:
        return sep.factory([])
    r = a.val[0]
    if cid(r) != cid(sep):
        r, _ = coerce(r, sep)
    for i in a.val[1:]:
        r = add(add(r, sep), i)
    return r


def mul(m, a, b):
    if isinstance(a, int):
        return a * b
    if isinstance(a, Blk):
        if isinstance(b, int):
            for _ in range(b):
                m.go(a)
        else:
            if b.val:
                m.push(b.val[0])
            for i in b.val[1:]:
                m.stack.append(i)
                m.go(a)
        return None
    if isinstance(b, int):
        if len(a.val) * max(b, 0) > MAX_LEN:
            raise Limit('array too long')
        return a.factory(a.val * b)
    return join_arr(a, b)


def div(m, a, b):
    if isinstance(a, int):
        return a // b
    if isinstance(a, Blk):
        for i in b.val:
            m.push(i)
            m.go(a)
        return None
    if isinstance(b, int):
        if b == 0:
            raise GolfScriptError('division by zero')
        r = []
        v = a.val[::-1] if b < 0 else a.val
        size = abs(b)
        i = 0
        while i < len(v):
            r.append(a.factory(v[i:i + size]))
            i += size
        return Arr(r)
    if not b.val:
        raise GolfScriptError('empty separator')
    r, cur, j = [], b.factory([]), 0
    n = len(b.val)
    while j < len(a.val):
        if a.val[j:j + n] == b.val:
            r.append(cur)
            cur = b.factory([])
            j += n
        else:
            cur.val.append(a.val[j])
            j += 1
    r.append(cur)
    return Arr(r)


def mod(m, a, b):
    if isinstance(a, int):
        return a % b
    if isinstance(a, Blk):
        r = []
        for i in b.val:
            lb = len(m.stack)
            m.stack.append(i)
            m.go(a)
            r += m.stack[lb:]
            del m.stack[lb:]
        r = Arr(r)
        return Str(r) if type(b) is Str else r
    if isinstance(b, int):
        if b == 0:
            raise GolfScriptError('modulo by zero')
        idx = range(0, (len(a.val) - 1) // abs(b) + 1) if a.val else range(0)
        out = [a.val[i * b - 1 if b < 0 else i * b] for i in idx]
        return a.factory(out)
    parts = div(m, a, b)
    return Arr([p for p in parts.val if p.val])


def truthy(x):
    return not (x == 0 if isinstance(x, int) else not x.val)


def notop(x):
    return 1 if (x == 0 if isinstance(x, int) else not x.val) else 0


def cmpop(op, a, b):
    if isinstance(a, int):
        return 1 if (a < b if op == '<' else a > b) else 0
    if isinstance(b, int):
        if op == '<':
            return a.factory(a.val[:b])
        return a.factory(a.val[max(b, -len(a.val)):])
    return 1 if (a.val < b.val if op == '<' else a.val > b.val) else 0


def eqop(a, b):
    if isinstance(a, int):
        return 1 if a == b else 0
    if isinstance(b, int):
        if -len(a.val) <= b < len(a.val):
            return a.val[b]
        return None
    return 1 if a.val == b.val else 0


def question(m, a, b):
    if isinstance(a, int):
        if b < 0:
            raise GolfScriptError('negative exponent is not supported')
        if b > 100000:
            raise Limit('exponent too large')
        return a ** b
    if isinstance(a, Blk):
        for i in b.val:
            m.stack.append(i)
            m.go(a)
            if truthy(m.pop()):
                return i
        return None
    if type(a) is Str:
        if type(b) is Str:
            s, t = bytes(a.val), bytes(b.val)
            return s.find(t)
        if type(b) is Arr:
            return question(m, b, a)
    for k, i in enumerate(a.val):
        if i == b:
            return k
    return -1


def base(a, b):
    """b base a: b is the radix (int); a is an int or an array of digits."""
    if isinstance(a, Arr):
        r = 0
        for i in a.val:
            r = r * b + i
        return r
    i, r = abs(a), []
    if b < 2:
        raise GolfScriptError('bad base')
    while i != 0:
        r.insert(0, i % b)
        i //= b
    return Arr(r)


def sort_vals(vals):
    try:
        return sorted(vals)
    except TypeError:
        raise GolfScriptError('cannot sort mixed values')


def zip_arr(a):
    r = []
    for x in range(len(a.val)):
        e = a.val[x]
        if isinstance(e, int):
            raise GolfScriptError('zip needs an array of arrays')
        for y in range(len(e.val)):
            while len(r) <= y:
                r.append(a.val[0].factory([]))
            r[y].val.append(e.val[y])
    return Arr(r)


# ---------------------------------------------------------------- builtins

def install(m):
    V = m.vars

    def native(name):
        def deco(fn):
            V[name] = Native(fn)
            return fn
        return deco

    def order(m_):
        b = m_.pop()
        a = m_.pop()
        if cid(a) < cid(b):
            a, b = b, a
        return a, b

    @native('[')
    def _(m_):
        m_.lb.append(len(m_.stack))

    @native(']')
    def _(m_):
        k = m_.lb.pop() if m_.lb else 0
        items = m_.stack[k:]
        del m_.stack[k:]
        m_.stack.append(Arr(items))

    @native('~')
    def _(m_):
        a = m_.pop()
        if isinstance(a, int):
            m_.push(~a)
        elif isinstance(a, Blk):
            m_.go(a)
        elif type(a) is Str:
            m_.go(compile_src(a.text()))
        else:
            for i in a.val:
                m_.push(i)

    @native('`')
    def _(m_):
        m_.push(ginspect(m_.pop()))

    @native(';')
    def _(m_):
        m_.pop()

    @native('.')
    def _(m_):
        a = m_.pop()
        m_.stack.append(a)
        m_.stack.append(a)

    @native('\\')
    def _(m_):
        b = m_.pop()
        a = m_.pop()
        m_.stack.append(b)
        m_.stack.append(a)

    @native('@')
    def _(m_):
        c = m_.pop()
        b = m_.pop()
        a = m_.pop()
        m_.stack += [b, c, a]

    @native('+')
    def _(m_):
        b = m_.pop()
        a = m_.pop()
        m_.push(add(a, b))

    for op in '-|&^':
        def mk(op):
            def f(m_):
                b = m_.pop()
                a = m_.pop()
                m_.push(setop(op, a, b))
            return f
        V[op] = Native(mk(op))

    @native('*')
    def _(m_):
        a, b = order(m_)
        m_.push(mul(m_, a, b))

    @native('/')
    def _(m_):
        a, b = order(m_)
        if isinstance(a, Blk) and isinstance(b, Blk):
            r = []
            while True:
                if not m_.stack:
                    raise GolfScriptError('the stack is empty')
                m_.stack.append(m_.stack[-1])
                m_.go(a)
                if notop(m_.pop()):
                    break
                r.append(m_.stack[-1])
                m_.go(b)
            m_.pop()
            m_.push(Arr(r))
        else:
            m_.push(div(m_, a, b))

    @native('%')
    def _(m_):
        a, b = order(m_)
        m_.push(mod(m_, a, b))

    @native('=')
    def _(m_):
        a, b = order(m_)
        m_.push(eqop(a, b))

    for op in '<>':
        def mk2(op):
            def f(m_):
                a, b = order(m_)
                m_.push(cmpop(op, a, b))
            return f
        V[op] = Native(mk2(op))

    @native('!')
    def _(m_):
        m_.push(notop(m_.pop()))

    @native('?')
    def _(m_):
        a, b = order(m_)
        m_.push(question(m_, a, b))

    @native('$')
    def _(m_):
        a = m_.pop()
        if isinstance(a, int):
            idx = ~a
            if not -len(m_.stack) <= idx < len(m_.stack):
                raise GolfScriptError('stack index out of range')
            m_.push(m_.stack[idx])
        elif isinstance(a, Blk):
            arr = m_.pop()
            keyed = []
            for i in arr.val:
                m_.stack.append(i)
                m_.go(a)
                keyed.append((m_.pop(), i))
            keyed.sort(key=functools.cmp_to_key(lambda x, y: -1 if x[0] < y[0] else (1 if y[0] < x[0] else 0)))
            m_.push(arr.factory([i for _, i in keyed]))
        else:
            m_.push(a.factory(sort_vals(a.val)))

    @native(',')
    def _(m_):
        a = m_.pop()
        if isinstance(a, int):
            if a > MAX_LEN:
                raise Limit('array too long')
            m_.push(Arr(range(max(a, 0))))
        elif isinstance(a, Blk):
            arr = m_.pop()
            keep = []
            for i in arr.val:
                m_.stack.append(i)
                m_.go(a)
                if truthy(m_.pop()):
                    keep.append(i)
            m_.push(arr.factory(keep))
        else:
            m_.push(len(a.val))

    @native(')')
    def _(m_):
        a = m_.pop()
        if isinstance(a, int):
            m_.push(a + 1)
        else:
            m_.push(a.factory(a.val[:-1]))
            if a.val:
                m_.push(a.val[-1])

    @native('(')
    def _(m_):
        a = m_.pop()
        if isinstance(a, int):
            m_.push(a - 1)
        else:
            m_.push(a.factory(a.val[1:]))
            if a.val:
                m_.push(a.val[0])

    @native('abs')
    def _(m_):
        m_.push(abs(m_.pop()))

    @native('print')
    def _(m_):
        m_.out.append(to_gs(m_.pop()).text())

    @native('if')
    def _(m_):
        b = m_.pop()
        a = m_.pop()
        c = m_.pop()
        m_.go(a if truthy(c) else b)

    @native('do')
    def _(m_):
        a = m_.pop()
        while True:
            m_.go(a)
            if not truthy(m_.pop()):
                break

    @native('while')
    def _(m_):
        b = m_.pop()
        a = m_.pop()
        while True:
            m_.go(a)
            if not truthy(m_.pop()):
                break
            m_.go(b)

    @native('until')
    def _(m_):
        b = m_.pop()
        a = m_.pop()
        while True:
            m_.go(a)
            if truthy(m_.pop()):
                break
            m_.go(b)

    @native('zip')
    def _(m_):
        m_.push(zip_arr(m_.pop()))

    @native('base')
    def _(m_):
        b = m_.pop()
        a = m_.pop()
        m_.push(base(a, b))

    prelude = '"\\n":n;{print n print}:puts;{`puts}:p;{1$if}:and;{1$\\if}:or;{\\!!{!}*}:xor;'
    code, _ = compile_tokens(TOKEN.findall(prelude))
    m.run_code(code)


def run(src, max_steps=MAX_STEPS):
    global _machine, MAX_STEPS
    if not isinstance(src, str):
        raise GolfScriptError('source must be text')
    m = Machine()
    _machine = m
    old = MAX_STEPS
    MAX_STEPS = max_steps
    try:
        install(m)
        m.steps = 0
        code, _ = compile_tokens(TOKEN.findall(src))
        m.run_code(code)
        m.stack.append(Arr(m.stack))
        m.go(m.vars['puts'])
    except RecursionError:
        raise GolfScriptError('recursion too deep')
    except (IndexError, KeyError, TypeError, AttributeError, ZeroDivisionError, OverflowError, ValueError) as e:
        if isinstance(e, GolfScriptError):
            raise
        raise GolfScriptError(f'bad program: {type(e).__name__}')
    finally:
        MAX_STEPS = old
    return ''.join(m.out), m.steps
