"""Chicken (Torbjorn Soderstedt, 2013 per the Esolang wiki): a program is lines of the word "chicken".

run() returns (output, steps). The number of chickens on a line is that line's opcode.
A step is one opcode executed: pick counts once for itself and its operand line, and
the final exit (explicit, or the one padded after the code) counts as a step.

Memory is one list, as the wiki describes: cell 0 refers to the list itself, cell 1 holds
the input (always the empty string here), then one cell per source line, then a padded
exit (0), then the working stack that grows from there. Opcodes: 0 axe (exit), 1 chicken
(push "chicken"), 2 add, 3 fox, 4 rooster, 5 compare, 6 pick, 7 peck, 8 fr (jump),
9 BBQ, and n >= 10 pushes n - 10.

Choices the wiki leaves open, taken here: for add, fox, rooster and compare the value
below the top is the left operand. add joins as text when either side is text, fox and
rooster need numbers, compare is true for equal values of the same kind. A jump adds the
offset to the position of the jump instruction and then moves on one, so offset 0 falls
through. Output is the top of the stack at exit as text, with each &#N; turned into the
character N. Booleans are 0/1 for arithmetic and print as true/false.

Not covered: JavaScript's loose typing (NaN, undefined), input (pick from source 1 always
fails: there is none), pick sources other than 0 and 1, and the wiki's own Hello World
program, which uses a pick source of 3 that this interpreter does not model.

make_hello() builds the Hello World program: each character is pushed as a number (a
literal, or a product with an optional sum) and turned into &#N; by opcode 9, and the
pieces are joined with opcode 2. The text ends with an empty line: opcode 0.
"""
import re

WORD = re.compile(r'\bchicken\b')


class ChickenError(ValueError):
    pass


def parse(src):
    return [len(WORD.findall(line)) for line in src.split('\n')]


def _num(v):
    if isinstance(v, bool):
        return int(v)
    if isinstance(v, int):
        return v
    raise ChickenError('arithmetic on text')


def _text(v):
    if isinstance(v, bool):
        return 'true' if v else 'false'
    return str(v)


def run(src, max_steps=1_000_000):
    mem = [None, ''] + parse(src) + [0]
    mem[0] = mem  # cell 0 is the memory itself
    base = len(mem)
    ip, steps = 2, 0

    def pop():
        if len(mem) <= base:
            raise ChickenError('the stack is empty')
        return mem.pop()

    while True:
        if not 0 <= ip < len(mem):
            raise ChickenError('ran off the end of memory')
        steps += 1
        if steps > max_steps:
            raise RuntimeError('step limit')
        op = mem[ip]
        if not isinstance(op, int) or isinstance(op, bool):
            raise ChickenError('an instruction cell holds a non-number')
        if op == 0:
            break
        if op == 1:
            mem.append('chicken')
        elif op in (2, 3, 4, 5):
            a, b = pop(), pop()
            if op == 2:
                mem.append(_text(b) + _text(a) if isinstance(a, str) or isinstance(b, str)
                           else _num(b) + _num(a))
            elif op == 3:
                mem.append(_num(b) - _num(a))
            elif op == 4:
                mem.append(_num(b) * _num(a))
            else:
                mem.append(type(a) is type(b) and a == b)
        elif op == 6:
            addr = pop()
            ip += 1
            src_kind = mem[ip] if ip < len(mem) else 0
            if src_kind == 0:
                if not isinstance(addr, int) or not 0 <= addr < len(mem):
                    raise ChickenError('pick from outside memory')
                mem.append(mem[addr])
            elif src_kind == 1:
                raise ChickenError('pick from the input: there is none')
            else:
                raise ChickenError(f'pick source {src_kind} is not supported')
        elif op == 7:
            addr, val = pop(), pop()
            if not isinstance(addr, int) or not 0 <= addr < len(mem):
                raise ChickenError('peck outside memory')
            mem[addr] = val
        elif op == 8:
            off, cond = _num(pop()), pop()
            if cond not in (0, False, '', None):
                ip += off
        elif op == 9:
            mem.append('&#' + _text(pop()) + ';')
        else:
            mem.append(op - 10)
        ip += 1
    if len(mem) <= base:
        raise ChickenError('nothing on the stack to print')
    text = _text(mem[-1])
    return re.sub(r'&#(\d+);', lambda m: chr(int(m.group(1))), text), steps


def _number_ops(n):
    """Cheapest opcode list (by chicken count) that leaves n on the stack: literal, p*q, or p*q+r."""
    def cost(ops):
        return sum(ops)
    best = [n + 10]
    for p in range(2, n + 1):
        for q in range(p, n + 1):
            if p * q > n:
                break
            r = n - p * q
            ops = [p + 10, q + 10, 4] + ([r + 10, 2] if r else [])
            if cost(ops) < cost(best):
                best = ops
    return best


def make_hello(text='Hello, World!'):
    lines = []
    for i, ch in enumerate(text):
        lines += _number_ops(ord(ch)) + [9] + ([2] if i else [])
    lines.append(0)  # the last, empty line is the explicit exit
    return '\n'.join(' '.join(['chicken'] * k) for k in lines)


if __name__ == '__main__':
    import sys
    sys.stdout.write(make_hello())
