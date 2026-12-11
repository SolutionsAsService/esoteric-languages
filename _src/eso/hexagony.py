"""Hexagony (Martin Ender): a language on a hexagonal grid with hexagonal memory.

run() returns (output, steps). One step is one command executed by whichever
of the six instruction pointers is active: the cell is run, then that pointer
moves. A no-op . counts. The cell a $ jumps over does not count. The extra
move a pointer makes when [ ] or # switch to another one is not a step.

Implemented from the wiki page: the source is stripped of whitespace and
padded with no-ops to a centred hexagonal number, then laid out as a regular
hexagon; backticks are removed (the debug flag is ignored); six pointers start
in the corners and the active one is IP 0; the edges wrap, with the wiki's
corner rule (a positive current edge continues on the bottom row, zero or
negative on the top row, rotated for the other corners); memory is the edges of
a hexagonal grid with a pointer and a direction, with left and right
neighbours. All commands are implemented: letters, digits, ) ( + - * : % ~,
; and !, the mirrors and branches, $, [ ] #, { } " ' = ^ &, and @.
Not supported: reading input (, gives -1 and ? gives 0, as for an empty
input). The wiki does not say where memory starts; all edges are zero and all
directed edges look alike, so the choice cannot matter. The corner-wrap rule
and the memory handedness could be checked only by the wiki's Hello World,
not by any example that exercises them directly. A run stops after a million
steps.
"""


class HexagonyError(ValueError):
    pass


# Positions are (x, y): y is the row from the centre, x counts half-cells.
E_, SE, SW, W_, NW, NE = range(6)
VEC = [(2, 0), (1, 1), (-1, 1), (-2, 0), (-1, -1), (1, -1)]
# outgoing direction for each mirror, indexed by incoming direction
MIRRORS = {
    '/': [NW, W_, SW, SE, E_, NE],
    '\\': [SW, SE, E_, NE, NW, W_],
    '_': [E_, NE, NW, W_, SW, SE],
    '|': [W_, SW, SE, E_, NE, NW],
}
# '<' and '>': None marks the cell where they branch
LT = [None, NW, W_, E_, W_, SW]
GT = [W_, E_, NE, None, SE, E_]


