"""COW (Sean Heber, 2003 per the Esolang wiki): a Brainfuck variant with twelve moo commands.

run() returns (output, steps). A step is one instruction executed: a command that is
skipped over by MOO, or that is skipped while searching for a match, is not counted,
and mOO counts as one step together with the instruction it executes.

Supported: all twelve commands. Source text is scanned left to right for the twelve
exact words (moo, mOo, moO, mOO, Moo, MOo, MoO, MOO, OOO, MMM, OOM, oom); everything
else is a comment. Memory is an unbounded row of unbounded integers, all 0 at the
start, with a position that may move in both directions. mOO uses the numbering of
the wiki's command table, in the order it lists them: 0 moo, 1 mOo, 2 moO, 3 mOO,
4 Moo, 5 MOo, 6 MoO, 7 MOO, 8 OOO, 9 MMM, 10 OOM, 11 oom (the page itself pins only
2 = moO and 3 = invalid). An invalid code ends the program, as the wiki says.

Not covered: input. Programs here take none, so Moo on a 0 block and oom raise an
error instead of reading, and Moo prints a block outside 0..0x10FFFF as an error.
"""
import re

WORDS = ['moo', 'mOo', 'moO', 'mOO', 'Moo', 'MOo', 'MoO', 'MOO', 'OOO', 'MMM', 'OOM', 'oom']
TOKEN = re.compile('|'.join(WORDS))


class CowError(ValueError):
    pass


def run(src, max_steps=1_000_000):
    code = TOKEN.findall(src)
    n = len(code)
    mem, pos, reg = {}, 0, None
    out, steps, pc = [], 0, 0

    def skip_forward(i):
        """MOO at i with a 0 block: skip the next command, resume after the matching moo."""
        depth, k = 1, i + 2
        while k < n:
            if code[k] == 'MOO':
                depth += 1
            elif code[k] == 'moo':
                depth -= 1
                if depth == 0:
                    return k + 1
            k += 1
        raise CowError('MOO without a matching moo')

    def back_to(i):
        """moo at i: go back to the matching MOO, skipping the command just before the moo."""
        depth, k = 1, i - 2
        while k >= 0:
            if code[k] == 'moo':
                depth += 1
            elif code[k] == 'MOO':
                depth -= 1
                if depth == 0:
                    return k
            k -= 1
        raise CowError('moo without a matching MOO')

    def execute(word, i):
        """Run one command located at index i; return the next pc, or None to end."""
        nonlocal pos, reg
        v = mem.get(pos, 0)
        if word == 'moo':
            return back_to(i)
        if word == 'mOo':
            pos -= 1
        elif word == 'moO':
            pos += 1
        elif word == 'mOO':
            if not 0 <= v < len(WORDS) or v == 3:
                return None
            return execute(WORDS[v], i)
        elif word == 'Moo':
            if v == 0:
                raise CowError('Moo on a 0 block would read input, and programs take none')
            if not 0 < v <= 0x10FFFF:
                raise CowError(f'cannot print block value {v} as a character')
            out.append(chr(v))
        elif word == 'MOo':
            mem[pos] = v - 1
        elif word == 'MoO':
            mem[pos] = v + 1
        elif word == 'MOO':
            if v == 0:
                return skip_forward(i)
        elif word == 'OOO':
            mem[pos] = 0
        elif word == 'MMM':
            if reg is None:
                reg = v
            else:
                mem[pos], reg = reg, None
        elif word == 'OOM':
            out.append(str(v))
        elif word == 'oom':
            raise CowError('oom would read input, and programs take none')
        return i + 1

    while pc is not None and pc < n:
        steps += 1
        if steps > max_steps:
            raise RuntimeError('step limit')
        pc = execute(code[pc], pc)
    return ''.join(out), steps
