# math-sheet-checks

Small checks that catch errors in generated maths worksheets before a student does.

I prepare practice sheets for Russian school exams with Python generators and LaTeX. Every script here appeared after a real mistake that looked fine at first sight. The sheets and problems themselves are not in this repository.

| Script | What it catches |
|---|---|
| `check_trailing_zeros.py` | `0,20` instead of `0,2`, `5,0` instead of `5` |
| `check_pdf_cyrillic.py` | a PDF that lost all Russian text because of the wrong LaTeX engine |
| `check_dup_consts.py` | a constant assigned twice, where the second value silently wins |
| `check_seeds.py` | a generator that works on one seed and fails on another |

## Quick start

Python 3.10 or newer, no packages. `check_pdf_cyrillic.py` also needs `pdftotext` from Poppler.

```bash
python3 check_trailing_zeros.py examples/sheet.tex
python3 check_seeds.py --seeds 7 8 9 10 -- python3 examples/generator.py --seed {seed}
```

Both examples have planted defects, so both commands report errors. The exit code is 1 when something is found, which makes the scripts usable in CI.

## Know-how

[docs/know-how.md](docs/know-how.md) describes the ideas behind the generators: how to order problems, check answers, draw figures and work with AI agents.

## Limits

- Some comments inside the scripts are in Russian.
- The decimal comma is assumed, as in Russian textbooks. Decimals with a point are not checked.
- The checks know nothing about the maths. They do not replace solving the problem.

## Tests

`python3 -m unittest discover tests`

## Licence

[MIT](LICENSE). Much of the code was written by AI coding agents (Claude Code and Codex) under my direction.

## По-русски

Проверки для листов с задачами: лишние нули в дробях, PDF без русского текста, дважды заданные константы, генераторы, которые падают на другом seed. Самих материалов ЕГЭ и ОГЭ здесь нет, только приёмы.
