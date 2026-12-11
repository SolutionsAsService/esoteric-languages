"""Aheui (Puzzlet Chung, 2005): a Befunge-like 2D language written in Hangul syllables.

A reference interpreter for the part of Aheui this site uses. run() returns
(output, steps); a step is one cell processed: the cursor lands on a cell, runs
its instruction (a comment cell does nothing) and moves on. Cells that are not
complete Hangul syllables are comments, and still cost a step when crossed.

Supported: the grid (rows may differ in length; short rows are padded with
comments, and the cursor wraps at the edges keeping its momentum), the
momentum vowels including the two-cell jumps and the reflections, every
initial consonant (ㅇ ㅎ ㄷ ㄸ ㄴ ㅌ ㄹ ㅁ ㅂ ㅃ ㅍ ㅅ ㅆ ㅈ ㅊ), 26 stacks, and the
queue at the final consonant ㅇ. A dup (ㅃ) or swap (ㅍ) on the queue works at
its front. Underflow reverses the momentum and skips the instruction and its
vowel. Not supported: input (ㅂ with final ㅇ or ㅎ), and the extension port
at the final consonant ㅎ; both raise AheuiError. Programs take no input.

Also here: compose() builds a syllable from its three jamo (the Unicode
formula 0xAC00 + (initial*21 + vowel)*28 + final), and build() turns a grid of
jamo triples into program text; hello.aheui's twin second.aheui is generated
that way (see make_second()).
"""


class AheuiError(ValueError):
    pass


INITIALS = 'ㄱㄲㄴㄷㄸㄹㅁㅂㅃㅅㅆㅇㅈㅉㅊㅋㅌㅍㅎ'
VOWELS = 'ㅏㅐㅑㅒㅓㅔㅕㅖㅗㅘㅙㅚㅛㅜㅝㅞㅟㅠㅡㅢㅣ'
FINALS = ' ㄱㄲㄳㄴㄵㄶㄷㄹㄺㄻㄼㄽㄾㄿㅀㅁㅂㅄㅅㅆㅇㅈㅊㅋㅌㅍㅎ'  # index 0 = none

STROKES = dict(zip('ㄱㄴㄷㄹㅁㅂㅅㅈㅊㅋㅌㅍㄲㄳㄵㄶㄺㄻㄼㄽㄾㄿㅀㅄㅆ',
                   [2, 2, 3, 5, 4, 4, 2, 3, 4, 3, 4, 4, 4, 4, 5, 5, 7, 9, 9, 7, 9, 9, 8, 6, 4]))
MOVES = {'ㅏ': (0, 1), 'ㅓ': (0, -1), 'ㅗ': (-1, 0), 'ㅜ': (1, 0),
         'ㅑ': (0, 2), 'ㅕ': (0, -2), 'ㅛ': (-2, 0), 'ㅠ': (2, 0)}


def compose(initial, vowel, final=' '):
    """One syllable from three jamo; final ' ' (or '') means none."""
    return chr(0xAC00 + (INITIALS.index(initial) * 21 + VOWELS.index(vowel)) * 28
               + FINALS.index(final or ' '))


