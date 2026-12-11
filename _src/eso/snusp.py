"""SNUSP (Daniel Brockman, around 2003): Brainfuck on a two-dimensional code space.

run() returns (output, steps). One step is one cell executed: the instruction
under the pointer is carried out and the pointer then moves one cell in its
direction. A cell skipped by ! or by a taken ? is not executed and not
counted; the extra move that # makes after returning is not a step either.

Supported: Core SNUSP (< > + - . \\ / ! ?) and Modular SNUSP (@ enter, # leave),
with the start marker $ (otherwise the top-left cell). Every other character
is a no-op, so = and | and letters can draw paths and labels. The code space is
padded to a rectangle and is not toroidal: the run ends when the pointer
leaves it, or when # is executed with an empty call stack. The tape is
unbounded in both directions and holds unbounded integers. When ENTER is
undone by LEAVE, the pointer goes back to the @ with its saved direction and
moves one step on, which skips the cell after the @, and then the usual move
follows.
Not supported: Bloated SNUSP (: ; & %) and reading input, since programs here
take no input (a , raises an error). The characters : ; & % are no-ops.
A run stops after a million steps.
"""


class SnuspError(ValueError):
    pass


def run(src, max_steps=1_000_000):
    lines = src.split('\n')
    w = max((len(l) for l in lines), default=0)
    grid = [l.ljust(w) for l in lines]
    h = len(grid)
    x = y = 0
    for yy, l in enumerate(grid):
        if '$' in l:
            x, y = l.index('$'), yy
            break
    dx, dy = 1, 0
    tape, ptr = {}, 0
    calls = []
    out = []
    steps = 0

    def move():
        nonlocal x, y
        x += dx
        y += dy
        return 0 <= x < w and 0 <= y < h

    if not (w and h):
        raise SnuspError('empty program')
    while True:
        c = grid[y][x]
        steps += 1
        if steps > max_steps:
            raise RuntimeError('step limit')
        skip = False
        if c == '>':
            ptr += 1
        elif c == '<':
            ptr -= 1
        elif c == '+':
            tape[ptr] = tape.get(ptr, 0) + 1
        elif c == '-':
            tape[ptr] = tape.get(ptr, 0) - 1
        elif c == '.':
            v = tape.get(ptr, 0)
            if not 0 <= v < 0x110000:
                raise SnuspError('cannot print %d as a character' % v)
            out.append(chr(v))
        elif c == ',':
            raise SnuspError('programs here take no input')
        elif c == '\\':
            dx, dy = dy, dx
        elif c == '/':
            dx, dy = -dy, -dx
        elif c == '!':
            skip = True
        elif c == '?':
            skip = tape.get(ptr, 0) == 0
        elif c == '@':
            calls.append((x, y, dx, dy))
        elif c == '#':
            if not calls:
                return ''.join(out), steps
            x, y, dx, dy = calls.pop()
            skip = True
        if not move():
            return ''.join(out), steps
        if skip and not move():
            return ''.join(out), steps
