"""><> (Fish, Harpyon, 2009): a stack-based language on a two-dimensional grid.

run() returns (output, steps). One step is one cell the instruction pointer
executes, counted when the cell is entered. A space is a cell and counts,
every character read in string mode counts, and the cell a ! or an untaken ?
jumps over does not.

Supported: the whole instruction set except `i` (programs here take no input)
and `x` (random direction, so runs would not repeat). That includes the
direction arrows and mirrors, the trampolines ! and ?, jump ., both quote
characters, 0-9 and a-f, arithmetic and comparisons, the stack operators
including [ ] (new stacks) and r l { } @ $ : ~, the register &, o and n output,
and g and p on the codebox. Division produces an integer when it divides
exactly and a float otherwise. The grid is padded to a rectangle with spaces
and the pointer wraps at its edges; p cannot write outside that rectangle.
Any error ends the run with the ><> message, something smells fishy...
"""


class FishError(ValueError):
    pass


def _fmt(v):
    if isinstance(v, float):
        return repr(v)
    return str(v)


def run(src, max_steps=1_000_000):
    lines = src.split('\n')
    while lines and not lines[-1].strip():
        lines.pop()
    if not lines:
        raise FishError('something smells fishy... (empty program)')
    w = max(len(l) for l in lines)
    grid = [list(l.ljust(w)) for l in lines]
    h = len(grid)
    x = y = 0
    dx, dy = 1, 0
    stacks = [[]]
    regs = [None]
    st = stacks[-1]
    out = []
    steps = 0
    quote = None

    def fish(msg):
        return FishError('something smells fishy... (' + msg + ')')

    def pop():
        if not st:
            raise fish('pop from an empty stack')
        return st.pop()

    def num(v):
        return v

    def step_pos():
        nonlocal x, y
        x = (x + dx) % w
        y = (y + dy) % h

    while True:
        ch = grid[y][x]
        steps += 1
        if steps > max_steps:
            raise RuntimeError('step limit')
        skip = False
        if quote:
            if ch == quote:
                quote = None
            else:
                st.append(ord(ch))
        elif ch in '"\'':
            quote = ch
        elif ch == ' ':
            pass
        elif ch == '>':
            dx, dy = 1, 0
        elif ch == '<':
            dx, dy = -1, 0
        elif ch == '^':
            dx, dy = 0, -1
        elif ch == 'v':
            dx, dy = 0, 1
        elif ch == '/':
            dx, dy = -dy, -dx
        elif ch == '\\':
            dx, dy = dy, dx
        elif ch == '|':
            dx = -dx
        elif ch == '_':
            dy = -dy
        elif ch == '#':
            dx, dy = -dx, -dy
        elif ch == '!':
            skip = True
        elif ch == '?':
            if not pop():
                skip = True
        elif ch == '.':
            ty, tx = pop(), pop()
            if not (0 <= int(tx) < w and 0 <= int(ty) < h):
                raise fish('jump outside the codebox')
            x, y = int(tx), int(ty)
        elif ch in '0123456789abcdef':
            st.append(int(ch, 16))
        elif ch in '+-*,%':
            b, a = pop(), pop()
            if ch == '+':
                r = a + b
            elif ch == '-':
                r = a - b
            elif ch == '*':
                r = a * b
            elif ch == ',':
                if b == 0:
                    raise fish('division by zero')
                r = a // b if a % b == 0 else a / b
            else:
                if b == 0:
                    raise fish('division by zero')
                r = a % b
            st.append(r)
        elif ch == '=':
            b, a = pop(), pop()
            st.append(1 if a == b else 0)
        elif ch == ')':
            b, a = pop(), pop()
            st.append(1 if a > b else 0)
        elif ch == '(':
            b, a = pop(), pop()
            st.append(1 if a < b else 0)
        elif ch == ':':
            v = pop()
            st.extend([v, v])
        elif ch == '~':
            pop()
        elif ch == '$':
            b, a = pop(), pop()
            st.extend([b, a])
        elif ch == '@':
            c, b, a = pop(), pop(), pop()
            st.extend([c, a, b])
        elif ch == '}':
            if st:
                st.insert(0, st.pop())
        elif ch == '{':
            if st:
                st.append(st.pop(0))
        elif ch == 'r':
            st.reverse()
        elif ch == 'l':
            st.append(len(st))
        elif ch == '[':
            n = int(pop())
            if n < 0 or n > len(st):
                raise fish('bad stack size for [')
            new = st[len(st) - n:]
            del st[len(st) - n:]
            stacks.append(new)
            regs.append(None)
            st = new
        elif ch == ']':
            if len(stacks) == 1:
                st.clear()
                regs[-1] = None
            else:
                old = stacks.pop()
                regs.pop()
                st = stacks[-1]
                st.extend(old)
        elif ch == 'o':
            v = pop()
            if v != int(v) or not 0 <= v < 0x110000:
                raise fish('cannot print that as a character')
            out.append(chr(int(v)))
        elif ch == 'n':
            out.append(_fmt(pop()))
        elif ch == '&':
            if regs[-1] is None:
                regs[-1] = pop()
            else:
                st.append(regs[-1])
                regs[-1] = None
        elif ch == 'g':
            gy, gx = int(pop()), int(pop())
            c = grid[gy][gx] if 0 <= gx < w and 0 <= gy < h else ' '
            st.append(0 if c == ' ' else ord(c))
        elif ch == 'p':
            py, px, v = int(pop()), int(pop()), int(pop())
            if not (0 <= px < w and 0 <= py < h):
                raise fish('p outside the codebox')
            grid[py][px] = chr(v)
        elif ch == ';':
            return ''.join(out), steps
        elif ch in 'ix':
            raise fish(ch + ' is not supported here')
        else:
            raise fish('invalid instruction ' + repr(ch))
        step_pos()
        if skip:
            step_pos()
