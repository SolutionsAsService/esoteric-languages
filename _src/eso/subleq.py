"""Subleq (one instruction, subtract and branch if less than or equal to zero).

A reference interpreter. run() returns (output, steps). A step is one
instruction executed: three words A B C at the instruction pointer.

Source: integers separated by whitespace (newlines are only for reading), loaded
at address 0. Execution starts at 0. Instruction A B C: if B is -1, print the
character whose code is mem[A] and go on to the next instruction (the wiki's
output convention, where C is the next address anyway); otherwise
mem[B] -= mem[A], and if the new value is <= 0 jump to C, else go to the next
instruction (ip + 3). Jumping to any negative address halts. Words are
unbounded Python integers.

Not supported: input (A = -1 raises SubleqError), and reading or writing outside
memory (SubleqError). More than max_steps steps stops with SubleqError.
"""


class SubleqError(ValueError):
    pass


def run(src, max_steps=1_000_000):
    try:
        mem = [int(t) for t in src.split()]
    except ValueError as e:
        raise SubleqError(f'not an integer: {e}')
    out, steps, ip = [], 0, 0

    def at(a):
        if not 0 <= a < len(mem):
            raise SubleqError(f'address {a} is outside memory')
        return mem[a]

    while ip >= 0:
        steps += 1
        if steps > max_steps:
            raise SubleqError('step limit reached')
        a, b, c = at(ip), at(ip + 1), at(ip + 2)
        if a == -1:
            raise SubleqError('input is not supported')
        if b == -1:
            v = at(a)
            if not 0 <= v < 0x110000:
                raise SubleqError(f'cannot print code {v}')
            out.append(chr(v))
            ip += 3
            continue
        at(a), at(b)
        mem[b] -= mem[a]
        ip = c if mem[b] <= 0 else ip + 3
    return ''.join(out), steps
