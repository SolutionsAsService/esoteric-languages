"""Prelude (Nikita Ayzikovsky, 2005): parallel voices, one stack each, run in columns.

A reference interpreter for Prelude as the Esolang wiki describes it. run()
returns (output, steps); a step is one column executed: every voice's cell in
that column runs at once, and then the program counter moves to the next column
(or jumps, for a loop). A column skipped by a loop jump costs nothing.

Supported: any number of voices (lines of text); the commands 0-9 + - # ( ) ^ v !
and ? (which pushes 0, since programs take no input); any other character is a
no-op; a line holding only * splits the program into blocks whose lines
continue the voices of the block before; short voices are padded with no-ops.
All stacks start as an infinite supply of zeros. In a column all voices read
the stacks as they were before the column, and all writes land afterwards.
Details the wiki leaves open are settled like this (our choices):
  * ^ in the top voice reads the bottom voice, and v in the bottom voice reads
    the top voice (the wiki marks this as unconfirmed);
  * ( and ) test the top of their own voice's stack, as it was before the column;
    the other voices' cells in that column still run; a ( that skips jumps to
    the column after its matching ), and a ) that repeats jumps to the column
    after its matching (;
  * two voices with a paren in one column, or unmatched parens, are errors;
  * ! prints the popped number as a character (it must be 0-255; output of
    several voices in one column goes top voice first);
  * numbers are Python integers.
Output of numbers is not a feature of the language (! prints characters).
"""


class PreludeError(ValueError):
    pass


def parse(src):
    lines = src.replace('\r', '').split('\n')
    blocks, cur = [], []
    for line in lines:
        if line.strip() == '*':
            blocks.append(cur)
            cur = []
        elif line.strip() or cur:
            cur.append(line)
    blocks.append(cur)
    blocks = [b for b in blocks if b]
    while blocks and not blocks[-1]:
        blocks.pop()
    # drop trailing empty lines of each block
    for b in blocks:
        while b and not b[-1].strip():
            b.pop()
    if not blocks:
        raise PreludeError('empty program')
    n = len(blocks[0])
    if any(len(b) != n for b in blocks):
        raise PreludeError('every block of a program must have the same number of voices')
    voices = [''.join(b[i] for b in blocks) for i in range(n)]
    width = max(len(v) for v in voices)
    return [v.ljust(width) for v in voices]


def run(src, max_steps=1_000_000):
    voices = parse(src)
    nv, width = len(voices), len(voices[0])
    # match the parens, column by column
    owner, match, opens = {}, {}, []
    for c in range(width):
        marks = [(i, voices[i][c]) for i in range(nv) if voices[i][c] in '()']
        if len(marks) > 1:
            raise PreludeError(f'column {c}: more than one paren at once')
        if marks:
            i, ch = marks[0]
            owner[c] = i
            if ch == '(':
                opens.append(c)
            else:
                if not opens:
                    raise PreludeError(f'column {c}: ) without (')
                o = opens.pop()
                match[o], match[c] = c, o
    if opens:
        raise PreludeError('( without )')

    stacks = [[] for _ in range(nv)]

    def top(i):
        return stacks[i][-1] if stacks[i] else 0

    out, steps, pc = [], 0, 0
    while pc < width:
        steps += 1
        if steps > max_steps:
            raise PreludeError('step limit reached')
        snap = [top(i) for i in range(nv)]
        pops, pushes = [0] * nv, [[] for _ in range(nv)]
        # read the pre-column stacks without changing them
        depth = [list(s[-2:]) for s in stacks]
        nxt = pc + 1
        for i in range(nv):
            ch = voices[i][pc]
            d = ([0, 0] + depth[i])[-2:]  # [second, top] with zeros below
            if ch.isdigit() and ch.isascii():
                pushes[i].append(int(ch))
            elif ch == '+':
                pops[i], pushes[i] = 2, [d[1] + d[0]]
            elif ch == '-':
                pops[i], pushes[i] = 2, [d[0] - d[1]]
            elif ch == '#':
                pops[i] = 1
            elif ch == '^':
                pushes[i].append(snap[(i - 1) % nv])
            elif ch == 'v':
                pushes[i].append(snap[(i + 1) % nv])
            elif ch == '?':
                pushes[i].append(0)
            elif ch == '!':
                pops[i] = 1
                if not 0 <= snap[i] <= 255:
                    raise PreludeError(f'column {pc}: {snap[i]} is not a character code')
                out.append(chr(snap[i]))
            elif ch == '(':
                if snap[i] == 0:
                    nxt = match[pc] + 1
            elif ch == ')':
                if snap[i] != 0:
                    nxt = match[pc] + 1
        for i in range(nv):
            for _ in range(pops[i]):
                if stacks[i]:
                    stacks[i].pop()
            stacks[i].extend(pushes[i])
        pc = nxt
    return ''.join(out), steps


def number_cells(n):
    """Cells that leave n on the stack: a digit, then 'd+' pairs of nines and a remainder."""
    if n < 10:
        return str(n)
    q, r = divmod(n, 9)
    return '9' + '9+' * (q - 1) + (f'{r}+' if r else '')


def make_hello(width=60):
    """Hello, World! and a newline. Voice 0 builds each character code from nines
    and + (see number_cells), then drops it with # in the same column in which
    voice 1 copies it with ^; voice 1 prints it with ! one column later, while
    voice 0 is already starting the next character. Long lines are wrapped with *."""
    v0, v1 = '', ''
    pending = False
    for ch in 'Hello, World!\n':
        s = number_cells(ord(ch))
        # the previous character's ! lands on this character's first column
        v1 += ('!' if pending else '') + '.' * (len(s) - (1 if pending else 0))
        v0 += s
        # voice 0 drops (#), voice 1 copies (^) in the same column
        v0 += '#'
        v1 += '^'
        pending = True
    v0 += '.'
    v1 += '!'
    lines = []
    for i in range(0, len(v0), width):
        lines.append(v0[i:i + width] + '\n' + v1[i:i + width] + '\n')
    return '*\n'.join(lines)


def make_count():
    """Counts down 5 4 3 2 1 with a loop. Voice 0 holds the counter; voice 1 copies
    it (^), adds 48 in six small additions to make the digit's character code, and
    prints it with !, while voice 0 takes 1 off (1 then -). The ( ) pair is in voice 0."""
    add48 = '9+' * 5 + '3+'
    n = len(add48)
    v1 = '..' + '^' + add48 + '!' + '.'
    v0 = '5(' + '.' + '1-' + '.' * (n - 2) + '.' + ')'
    assert len(v0) == len(v1), (len(v0), len(v1))
    return v0 + '\n' + v1 + '\n'