def decompose(ch):
    n = ord(ch) - 0xAC00
    if not 0 <= n < 11172:
        return None
    return INITIALS[n // 588], VOWELS[n % 588 // 28], FINALS[n % 28]


def build(rows):
    """rows: lists of cells; a cell is 'ㅂㅏㄹ' (final optional) or '.' for a comment."""
    out = []
    for row in rows:
        out.append(''.join('ㆍ' if c == '.' else compose(*(list(c) if len(c) == 3 else list(c) + [' ']))
                           for c in row))
    return '\n'.join(out) + '\n'


def make_second():
    """7 * 6 = 42, printed as a number and then a newline, over two rows.

    Row 0 runs right: push 7, push 6, multiply, move the product to stack ㄱ,
    switch to stack ㄱ, duplicate (and turn down). Row 1 runs left: print the
    number, push 5, duplicate, add (10), print 10 as a character, stop.
    """
    return build([
        ['ㅂㅏㄺ', 'ㅂㅏㅄ', 'ㄸㅏ', 'ㅆㅏㄱ', 'ㅅㅏㄱ', 'ㅃㅜ'],
        ['ㅎㅓ', 'ㅁㅓㅎ', 'ㄷㅓ', 'ㅃㅓ', 'ㅂㅓㄹ', 'ㅁㅓㅇ'],
    ])


def run(src, max_steps=1_000_000):
    rows = [l for l in src.replace('\r', '').split('\n')]
    while rows and not rows[-1]:
        rows.pop()
    if not rows:
        raise AheuiError('empty program')
    width = max(len(r) for r in rows)
    grid = [[decompose(c) for c in r.ljust(width)] for r in rows]
    nr, nc = len(grid), width
    stacks = {f: [] for f in FINALS if f not in ('ㅇ', 'ㅎ')}
    queue = []
    cur = ' '
    r = c = 0
    dr, dc = 1, 0
    out, steps = [], 0

    def store(f):
        if f == 'ㅎ':
            raise AheuiError('the extension port (final consonant ㅎ) is not supported')
        return queue if f == 'ㅇ' else stacks[f]

    def pop(s):
        return s.pop(0) if s is queue else s.pop()

    def push(s, v):
        s.append(v)

    while True:
        steps += 1
        if steps > max_steps:
            raise AheuiError('step limit reached')
        cell = grid[r][c]
        if cell is not None:
            ini, vow, fin = cell
            s = store(cur)
            need = {'ㄷ': 2, 'ㄸ': 2, 'ㄴ': 2, 'ㅌ': 2, 'ㄹ': 2, 'ㅁ': 1, 'ㅃ': 1,
                    'ㅍ': 2, 'ㅆ': 1, 'ㅈ': 2, 'ㅊ': 1}.get(ini, 0)
            if len(s) < need:
                dr, dc = -dr, -dc
            else:
                if ini == 'ㅎ':
                    return ''.join(out), steps
                elif ini in 'ㄷㄸㄴㅌㄹㅈ':
                    a, b = pop(s), pop(s)  # a was on top
                    if ini == 'ㄷ':
                        v = b + a
                    elif ini == 'ㄸ':
                        v = b * a
                    elif ini == 'ㄴ':
                        if a == 0:
                            raise AheuiError('division by zero')
                        v = int(b / a) if abs(b) < 2**52 else b // a
                    elif ini == 'ㅌ':
                        v = b - a
                    elif ini == 'ㄹ':
                        if a == 0:
                            raise AheuiError('modulo by zero')
                        v = b % a
                    else:
                        v = 1 if b >= a else 0
                    push(s, v)
                elif ini == 'ㅁ':
                    v = pop(s)
                    if fin == 'ㅇ':
                        out.append(str(v))
                    elif fin == 'ㅎ':
                        out.append(chr(v))
                elif ini == 'ㅂ':
                    if fin in 'ㅇㅎ':
                        raise AheuiError('input is not supported')
                    push(s, 0 if fin == ' ' else STROKES[fin])
                elif ini == 'ㅃ':
                    if s is queue:
                        s.insert(0, s[0])
                    else:
                        s.append(s[-1])
                elif ini == 'ㅍ':
                    if s is queue:
                        s[0], s[1] = s[1], s[0]
                    else:
                        s[-1], s[-2] = s[-2], s[-1]
                elif ini == 'ㅅ':
                    cur = fin
                elif ini == 'ㅆ':
                    v = pop(s)
                    push(store(fin), v)
                elif ini == 'ㅊ':
                    if pop(s) == 0:
                        dr, dc = -dr, -dc
                if vow in MOVES:
                    dr, dc = MOVES[vow]
                elif vow == 'ㅡ':
                    dr = -dr
                elif vow == 'ㅣ':
                    dc = -dc
                elif vow == 'ㅢ':
                    dr, dc = -dr, -dc
        r, c = (r + dr) % nr, (c + dc) % nc
