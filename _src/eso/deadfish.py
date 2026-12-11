"""Deadfish (Jonathan Todd Skinner, 2006 per the Esolang wiki): four commands on one number.

run() returns (output, steps). A step is one command executed (i, d, s, o or h).
Source characters other than the five commands and whitespace are an error here
(the original shell only prints a newline for them and carries on).

Supported: i (add 1), d (subtract 1), s (square), o (print the number followed by a
newline), and the optional h (halt). The accumulator starts at 0 and is an unbounded
integer. After i, d or s it is reset to 0 if it equals -1 or 256, as in the C
original described on the wiki. Programs take no input.
"""


class DeadfishError(ValueError):
    pass


def run(src, max_steps=1_000_000):
    acc, out, steps = 0, [], 0
    for ch in src:
        if ch.isspace():
            continue
        if ch not in 'idsoh':
            raise DeadfishError(f'not a Deadfish command: {ch!r}')
        steps += 1
        if steps > max_steps:
            raise RuntimeError('step limit')
        if ch == 'h':
            break
        if ch == 'o':
            out.append(f'{acc}\n')
            continue
        acc = acc + 1 if ch == 'i' else acc - 1 if ch == 'd' else acc * acc
        if acc == -1 or acc == 256:
            acc = 0
    return ''.join(out), steps
