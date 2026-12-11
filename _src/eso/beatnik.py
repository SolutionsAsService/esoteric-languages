"""Beatnik (Cliff L. Biffle, 2001): a stack language written as English-looking text.

A reference-style interpreter. run() returns (output, steps). A step is one
instruction executed: the word is scored and the score picks the operation;
the extra word that push (5) and the four jumps (13 to 16) read as their
parameter is part of that same step, and a word that scores as no operation
is a step too.

Words: runs of ASCII letters, scored with the Scrabble letter values
(A E I L N O R S T U 1; D G 2; B C M P 3; F H V W Y 4; K 5; J X 8; Q Z 10).
An apostrophe inside a word is dropped; any other character separates words.
Scores: 5 push the next word's score, 6 pop, 7 add, 9 output the top as a
character, 10 subtract (second popped minus first popped), 11 swap the top two,
12 duplicate, 13 and 14 skip forward by n words if the popped value is zero
or non-zero, 15 and 16 skip back by n words if it is zero or non-zero, 17 stop.
Any other score is a no-op. A jump counts n from the parameter word: forward
lands n words after it, back lands n words before it, which is what makes the
wiki's alphabet program loop correctly.

Not supported: score 8 (input; programs here take none, so it is an error).
A character output must be 0 to 255, a jump must land inside the program, and
popping an empty stack is an error.
"""
import re


class BeatnikError(ValueError):
    pass


VALUES = {}
for _n, _letters in [(1, 'AEILNORSTU'), (2, 'DG'), (3, 'BCMP'), (4, 'FHVWY'),
                     (5, 'K'), (8, 'JX'), (10, 'QZ')]:
    for _c in _letters:
        VALUES[_c] = _n


def score(word):
    return sum(VALUES[c] for c in word.upper())


def words(src):
    return re.findall(r'[A-Za-z]+', src.replace("'", ''))


def run(src, max_steps=1_000_000):
    vals = [score(w) for w in words(src)]
    n = len(vals)
    st, out, pc, steps = [], [], 0, 0

    def pop():
        if not st:
            raise BeatnikError('the stack is empty')
        return st.pop()

    while pc < n:
        steps += 1
        if steps > max_steps:
            raise BeatnikError('step limit')
        v = vals[pc]
        pc += 1
        if v == 5 or 13 <= v <= 16:
            if pc >= n:
                raise BeatnikError('a command needs a parameter word and the program ended')
            param = vals[pc]
            p_index = pc
            pc += 1
            if v == 5:
                st.append(param)
            else:
                x = pop()
                jump = (x == 0) if v in (13, 15) else (x != 0)
                if jump:
                    pc = p_index + param + 1 if v in (13, 14) else p_index - param
                    if pc < 0 or pc > n:
                        raise BeatnikError('a jump leaves the program')
        elif v == 6:
            pop()
        elif v == 7:
            st.append(pop() + pop())
        elif v == 8:
            raise BeatnikError('input is not available')
        elif v == 9:
            x = pop()
            if not 0 <= x <= 255:
                raise BeatnikError('cannot output %d as a character' % x)
            out.append(chr(x))
        elif v == 10:
            a = pop()
            b = pop()
            st.append(b - a)
        elif v == 11:
            a = pop()
            b = pop()
            st += [a, b]
        elif v == 12:
            a = pop()
            st += [a, a]
        elif v == 17:
            break
    return ''.join(out), steps
