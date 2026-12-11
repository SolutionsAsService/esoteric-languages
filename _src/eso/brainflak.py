"""Brain-Flak (DJMcMayhem, 2016): a stack language written only in brackets.

A reference interpreter for the language as the Esolang wiki describes it.
run() returns (output, steps). A step is one bracket group evaluated: each
nilad () [] {} <> counts one, each monad (...) [...] <...> counts one when it
finishes, and each {...} loop counts one for every time its condition is
tested (once per pass, plus the test that fails).

Supported: all eight brackets, two stacks (left active at the start), popping
an empty stack gives 0, # to the end of the line is a comment (as in the
original Ruby interpreter). Programs take no command-line arguments.

Output is this site's choice: when the program ends, the values left on the
active stack are printed as characters, from the bottom of the stack to the top.
(The wiki says each value is printed on a line; characters make a text Hello
World possible. The wiki's quine reproduces its own text with this order, which
is how the order was settled.)
The other stack is ignored. Unbalanced brackets raise BrainFlakError.

The generator below shows how a number is built: see push_number().
"""


class BrainFlakError(ValueError):
    pass


def parse(src):
    code = []
    for line in src.split('\n'):
        code.append(line.split('#', 1)[0])
    pairs = {'(': ')', '[': ']', '{': '}', '<': '>'}
    stack, root = [], []
    cur = root
    for ch in ''.join(code):
        if ch in pairs:
            node = (ch, [])
            cur.append(node)
            stack.append((cur, ch))
            cur = node[1]
        elif ch in ')]}>':
            if not stack:
                raise BrainFlakError(f'unmatched {ch}')
            cur, opener = stack.pop()
            if pairs[opener] != ch:
                raise BrainFlakError(f'{opener} closed by {ch}')
        # every other character is ignored
    if stack:
        raise BrainFlakError('unclosed ' + stack[-1][1])
    # a nilad is a bracket pair with nothing inside
    return root


def run(src, max_steps=5_000_000):
    prog = parse(src)
    stacks = [[], []]
    st = {'a': 0, 'steps': 0}

    def tick():
        st['steps'] += 1
        if st['steps'] > max_steps:
            raise BrainFlakError('step limit reached')

    def seq(nodes):
        total = 0
        for kind, body in nodes:
            if not body and kind != '{':
                tick()
                if kind == '(':
                    total += 1
                elif kind == '[':
                    total += len(stacks[st['a']])
                else:  # '<'
                    st['a'] ^= 1
            elif not body:  # {}
                tick()
                s = stacks[st['a']]
                total += s.pop() if s else 0
            elif kind == '(':
                v = seq(body)
                stacks[st['a']].append(v)
                tick()
                total += v
            elif kind == '[':
                total -= seq(body)
                tick()
            elif kind == '<':
                seq(body)
                tick()
            else:  # { ... } loop
                while True:
                    tick()
                    s = stacks[st['a']]
                    if not s or s[-1] == 0:
                        break
                    total += seq(body)
        return total

    import sys
    old = sys.getrecursionlimit()
    sys.setrecursionlimit(max(old, 10000))
    try:
        seq(prog)
    finally:
        sys.setrecursionlimit(old)
    final = stacks[st['a']]
    try:
        return ''.join(chr(v) for v in final), st['steps']
    except (ValueError, OverflowError):
        raise BrainFlakError('a value left on the stack is not a character')


def push_number(n):
    """Brain-Flak that pushes n on the active stack and leaves that stack active.

    Small n is just n copies of () inside one pair: (()()()) pushes 3. A
    larger n is built as a*b + r by a loop with the counter on the other stack:

        (r)                 push r, the remainder, on the active stack
                            (r = 0 is written (()[()]), 1 minus 1)
        <>(()...a times)    switch, push the counter a on the other stack
        {({}[()]<           while the counter is not 0: pop it, and push it
          <>({}()...b)<>    minus one back; meanwhile (inside <...>) switch back,
        >)}                 add b to the number under it, switch again
        {}<>                drop the final 0 counter, switch back

    The cheapest (a, b, r) by length is chosen; the literal wins for small n.
    """
    best = '(' + '()' * n + ')'
    for a in range(2, 30):
        for b in range(2, 30):
            r = n - a * b
            if r < 0 or r > 12:
                continue
            code = ('(' + ('()' * r or '()[()]') + ')<>(' + '()' * a + '){({}[()]<<>({}' + '()' * b
                    + ')<>>)}{}<>')
            if len(code) < len(best):
                best = code
    return best


def make_hello():
    """Hello, World! as Brain-Flak: push each character's code in order, so the
    bottom of the stack is H and the output reads left to right."""
    return ''.join(push_number(ord(c)) for c in 'Hello, World!') + '\n'


def make_count():
    """Prints 54321. Push 5; while the counter is not 0, copy it to the other
    stack plus 48 (the code of '0'), then count down; finally switch to the
    other stack, whose bottom is the digit 5."""
    plus48 = '({}' + '()' * 48 + ')'
    # a shorter 48 is 6 * 8 but the literal keeps the example readable
    body = '(({})<>)' + plus48 + '<>({}[()])'
    return push_number(5) + '{' + body + '}<>\n'
