"""Unary (Lode Vandevenne, 2005): a Brainfuck program written as a count of zeros.

A reference interpreter that decodes a Unary program into Brainfuck and runs it.
run() returns (output, steps); a step is one Brainfuck command executed by the
decoded program. Decoding costs no steps.

A real Unary file is N zeros in a row, and N is astronomical: this site's Hello
World would need about 6.9e95 of them, more bytes than there are atoms on
Earth. So the program file here holds N written out in DECIMAL, which is the
same program in a different notation. run() accepts either form:
  * a decimal number whose first digit is not 0 (the shipped form), or
  * a true Unary program, a string of only 0 digits, whose length is N
    (only practical for small N, such as the wiki's 108-zero ',.').

Decoding follows the wiki: write N in binary, drop the leading 1, read the rest
in groups of three bits, > < + - . , [ ] being 000 001 010 011 100 101 110 111.
A bit count that is not a multiple of three, or unbalanced brackets, raise
UnaryError. The Brainfuck part has a 30000-cell tape of wrapping bytes; input
is not available, so a , command stores 0 (the wiki's cat program expects EOF
to read as 0). Pure standard library.
"""


class UnaryError(ValueError):
    pass


CODES = {'>': '000', '<': '001', '+': '010', '-': '011',
         '.': '100', ',': '101', '[': '110', ']': '111'}
BACK = {v: k for k, v in CODES.items()}

HELLO_BF = ('++++++++[>++++[>++>+++>+++>+<<<<-]>+>+>->>+[<]<-]>>.>---.+++++++..+++.'
            '>>.<-.<.+++.------.--------.>>+.>++.')
COUNT_BF = '++++++[>++++++++<-]>+++++>+++++[<.->-]'


def encode(bf):
    """Brainfuck text -> the Unary number N (the length of the file in zeros)."""
    bf = [c for c in bf if c in CODES]
    return int('1' + ''.join(CODES[c] for c in bf), 2)


def decode(n):
    """The Unary number N -> Brainfuck text."""
    if n < 1:
        raise UnaryError('a Unary program needs at least one zero')
    bits = bin(n)[3:]  # drop '0b' and the leading 1
    if len(bits) % 3:
        raise UnaryError(f'{len(bits)} bits after the leading 1 is not a multiple of 3')
    return ''.join(BACK[bits[i:i + 3]] for i in range(0, len(bits), 3))


def number_of(src):
    s = ''.join(src.split())
    if not s or not s.isdigit():
        raise UnaryError('a Unary file is a decimal number, or only zeros')
    if set(s) == {'0'}:
        return len(s)
    if s[0] == '0':
        raise UnaryError('a decimal number must not start with 0')
    return int(s)


def run_bf(bf, max_steps=10_000_000):
    prog = list(bf)
    jump, stack = {}, []
    for i, c in enumerate(prog):
        if c == '[':
            stack.append(i)
        elif c == ']':
            if not stack:
                raise UnaryError('unbalanced ]')
            j = stack.pop()
            jump[i], jump[j] = j, i
    if stack:
        raise UnaryError('unbalanced [')
    tape, p, ip, out, steps = [0] * 30000, 0, 0, [], 0
    while ip < len(prog):
        c = prog[ip]
        steps += 1
        if steps > max_steps:
            raise UnaryError('step limit reached')
        if c == '>':
            p += 1
            if p >= len(tape):
                raise UnaryError('the tape pointer ran off the right end')
        elif c == '<':
            p -= 1
            if p < 0:
                raise UnaryError('the tape pointer ran off the left end')
        elif c == '+':
            tape[p] = (tape[p] + 1) % 256
        elif c == '-':
            tape[p] = (tape[p] - 1) % 256
        elif c == '.':
            out.append(chr(tape[p]))
        elif c == ',':
            tape[p] = 0
        elif c == '[' and tape[p] == 0:
            ip = jump[ip]
        elif c == ']' and tape[p] != 0:
            ip = jump[ip]
        ip += 1
    return ''.join(out), steps


def run(src, max_steps=10_000_000):
    return run_bf(decode(number_of(src)), max_steps)


def make_hello():
    """The shipped program text: N for HELLO_BF, in decimal."""
    return str(encode(HELLO_BF)) + '\n'


def make_count():
    return str(encode(COUNT_BF)) + '\n'
