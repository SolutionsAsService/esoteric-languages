"""Wenyan (文言, LingDong-, 2019): programming in Classical Chinese.

A small interpreter for a subset of wenyan-lang. run() returns (output, steps).
A step is one statement executed: a declaration, 夫, 書之, an arithmetic
statement, 名之曰, an assignment, 乃止, one test of an 若, each time a
loop is entered (恆為是 or 為是N遍) and each pass round a loop. Statements
inside loops count each time they run. Punctuation (。 ， 、) and white space carry no meaning and are
ignored, as in the language.

Supported:
  numbers   零 一 ... 九 十 百 千 萬, written positionally (九九 is 99) or with
            units (一千二百零三), with a leading 負 for negative
  strings   「「text」」       names  「name」       booleans  陽 (true) 陰 (false)
  declare   吾有一數 曰三 名之曰「甲」    吾有一言 曰「「text」」 名之曰「乙」
            吾有一爻 曰陽 名之曰「丙」    有數五 名之曰「丁」
            吾有N數/言/爻 with N values and N names (「甲」曰「乙」 ...)
  the ans   declarations, 夫「x」 and arithmetic results are put on a list of
            pending values; 名之曰 names the latest ones, 書之 prints them all
            (joined by one space, then a newline) and clears the list;
            其 takes the latest pending value off the list and uses it
  math      加A以B (A+B)  減A以B (A-B)  乘A以B  除A以B  除A以B 所餘幾何 (remainder)
  assign    昔之「x」者 今 V 是矣   (V a value, a name or 其)
  loops     恆為是 ... 云云 (forever)   為是N遍 ... 云云 (N times)   乃止 (break)
  if        若 A 等於/大於/小於/不大於/不小於/不等於 B 者 ... 若非 ... 也
            若 V 者 ... 也   (V true when not 0, 陰 or empty)
  comments  批曰 注曰 疏曰 followed by a 「「string」」

Numbers are exact up to 2^53 (the JavaScript limit); a result beyond that is an
error. Numbers print in Arabic digits, as the reference does with its Hanzi
output option off.

Not supported: functions (術), arrays (列), objects (物), imports, error
handling, 於 forms of arithmetic, and any other part of the language. A
character outside this subset is an error rather than being skipped.
"""
import math
import re


class WenyanError(ValueError):
    pass


DIGITS = {'零': 0, '〇': 0, '一': 1, '二': 2, '三': 3, '四': 4, '五': 5,
          '六': 6, '七': 7, '八': 8, '九': 9}
UNITS = {'十': 10, '百': 100, '千': 1000}
NUMCH = set(DIGITS) | set(UNITS) | {'萬'}

KEYWORDS = ['吾有', '有數', '名之曰', '曰', '書之', '夫', '加', '減', '乘', '除',
            '以', '所餘幾何', '其', '昔之', '者', '今', '是矣', '是', '恆為是',
            '為是', '遍', '云云', '乃止', '若非', '若', '也', '等於', '不等於',
            '大於', '小於', '不大於', '不小於', '陽', '陰', '數', '言', '爻',
            '批曰', '注曰', '疏曰']
KEYWORDS.sort(key=len, reverse=True)


def parse_number(s):
    neg = s.startswith('負')
    if neg:
        s = s[1:]
    if not s:
        raise WenyanError('empty number')
    if all(c in DIGITS for c in s) and len(s) > 1 and s[0] != '零':
        v = int(''.join(str(DIGITS[c]) for c in s))
    else:
        v, section, cur = 0, 0, None
        for c in s:
            if c in DIGITS:
                cur = DIGITS[c]
            elif c in UNITS:
                section += (1 if cur is None else cur) * UNITS[c]
                cur = None
            elif c == '萬':
                section += cur or 0
                v += (section or 1) * 10000
                section, cur = 0, None
        v += section + (cur or 0)
    return -v if neg else v


