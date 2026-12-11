"""Run any program the site shows and print its output and step count.

    python _src/eso/run.py site/programs/hello.bf
    python _src/eso/run.py site/programs/hello-piet.png
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import chef  # noqa: E402
import falselang  # noqa: E402
import intercal  # noqa: E402
import langs  # noqa: E402
import malbolge  # noqa: E402
import piet  # noqa: E402
import rockstar  # noqa: E402
import spl  # noqa: E402
import unlambda  # noqa: E402

RUNNERS = {
    '.bf': lambda p: langs.bf_run(p.read_text(encoding='utf-8')),
    '.ook': lambda p: langs.ook_run(p.read_text(encoding='utf-8')),
    '.befunge': lambda p: langs.befunge_run(p.read_text(encoding='utf-8'))[:2],
    '.ws': lambda p: langs.ws_run(p.read_bytes().decode('ascii')),
    '.mb': lambda p: malbolge.run(p.read_text(encoding='utf-8')),
    '.lol': lambda p: langs.lol_run(p.read_text(encoding='utf-8')),
    '.chef': lambda p: chef.run(p.read_text(encoding='utf-8')),
    '.spl': lambda p: spl.run(p.read_text(encoding='utf-8')),
    '.unl': lambda p: unlambda.run(p.read_text(encoding='utf-8')),
    '.false': lambda p: falselang.run(p.read_text(encoding='utf-8')),
    '.i': lambda p: intercal.run(p.read_text(encoding='utf-8')),
    '.rock': lambda p: rockstar.run(p.read_text(encoding='utf-8')),
    '.png': lambda p: piet.run(piet.from_png(p)),
}


# The later languages register themselves from _src/data/extra/*.json: a file extension and the module that runs it.
import importlib  # noqa: E402
import json  # noqa: E402

for _f in sorted((pathlib.Path(__file__).parent.parent / 'data' / 'extra').glob('*.json')):
    _d = json.loads(_f.read_text(encoding='utf-8'))
    _m = importlib.import_module(_d['module'])
    RUNNERS[_d['ext']] = (lambda m: lambda p: m.run(p.read_bytes().decode('utf-8')))(_m)


def run_file(path):
    path = pathlib.Path(path)
    return RUNNERS[path.suffix](path)


if __name__ == '__main__':
    for arg in sys.argv[1:]:
        out, steps = run_file(arg)
        print(f'{arg}: {out!r} in {steps} steps')