def run(src, max_steps=1_000_000):
    code = ''.join(ch for ch in src if not ch.isspace() and ch != '`')
    for ch in code:
        if not 32 < ord(ch) < 127:
            raise HexagonyError('not printable ASCII: %r' % ch)
    n = 1
    while 3 * n * (n - 1) + 1 < len(code):
        n += 1
    m = n - 1
    code = code.ljust(3 * n * (n - 1) + 1, '.')
    cells, k = {}, 0
    for row in range(-m, m + 1):
        length = 2 * m + 1 - abs(row)
        for i in range(length):
            cells[(2 * i - (length - 1), row)] = code[k]
            k += 1

    def inside(p):
        return abs(p[1]) <= m and abs(p[0]) + abs(p[1]) <= 2 * m

    def add(p, a, s=1):
        return (p[0] + s * a[0], p[1] + s * a[1])

    def mul(a, s):
        return (a[0] * s, a[1] * s)

    def cube(p):
        q = (p[0] - p[1]) // 2
        return [q, p[1], -q - p[1]]

    def uncube(c):
        return (2 * c[0] + c[1], c[1])

    # For an exit across the edge where cube coordinate k reaches +-m, the
    # pointer reappears at the opposite edge: every coordinate is negated and
    # the other two are swapped. (This reproduces the wiki's wrap diagrams.)
    def wrap(c0, k):
        i, j = [t for t in range(3) if t != k]
        c = [0, 0, 0]
        c[k] = -c0[k]
        c[i] = -c0[j]
        c[j] = -c0[i]
        return uncube(c)

    # when leaving through a corner, in the direction of the corner: the axis
    # taken if the current edge is positive (the other axis otherwise)
    corner_axis = {E_: 0, SE: 2, SW: 1, W_: 0, NW: 2, NE: 1}

    def advance(p, d, mem):
        q = add(p, VEC[d])
        if inside(q):
            return q
        if m == 0:
            return p
        c0, c1 = cube(p), cube(q)
        over = [t for t in range(3) if abs(c1[t]) > m]
        if len(over) == 1:
            return wrap(c0, over[0])
        first = corner_axis[d]
        other = [t for t in over if t != first][0]
        return wrap(c0, first if mem > 0 else other)

    starts = [((-m, -m), E_), ((m, -m), SE), ((2 * m, 0), SW),
              ((m, m), W_), ((-m, m), NW), ((-2 * m, 0), NE)]
    pos = [s[0] for s in starts]
    dr = [s[1] for s in starts]
    cur = 0

    # memory: a honeycomb in a triangular lattice; a directed edge (u, w)
    unit = [(1, 0), (0, 1), (-1, 1), (-1, 0), (0, -1), (1, -1)]

    def is_vertex(p):
        return (p[0] - p[1]) % 3 != 0

    def ahead(u, w):
        d = (w[0] - u[0], w[1] - u[1])
        left = right = None
        for e in unit:
            t = (w[0] + e[0], w[1] + e[1])
            if e == (-d[0], -d[1]) or not is_vertex(t):
                continue
            if d[0] * e[1] - d[1] * e[0] > 0:
                left = t
            else:
                right = t
        return left, right

    mu, mw = (1, 0), (2, 0)
    mem = {}

    def key(u, w):
        return (u, w) if u < w else (w, u)

    def cur_val():
        return mem.get(key(mu, mw), 0)

    def put(v):
        mem[key(mu, mw)] = v

    def neighbours():
        l, r = ahead(mu, mw)
        return mem.get(key(mw, l), 0), mem.get(key(mw, r), 0)

    out = bytearray()
    steps = 0
    while True:
        p = pos[cur]
        d = dr[cur]
        c = cells[p]
        steps += 1
        if steps > max_steps:
            raise RuntimeError('step limit')
        switch = None
        extra = 0
        v = cur_val()
        if c == '@':
            return out.decode('utf-8', errors='replace'), steps
        elif c == '.':
            pass
        elif c.isalpha():
            put(ord(c))
        elif c.isdigit():
            put(v * 10 + int(c) if v >= 0 else v * 10 - int(c))
        elif c == ')':
            put(v + 1)
        elif c == '(':
            put(v - 1)
        elif c == '~':
            put(-v)
        elif c in '+-*:%':
            a, b = neighbours()
            if c in ':%' and b == 0:
                raise HexagonyError('division by zero')
            put({'+': lambda: a + b, '-': lambda: a - b, '*': lambda: a * b,
                 ':': lambda: a // b, '%': lambda: a % b}[c]())
        elif c == ',':
            put(-1)
        elif c == '?':
            put(0)
        elif c == ';':
            out.append(v % 256)
        elif c == '!':
            out.extend(str(v).encode())
        elif c in MIRRORS:
            dr[cur] = MIRRORS[c][d]
        elif c in '<>':
            nd = (LT if c == '<' else GT)[d]
            if nd is None:
                nd = (d + 1) % 6 if v > 0 else (d - 1) % 6
            dr[cur] = nd
        elif c == '$':
            extra = 1
        elif c == '[':
            switch = (cur - 1) % 6
        elif c == ']':
            switch = (cur + 1) % 6
        elif c == '#':
            switch = v % 6
        elif c == '{':
            l, r = ahead(mu, mw)
            mu, mw = mw, l
        elif c == '}':
            l, r = ahead(mu, mw)
            mu, mw = mw, r
        elif c == '=':
            mu, mw = mw, mu
        elif c == '"':
            mu, mw = mw, mu
            l, r = ahead(mu, mw)
            mu, mw = mw, r
            mu, mw = mw, mu
        elif c == "'":
            mu, mw = mw, mu
            l, r = ahead(mu, mw)
            mu, mw = mw, l
            mu, mw = mw, mu
        elif c == '^':
            l, r = ahead(mu, mw)
            mu, mw = mw, (l if v <= 0 else r)
        elif c == '&':
            a, b = neighbours()
            put(a if v <= 0 else b)
        else:
            raise HexagonyError('unknown command %r' % c)
        # the active pointer moves (after a switch, the old one still moves)
        val = cur_val()
        pos[cur] = advance(pos[cur], dr[cur], val)
        for _ in range(extra):
            pos[cur] = advance(pos[cur], dr[cur], val)
        if switch is not None:
            cur = switch