def lex(src):
    toks, i, n = [], 0, len(src)
    while i < n:
        c = src[i]
        if c in '。，、 \t\r\n':
            i += 1
        elif src.startswith('「「', i):
            j = src.find('」」', i + 2)
            if j < 0:
                raise WenyanError('unterminated string')
            toks.append(('str', src[i + 2:j]))
            i = j + 2
        elif c == '「':
            j = src.find('」', i + 1)
            if j < 0:
                raise WenyanError('unterminated name')
            toks.append(('name', src[i + 1:j]))
            i = j + 1
        elif c in NUMCH or c == '負':
            j = i + 1
            while j < n and src[j] in NUMCH:
                j += 1
            toks.append(('num', parse_number(src[i:j])))
            i = j
        else:
            for k in KEYWORDS:
                if src.startswith(k, i):
                    toks.append(('kw', k))
                    i += len(k)
                    break
            else:
                raise WenyanError(f'not in the subset: {c!r}')
    # drop comments: keyword then a string
    out, i = [], 0
    while i < len(toks):
        if toks[i] in (('kw', '批曰'), ('kw', '注曰'), ('kw', '疏曰')):
            if i + 1 >= len(toks) or toks[i + 1][0] != 'str':
                raise WenyanError('a comment needs a string')
            i += 2
        else:
            out.append(toks[i])
            i += 1
    return out


COMPARES = ('等於', '不等於', '大於', '小於', '不大於', '不小於')


class Parser:
    def __init__(self, toks):
        self.t = toks
        self.i = 0

    def peek(self, k=0):
        return self.t[self.i + k] if self.i + k < len(self.t) else (None, None)

    def take(self):
        if self.i >= len(self.t):
            raise WenyanError('the program ended too soon')
        self.i += 1
        return self.t[self.i - 1]

    def kw(self, word):
        k = self.take()
        if k != ('kw', word):
            raise WenyanError(f'expected {word}, found {k[1]!r}')

    def is_kw(self, word):
        return self.peek() == ('kw', word)

    def value(self):
        k, v = self.take()
        if k == 'num' or k == 'str':
            return ('lit', v)
        if k == 'name':
            return ('var', v)
        if (k, v) == ('kw', '其'):
            return ('ans',)
        if (k, v) == ('kw', '陽'):
            return ('lit', True)
        if (k, v) == ('kw', '陰'):
            return ('lit', False)
        raise WenyanError(f'expected a value, found {v!r}')

    def block(self, enders):
        out = []
        while True:
            k, v = self.peek()
            if k is None:
                raise WenyanError('the program ended inside a block')
            if k == 'kw' and v in enders:
                return out
            out.append(self.statement())

    def program(self):
        out = []
        while self.i < len(self.t):
            out.append(self.statement())
        return out

    def names(self):
        """After 名之曰: one or more names, later ones introduced by 曰."""
        names = []
        k, v = self.take()
        if k != 'name':
            raise WenyanError('expected a name after 名之曰')
        names.append(v)
        while self.is_kw('曰') and self.peek(1)[0] == 'name':
            self.take()
            names.append(self.take()[1])
        return names

    def statement(self):
        k, v = self.take()
        if (k, v) == ('kw', '吾有'):
            cnt = self.take()
            if cnt[0] != 'num':
                raise WenyanError('expected a count after 吾有')
            typ = self.take()
            if typ not in (('kw', '數'), ('kw', '言'), ('kw', '爻')):
                raise WenyanError('only 數 言 爻 can be declared')
            vals = []
            while self.is_kw('曰'):
                self.take()
                vals.append(self.value())
            return ('decl', cnt[1], typ[1], vals)
        if (k, v) == ('kw', '有數'):
            k2, n = self.take()
            if k2 != 'num':
                raise WenyanError('expected a number after 有數')
            return ('decl', 1, '數', [('lit', n)])
        if (k, v) == ('kw', '名之曰'):
            self.i -= 1
            self.take()
            return ('name', self.names())
        if (k, v) == ('kw', '夫'):
            return ('push', self.value())
        if (k, v) == ('kw', '書之'):
            return ('print',)
        if k == 'kw' and v in ('加', '減', '乘', '除'):
            a = self.value()
            self.kw('以')
            b = self.value()
            rem = False
            if v == '除' and self.is_kw('所餘幾何'):
                self.take()
                rem = True
            return ('arith', v, a, b, rem)
        if (k, v) == ('kw', '昔之'):
            nk, name = self.take()
            if nk != 'name':
                raise WenyanError('expected a name after 昔之')
            self.kw('者')
            self.kw('今')
            val = self.value()
            if self.is_kw('是矣'):
                self.take()
            else:
                self.kw('是')
            return ('set', name, val)
        if (k, v) == ('kw', '恆為是'):
            body = self.block({'云云'})
            self.take()
            return ('loop', None, body)
        if (k, v) == ('kw', '為是'):
            n = self.value()
            self.kw('遍')
            body = self.block({'云云'})
            self.take()
            return ('loop', n, body)
        if (k, v) == ('kw', '乃止'):
            return ('break',)
        if (k, v) == ('kw', '若'):
            a = self.value()
            op = None
            if self.peek()[0] == 'kw' and self.peek()[1] in COMPARES:
                op = self.take()[1]
                b = self.value()
            else:
                b = None
            self.kw('者')
            yes = self.block({'若非', '也'})
            no = []
            if self.is_kw('若非'):
                self.take()
                no = self.block({'也'})
            self.kw('也')
            return ('if', a, op, b, yes, no)
        raise WenyanError(f'unexpected {v!r}')


