"""Labyrinth (Martin Ender): a stack language whose control flow is a maze.

run() returns (output, steps). One step is one command executed: the cell the
pointer stands on is run, then the next direction is chosen from the maze
around it, then the pointer moves one cell. Turning around on a dead end
executes that cell once, as the wiki says, and a junction costs no extra step.

Supported: the whole command set of the wiki page: the two stacks (with the
implicit zeros below them), the digit rule, all arithmetic and bitwise
commands, : ; } { = #, the output commands . ! \\, the no-ops " and ', @, and
the four grid shifts < > ^ v. Walls are every other character, including
spaces, [ and ]. A junction examines the top of the main stack without popping
it; with a negative or positive value it turns left or right, and at a
three-way junction a turn into a wall is reversed, as the wiki describes.
Not supported: reading input (the commands , and ? push -1 and 0, the values
for an empty input), and the random choice at a left-right corridor with a
zero on top, which raises an error so that runs repeat.
The grid is padded to a rectangle; a run stops after a million steps.
"""


class LabyrinthError(ValueError):
    pass


KNOWN = set('"\'@_0123456789)(+-*/%`&|$~:;}{=#,?.!\\<>^v')
DIRS = [(1, 0), (0, 1), (-1, 0), (0, -1)]  # east, south, west, north


def run(src, max_steps=1_000_000):
    lines = src.split('\n')
    w = max((len(l) for l in lines), default=0)
    grid = [list(l.ljust(w)) for l in lines]
    h = len(grid)
    start = None
    for yy in range(h):
        for xx in range(w):
            if grid[yy][xx] in KNOWN:
                start = (xx, yy)
                break
        if start:
            break
    if not start:
        raise LabyrinthError('no command in the program')
    x, y = start
    d = 0  # east
    main, aux, out = [], [], []
    steps = 0

    def open_(px, py):
        return 0 <= px < w and 0 <= py < h and grid[py][px] in KNOWN

    def pop(s):
        return s.pop() if s else 0

    def top():
        return main[-1] if main else 0

    while True:
        c = grid[y][x]
        steps += 1
        if steps > max_steps:
            raise RuntimeError('step limit')
        if c == '@':
            return ''.join(out), steps
        elif c in '"\'':
            pass
        elif c == '_':
            main.append(0)
        elif c.isdigit():
            v = pop(main)
            main.append(v * 10 + int(c) if v >= 0 else v * 10 - int(c))
        elif c == ')':
            main.append(pop(main) + 1)
        elif c == '(':
            main.append(pop(main) - 1)
        elif c in '+-*/%&|$':
            b, a = pop(main), pop(main)
            if c in '/%' and b == 0:
                raise LabyrinthError('division by zero')
            main.append({'+': lambda: a + b, '-': lambda: a - b, '*': lambda: a * b,
                         '/': lambda: a // b, '%': lambda: a % b, '&': lambda: a & b,
                         '|': lambda: a | b, '$': lambda: a ^ b}[c]())
        elif c == '`':
            main.append(-pop(main))
        elif c == '~':
            main.append(~pop(main))
        elif c == ':':
            main.append(top())
        elif c == ';':
            pop(main)
        elif c == '}':
            aux.append(pop(main))
        elif c == '{':
            main.append(pop(aux))
        elif c == '=':
            a, b = pop(main), pop(aux)
            aux.append(a)
            main.append(b)
        elif c == '#':
            main.append(len(main))
        elif c == ',':
            main.append(-1)
        elif c == '?':
            main.append(0)
        elif c == '.':
            v = pop(main)
            if not 0 <= v < 0x110000:
                raise LabyrinthError('cannot print %d as a character' % v)
            out.append(chr(v))
        elif c == '!':
            out.append(str(pop(main)))
        elif c == '\\':
            out.append('\n')
        elif c in '<>':
            n = pop(main)
            r = (y + n) % h
            row = grid[r]
            grid[r] = row[1:] + row[:1] if c == '<' else row[-1:] + row[:-1]
            if r == y:
                x = (x + (-1 if c == '<' else 1)) % w
        elif c in '^v':
            n = pop(main)
            col = (x + n) % w
            cells = [grid[i][col] for i in range(h)]
            cells = cells[1:] + cells[:1] if c == '^' else cells[-1:] + cells[:-1]
            for i in range(h):
                grid[i][col] = cells[i]
            if col == x:
                y = (y + (-1 if c == '^' else 1)) % h
        # choose the next direction
        nb = [i for i, (ddx, ddy) in enumerate(DIRS) if open_(x + ddx, y + ddy)]
        back = (d + 2) % 4
        left, right = (d - 1) % 4, (d + 1) % 4
        if len(nb) >= 3:
            t = top()
            want = d if t == 0 else (left if t < 0 else right)
            if want not in nb:
                want = (want + 2) % 4
            d = want
        elif len(nb) == 2:
            if back in nb:
                d = nb[0] if nb[1] == back else nb[1]
            elif d in nb:
                pass
            else:
                t = top()
                if t == 0:
                    raise LabyrinthError('random choice is not supported')
                d = left if t < 0 else right
        elif len(nb) == 1:
            d = nb[0]
        else:
            continue
        x += DIRS[d][0]
        y += DIRS[d][1]
