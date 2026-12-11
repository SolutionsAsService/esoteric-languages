"""ArnoldC (Lauri Hartikka, 2013): an imperative language written in Schwarzenegger one-liners.

A reference-style interpreter for the part of ArnoldC described on the
project's wiki. run() returns (output, steps). A step is one statement
executed: a declaration (HEY CHRISTMAS TREE with its YOU SET US UP), a print,
a whole assignment block (GET TO THE CHOPPER ... ENOUGH TALK), a method call
(either form), a return, one test of an IF, and one test of a STICK AROUND
condition (the last, failing test counts). Statements inside a method run
as steps of their own. The IT'S SHOWTIME / YOU HAVE BEEN TERMINATED lines and
method headers are not steps.

Supported: main (IT'S SHOWTIME ... YOU HAVE BEEN TERMINATED); integer
variables (16-bit signed, wrapping; @I LIED is 0 and @NO PROBLEMO is 1);
TALK TO THE HAND with a string or a variable; assignment blocks with GET UP,
GET DOWN, YOU'RE FIRED, HE HAD TO SPLIT (truncating division), I LET HIM GO
(remainder), YOU ARE NOT YOU YOU ARE ME, LET OFF SOME STEAM BENNET,
CONSIDER THAT A DIVORCE and KNOCK KNOCK, applied left to right with equal
precedence; BECAUSE I'M GOING TO SAY PLEASE / BULLSHIT / YOU HAVE NO RESPECT
FOR LOGIC; STICK AROUND ... CHILL; methods (LISTEN TO ME VERY CAREFULLY,
arguments, GIVE THESE PEOPLE AIR, I'LL BE BACK, HASTA LA VISTA, BABY, DO IT
NOW, GET YOUR ASS TO MARS), each with its own variables.

Not supported: reading input (I WANT TO ASK YOU A BUNCH OF QUESTIONS AND I
WANT TO HAVE THEM ANSWERED IMMEDIATELY is an error, programs here take none)
and the WHAT THE FUCK DID I DO WRONG parse-error line.
"""
import re


class ArnoldError(ValueError):
    pass


KW = {
    "IT'S SHOWTIME": 'main', 'YOU HAVE BEEN TERMINATED': 'endmain',
    'TALK TO THE HAND': 'print', 'HEY CHRISTMAS TREE': 'decl',
    'YOU SET US UP': 'init', 'GET TO THE CHOPPER': 'assign',
    'HERE IS MY INVITATION': 'first', 'ENOUGH TALK': 'endassign',
    'GET UP': '+', 'GET DOWN': '-', "YOU'RE FIRED": '*', 'HE HAD TO SPLIT': '/',
    'I LET HIM GO': '%', 'YOU ARE NOT YOU YOU ARE ME': '==',
    'LET OFF SOME STEAM BENNET': '>', 'CONSIDER THAT A DIVORCE': 'or',
    'KNOCK KNOCK': 'and',
    "BECAUSE I'M GOING TO SAY PLEASE": 'if', 'BULLSHIT': 'else',
    'YOU HAVE NO RESPECT FOR LOGIC': 'endif', 'STICK AROUND': 'while',
    'CHILL': 'endwhile', 'LISTEN TO ME VERY CAREFULLY': 'method',
    'I NEED YOUR CLOTHES YOUR BOOTS AND YOUR MOTORCYCLE': 'arg',
    'GIVE THESE PEOPLE AIR': 'nonvoid', "I'LL BE BACK": 'return',
    'HASTA LA VISTA, BABY': 'endmethod', 'DO IT NOW': 'call',
    'GET YOUR ASS TO MARS': 'callassign',
    'I WANT TO ASK YOU A BUNCH OF QUESTIONS AND I WANT TO HAVE THEM ANSWERED IMMEDIATELY': 'read',
}
KEYS = sorted(KW, key=len, reverse=True)
OPS = {'+', '-', '*', '/', '%', '==', '>', 'or', 'and'}
IDENT = re.compile(r'[A-Za-z_][A-Za-z0-9_]*$')


def wrap(v):
    v &= 0xFFFF
    return v - 0x10000 if v >= 0x8000 else v