class Break(Exception):
    pass


def show(v):
    if v is True:
        return 'true'
    if v is False:
        return 'false'
    if isinstance(v, float):
        if v == int(v) and abs(v) < 1e21:
            return str(int(v))
        return repr(v)
    return str(v)


def run(src, max_steps=1_000_000):
    prog = Parser(lex(src)).program()
    env, ans, out = {}, [], []
    steps = 0

    def tick():
        nonlocal steps
        steps += 1
        if steps > max_steps:
            raise WenyanError('step limit')

    def val(o):
        if o[0] == 'lit':
            return o[1]
        if o[0] == 'ans':
            if not ans:
                raise WenyanError('其 with nothing before it')
            return ans.pop()
        if o[1] not in env:
            raise WenyanError(f'{o[1]} was never declared')
        return env[o[1]]

    def num(x):
        if isinstance(x, bool) or not isinstance(x, (int, float)):
            raise WenyanError('a number is needed here')
        return x

    def truth(x):
        return bool(x)

    def exe(stmts):
        for s in stmts:
            k = s[0]
            if k == 'loop':
                tick()
                count = None if s[1] is None else num(val(s[1]))
                it = 0
                try:
                    while count is None or it < count:
                        it += 1
                        tick()
                        exe(s[2])
                except Break:
                    pass
                continue
            tick()
            if k == 'decl':
                _, cnt, typ, vals = s
                for x in range(cnt):
                    if x < len(vals):
                        v = val(vals[x])
                    else:
                        v = 0 if typ == '數' else ('' if typ == '言' else False)
                    ans.append(v)
            elif k == 'name':
                names = s[1]
                if len(ans) < len(names):
                    raise WenyanError('nothing to name')
                vs = ans[len(ans) - len(names):]
                del ans[len(ans) - len(names):]
                for nm, v in zip(names, vs):
                    env[nm] = v
            elif k == 'push':
                ans.append(val(s[1]))
            elif k == 'print':
                out.append(' '.join(show(v) for v in ans) + '\n')
                ans.clear()
            elif k == 'arith':
                _, op, a, b, rem = s
                x, y = val(a), val(b)
                if op == '加':
                    if isinstance(x, str) or isinstance(y, str):
                        if not (isinstance(x, str) and isinstance(y, str)):
                            raise WenyanError('cannot add a string and a number')
                        r = x + y
                    else:
                        r = num(x) + num(y)
                elif op == '減':
                    r = num(x) - num(y)
                elif op == '乘':
                    r = num(x) * num(y)
                else:
                    num(x), num(y)
                    if y == 0:
                        raise WenyanError('division by zero')
                    if rem:
                        r = math.fmod(x, y)
                        if isinstance(x, int) and isinstance(y, int):
                            r = int(r)
                    else:
                        r = x / y
                        if r == int(r):
                            r = int(r)
                if isinstance(r, (int, float)) and abs(r) > 2 ** 53:
                    raise WenyanError('numbers beyond 2^53 are not supported')
                ans.append(r)
            elif k == 'set':
                if s[1] not in env:
                    raise WenyanError(f'{s[1]} was never declared')
                env[s[1]] = val(s[2])
            elif k == 'break':
                raise Break()
            elif k == 'if':
                _, a, op, b, yes, no = s
                x = val(a)
                if op is None:
                    c = truth(x)
                else:
                    y = val(b)
                    if op == '等於':
                        c = x == y
                    elif op == '不等於':
                        c = x != y
                    else:
                        try:
                            c = {'大於': x > y, '小於': x < y,
                                 '不大於': not x > y, '不小於': not x < y}[op]
                        except TypeError:
                            raise WenyanError('cannot compare these')
                exe(yes if c else no)

    try:
        exe(prog)
    except Break:
        pass
    return ''.join(out), steps
