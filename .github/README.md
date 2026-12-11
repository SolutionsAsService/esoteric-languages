# Esoteric Languages

A static site explaining esoteric programming languages: the first fifteen are Brainfuck, Ook!, Befunge, Whitespace, Piet, Malbolge, LOLCODE, Chef, Shakespeare, Unlambda, FALSE, INTERCAL and Rockstar, with Scratch and HolyC as controls; twenty more follow (Deadfish, COW, Chicken, Fractran, ArnoldC, Beatnik, Wenyan, GolfScript, ><>, Labyrinth, Hexagony, SNUSP, Underload, Thue, Subleq, Whenever, Aheui, Brain-Flak, Unary and Prelude). Every program it shows is run by the site's own build, except Scratch's blocks (drawn) and the HolyC programs, which were run in TempleOS under QEMU and are checked against that record (`_src/design/templeos/`). Each new language is one interpreter in `_src/eso/`, one JSON file in `_src/data/extra/`, one page in `_src/pages/` and its programs in `_src/programs/`.

- Live address: https://esoteric-languages.shadw.app/
- Built site: `site/` (committed). Source and generator: `_src/` (`python _src/build.py`).
- Interpreters: `_src/eso/`. Reproduce any figure: `python _src/eso/run.py site/programs/hello.bf`
- Design record: `_src/design/DESIGN-LOG.md`

By SolutionsAsService.
