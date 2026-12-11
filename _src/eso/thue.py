"""Thue (John Colagioia, 2000): a program is a set of string-rewriting rules.

A reference interpreter. run() returns (output, steps). A step is one rule
application. The real language picks any applicable rule and any occurrence at
random; this interpreter fixes both so every run is the same: scan the rules in
file order, take the first whose left side occurs in the state, and rewrite its
leftmost occurrence. The programs shipped here do not depend on that choice
except pairs.thue, which relies on the rule order on purpose.

Format: lines  lhs::=rhs  then a line holding only  ::=  then the initial state
(the lines after it, joined with newlines, trailing newline dropped). Output: a
rule  lhs::=~text  deletes the match and prints text with no newline added; if
text is empty it prints one newline (the convention the wiki credits to Laurent
Vogel). The program stops when no rule applies.

Not supported: the ::: input rule (ThueError), and a rule with an empty left
side and non-empty right side (ThueError). More than max_steps steps stops the
run with ThueError.
"""


class ThueError(ValueError):
    pass


def parse(src):
    rules, lines, i = [], src.split('\n'), 0
    while True:
        if i >= len(lines):
            raise ThueError('missing the ::= line that ends the rules')
        line = lines[i]
        i += 1
        if '::=' not in line:
            if line.strip() == '':
                continue
            raise ThueError(f'not a rule: {line!r}')
        lhs, rhs = line.split('::=', 1)
        if lhs.strip() == '' and rhs.strip() == '':
            break
        if lhs == '':
            raise ThueError('empty left side with a right side')
        if rhs == ':::':
            raise ThueError('input rules (:::) are not supported')
        rules.append((lhs, rhs))
    state = '\n'.join(lines[i:])
    if state.endswith('\n'):
        state = state[:-1]
    return rules, state


def run(src, max_steps=1_000_000):
    rules, state = parse(src)
    out, steps = [], 0
    while True:
        for lhs, rhs in rules:
            k = state.find(lhs)
            if k >= 0:
                break
        else:
            return ''.join(out), steps
        steps += 1
        if steps > max_steps:
            raise ThueError('step limit reached')
        if rhs.startswith('~'):
            out.append(rhs[1:] if rhs[1:] else '\n')
            rhs = ''
        state = state[:k] + rhs + state[k + len(lhs):]