def lines_of(src):
    out = []
    for n, raw in enumerate(src.splitlines(), 1):
        line = raw.strip()
        if not line:
            continue
        for k in KEYS:
            if line == k or line.startswith(k + ' '):
                out.append((n, KW[k], line[len(k):].strip()))
                break
        else:
            raise ArnoldError(f'line {n}: not an ArnoldC command: {line!r}')
    return out


def operand(text, n):
    if text == '@I LIED':
        return ('num', 0)
    if text == '@NO PROBLEMO':
        return ('num', 1)
    if re.fullmatch(r'-?\d+', text):
        return ('num', wrap(int(text)))
    if IDENT.match(text):
        return ('var', text)
    raise ArnoldError(f'line {n}: bad operand {text!r}')


class Parser:
    def __init__(self, src):
        self.ls = lines_of(src)
        self.i = 0

    def peek(self):
        return self.ls[self.i] if self.i < len(self.ls) else (0, None, '')

    def take(self):
        t = self.peek()
        self.i += 1
        return t

    def program(self):
        main, methods = None, {}
        while self.i < len(self.ls):
            n, k, rest = self.take()
            if k == 'main':
                if main is not None:
                    raise ArnoldError(f'line {n}: a second main')
                main = self.block({'endmain'})
                self.expect('endmain')
            elif k == 'method':
                if not IDENT.match(rest):
                    raise ArnoldError(f'line {n}: bad method name')
                args = []
                while self.peek()[1] == 'arg':
                    args.append(self.take()[2])
                nonvoid = False
                if self.peek()[1] == 'nonvoid':
                    self.take()
                    nonvoid = True
                body = self.block({'endmethod'})
                self.expect('endmethod')
                methods[rest] = (args, nonvoid, body)
            else:
                raise ArnoldError(f'line {n}: expected IT\'S SHOWTIME or a method here')
        if main is None:
            raise ArnoldError("no IT'S SHOWTIME")
        return main, methods

    def expect(self, kind):
        n, k, _ = self.take()
        if k != kind:
            raise ArnoldError(f'line {n}: expected {kind}')

    def block(self, enders):
        out = []
        while True:
            n, k, rest = self.peek()
            if k is None:
                raise ArnoldError('the program ended inside a block')
            if k in enders:
                return out
            self.take()
            if k == 'print':
                if rest.startswith('"'):
                    if len(rest) < 2 or not rest.endswith('"'):
                        raise ArnoldError(f'line {n}: unterminated string')
                    out.append(('print', ('str', rest[1:-1])))
                else:
                    out.append(('print', operand(rest, n)))
            elif k == 'decl':
                if not IDENT.match(rest):
                    raise ArnoldError(f'line {n}: bad variable name')
                m, kk, init = self.take()
                if kk != 'init':
                    raise ArnoldError(f'line {m}: YOU SET US UP must follow HEY CHRISTMAS TREE')
                out.append(('decl', rest, operand(init, m)))
            elif k == 'assign':
                if not IDENT.match(rest):
                    raise ArnoldError(f'line {n}: bad variable name')
                m, kk, first = self.take()
                if kk != 'first':
                    raise ArnoldError(f'line {m}: HERE IS MY INVITATION must follow GET TO THE CHOPPER')
                ops = []
                while True:
                    m, kk, arg = self.take()
                    if kk == 'endassign':
                        break
                    if kk not in OPS:
                        raise ArnoldError(f'line {m}: not allowed inside an assignment')
                    ops.append((kk, operand(arg, m)))
                out.append(('assign', rest, operand(first, n), ops))
            elif k == 'if':
                cond = operand(rest, n)
                yes = self.block({'else', 'endif'})
                no = []
                if self.peek()[1] == 'else':
                    self.take()
                    no = self.block({'endif'})
                self.expect('endif')
                out.append(('if', cond, yes, no))
            elif k == 'while':
                cond = operand(rest, n)
                body = self.block({'endwhile'})
                self.expect('endwhile')
                out.append(('while', cond, body))
            elif k == 'call':
                out.append(('call', None) + self.call(rest, n))
            elif k == 'callassign':
                if not IDENT.match(rest):
                    raise ArnoldError(f'line {n}: bad variable name')
                m, kk, c = self.take()
                if kk != 'call':
                    raise ArnoldError(f'line {m}: DO IT NOW must follow GET YOUR ASS TO MARS')
                out.append(('call', rest) + self.call(c, m))
            elif k == 'return':
                out.append(('return', operand(rest, n) if rest else None))
            elif k == 'read':
                raise ArnoldError(f'line {n}: input is not available')
            else:
                raise ArnoldError(f'line {n}: {k} is not allowed here')

    def call(self, text, n):
        parts = text.split()
        if not parts:
            raise ArnoldError(f'line {n}: DO IT NOW needs a method name')
        args = []
        for p in parts[1:]:
            args.append(operand(p, n))
        return parts[0], args


