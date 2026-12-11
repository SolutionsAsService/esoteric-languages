"""FRACTRAN (John Conway, 1986): a program is a list of fractions; the state is one integer.

run() returns (output, steps). A step is one application of a fraction: the first
fraction in the list for which n times it is a whole number replaces n by that product,
and the scan starts again from the top. Scanning past fractions that do not apply is not
counted, and neither is the check at which no fraction applies and the program halts.

The language has no input or output, so a source file here carries its own frame, one
directive per line, then the fractions (separated by commas or spaces, anywhere after the
directives). A line starting with # is a comment.

    start <product>     the starting integer: factors joined by *, each a number or p^k,
                        for example 2 or 2^3*3^4
    steps <N>           stop after exactly N steps if the program has not halted
                        (without it, a program that does not halt hits the step limit
                        and raises an error)
    show final          print the final integer, and its prime factors over the primes
                        that occur in the program, e.g. 244140625 = 5^12   (default)
    show powers of 2    print the exponent each time the integer is a power of 2,
                        checked after every step, separated by spaces. The starting
                        value is not checked.

Not covered: nothing in the language beyond this frame; integers are unbounded.
"""
import re


class FractranError(ValueError):
    pass


def _product(text):
    n = 1
    for part in text.split('*'):
        part = part.strip()
        m = re.fullmatch(r'(\d+)(?:\^(\d+))?', part)
        if not m:
            raise FractranError(f'bad start factor: {part!r}')
        n *= int(m.group(1)) ** int(m.group(2) or 1)
    return n


def parse(src):
    start, steps, show, rest = None, None, 'final', []
    for line in src.splitlines():
        s = line.strip()
        if not s or s.startswith('#'):
            continue
        if s.startswith('start '):
            start = _product(s[6:])
        elif s.startswith('steps '):
            steps = int(s[6:])
        elif s.startswith('show '):
            show = s[5:].strip()
            if show not in ('final', 'powers of 2'):
                raise FractranError(f'unknown show mode: {show!r}')
        else:
            rest.append(s)
    fracs = []
    for tok in re.split(r'[,\s]+', ' '.join(rest).strip()):
        if not tok:
            continue
        m = re.fullmatch(r'(\d+)/(\d+)', tok)
        if not m or int(m.group(2)) == 0 or int(m.group(1)) == 0:
            raise FractranError(f'not a fraction p/q with p, q > 0: {tok!r}')
        fracs.append((int(m.group(1)), int(m.group(2))))
    if start is None or start < 1:
        raise FractranError('missing "start" directive')
    if not fracs:
        raise FractranError('no fractions')
    return start, steps, show, fracs


def _primes_of(nums):
    ps = set()
    for n in nums:
        d = 2
        while d * d <= n:
            while n % d == 0:
                ps.add(d)
                n //= d
            d += 1
        if n > 1:
            ps.add(n)
    return sorted(ps)


def run(src, max_steps=1_000_000):
    start, cap, show, fracs = parse(src)
    n, steps, found = start, 0, []
    limit = cap if cap is not None else max_steps
    while steps < limit:
        for p, q in fracs:
            if n % q == 0:
                n = n // q * p
                break
        else:
            break
        steps += 1
        if show == 'powers of 2' and n & (n - 1) == 0:
            found.append(str(n.bit_length() - 1))
    else:
        if cap is None:
            raise RuntimeError('step limit')
    if show == 'powers of 2':
        return ' '.join(found), steps
    parts, m = [], n
    for pr in _primes_of([start] + [x for f in fracs for x in f]):
        k = 0
        while m % pr == 0:
            m //= pr
            k += 1
        if k:
            parts.append(f'{pr}^{k}')
    if m > 1:
        parts.append(str(m))
    return f'{n} = ' + ' * '.join(parts) if n > 1 else '1', steps
