"""Underload (ais523, 2006): a stack language whose values are strings of code.

A reference interpreter for the whole language as the Esolang wiki describes it.
run() returns (output, steps). A step is one command executed: each of
~ : ! * a ^ S counts one, and each (...) group pushed counts one (the whole
group, not its characters). Evaluating with ^ puts the popped text in front of
the rest of the program, so a program may rewrite itself while it runs.

Supported: all eight commands, nested parentheses, whitespace between commands
(ignored). Not supported: the reserved characters [ ] < > and the " quote; they
raise UnderloadError. Programs take no input. A program that runs more than
max_steps steps stops with UnderloadError.
"""


class UnderloadError(ValueError):
    pass


def run(src, max_steps=1_000_000):
    # code is a stack of [text, index] frames; the top frame runs first.
    frames = [[src, 0]]
    stack, out, steps = [], [], 0
    while frames:
        fr = frames[-1]
        text, i = fr
        if i >= len(text):
            frames.pop()
            continue
        ch = text[i]
        fr[1] = i + 1
        if ch.isspace():
            continue
        steps += 1
        if steps > max_steps:
            raise UnderloadError('step limit reached')
        if ch == '(':
            depth, j = 1, i + 1
            while j < len(text) and depth:
                if text[j] == '(':
                    depth += 1
                elif text[j] == ')':
                    depth -= 1
                j += 1
            if depth:
                raise UnderloadError('unbalanced (')
            stack.append(text[i + 1:j - 1])
            fr[1] = j
        elif ch == ')':
            raise UnderloadError('unbalanced )')
        elif ch in '[]<>"':
            raise UnderloadError(f'reserved character {ch!r}')
        elif ch in '~:!*aS^':
            need = 2 if ch in '~*' else 1
            if len(stack) < need:
                raise UnderloadError(f'{ch} needs {need} item(s) on the stack')
            if ch == '~':
                stack[-1], stack[-2] = stack[-2], stack[-1]
            elif ch == ':':
                stack.append(stack[-1])
            elif ch == '!':
                stack.pop()
            elif ch == '*':
                top = stack.pop()
                stack[-1] += top
            elif ch == 'a':
                stack[-1] = '(' + stack[-1] + ')'
            elif ch == 'S':
                out.append(stack.pop())
            else:  # ^
                frames.append([stack.pop(), 0])
        else:
            raise UnderloadError(f'not an Underload command: {ch!r}')
    return ''.join(out), steps