class Return(Exception):
    def __init__(self, v):
        self.v = v


def run(src, max_steps=1_000_000):
    main, methods = Parser(src).program()
    out = []
    steps = 0

    def val(o, env):
        if o[0] == 'num':
            return o[1]
        if o[1] not in env:
            raise ArnoldError(f'variable {o[1]} was never declared')
        return env[o[1]]

    def tick():
        nonlocal steps
        steps += 1
        if steps > max_steps:
            raise ArnoldError('step limit')

    def call(name, args, env, depth):
        if name not in methods:
            raise ArnoldError(f'no method {name}')
        params, nonvoid, body = methods[name]
        if len(params) != len(args):
            raise ArnoldError(f'{name} takes {len(params)} arguments')
        if depth > 200:
            raise ArnoldError('calls nested too deeply')
        local = {p: val(a, env) for p, a in zip(params, args)}
        try:
            exe(body, local, depth + 1)
        except Return as r:
            if r.v is None and nonvoid:
                raise ArnoldError(f'{name} must return a value')
            return r.v
        if nonvoid:
            raise ArnoldError(f'{name} ended without a return')
        return None

    def exe(stmts, env, depth):
        for s in stmts:
            k = s[0]
            if k == 'while':
                while True:
                    tick()
                    if val(s[1], env) == 0:
                        break
                    exe(s[2], env, depth)
                continue
            tick()
            if k == 'print':
                if s[1][0] == 'str':
                    out.append(s[1][1] + '\n')
                else:
                    out.append(str(val(s[1], env)) + '\n')
            elif k == 'decl':
                env[s[1]] = val(s[2], env)
            elif k == 'assign':
                acc = val(s[2], env)
                for op, o in s[3]:
                    b = val(o, env)
                    if op == '+':
                        acc = wrap(acc + b)
                    elif op == '-':
                        acc = wrap(acc - b)
                    elif op == '*':
                        acc = wrap(acc * b)
                    elif op in ('/', '%'):
                        if b == 0:
                            raise ArnoldError('division by zero')
                        q = abs(acc) // abs(b)
                        q = q if (acc < 0) == (b < 0) else -q
                        acc = wrap(q) if op == '/' else wrap(acc - q * b)
                    elif op == '==':
                        acc = 1 if acc == b else 0
                    elif op == '>':
                        acc = 1 if acc > b else 0
                    elif op == 'or':
                        acc = 1 if (acc != 0 or b != 0) else 0
                    else:
                        acc = 1 if (acc != 0 and b != 0) else 0
                if s[1] not in env:
                    raise ArnoldError(f'variable {s[1]} was never declared')
                env[s[1]] = acc
            elif k == 'if':
                exe(s[2] if val(s[1], env) != 0 else s[3], env, depth)
            elif k == 'call':
                r = call(s[2], s[3], env, depth)
                if s[1] is not None:
                    if r is None:
                        raise ArnoldError(f'{s[2]} returns no value')
                    if s[1] not in env:
                        raise ArnoldError(f'variable {s[1]} was never declared')
                    env[s[1]] = r
            elif k == 'return':
                raise Return(val(s[1], env) if s[1] is not None else None)

    try:
        exe(main, {}, 0)
    except Return:
        pass
    except RecursionError:
        raise ArnoldError('recursion too deep')
    return ''.join(out), steps
