#!/usr/bin/env python3
r"""Finds decimals that end with a needless zero: 0,20 instead of 0,2 or 5,0 instead of 5.

Checks .tex files, and the 0{,}20 form in .py and .yaml files as well, because generators print the same numbers.
Skips what is right: 0{,}470\ldots, 2{,}0(9), coordinates like (0,0), lists like 6,0,3,1 and TikZ code.
A line with the comment `% TZ-OK` is skipped too, for lessons where zeros are added on purpose.

  python3 check_trailing_zeros.py sheets/
  python3 check_trailing_zeros.py --selftest
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

# .py и .yaml сканируются тоже: генератор и спека видео - такие же источники числа,
# как .tex; правка только в .tex откатится на следующей пересборке.
EXTENSIONS = ("*.tex", "*.py", "*.yaml")
SKIP_PARTS = {".git", "worktrees", "_archive", "node_modules", ".venv"}
ESCAPE = "% TZ-OK"

# 12{,}30 / 5{,}0 - каноническая запись дроби в материалах
RE_BRACED = re.compile(r"(?<![0-9])([0-9]+)\{,\}([0-9]*?)(0+)(?![0-9])")
# 0,20 - простая запись, проверяется только в строках с ответом
RE_PLAIN = re.compile(r"(?<![0-9.,])([0-9]+),([0-9]*?)(0+)(?![0-9])")
RE_ANSWER_LINE = re.compile(r"\\(otvet|answer|Answer|ansline|ansdigit)\b|Ответ")
# продолжение бесконечной дроби сразу после числа
RE_ELLIPSIS = re.compile(r"\A(\\{1,2}(ldots|dots|cdots)|\.\.\.|…)")
# период сразу после нуля: `2{,}0(9)` = 2,0999... - ноль стоит до периода и значим
RE_PERIOD = re.compile(r"\A\([0-9]+\)")
# «6,0,3,1» - это перечисление целых чисел, а не дробь
RE_LIST_TAIL = re.compile(r"\A(,\s*[-−+]?(\\|[0-9])|\.[0-9])")


# Строки чертежа: там `(0,0)` - координата, а не дробь. Блок tikzpicture
# пропускается целиком, отдельные строки с координатными макросами - тоже.
RE_TIKZ_LINE = re.compile(
    r"\\(draw|node|path|fill|filldraw|shade|clip|coordinate|foreach|ram|addplot|pgf"
    r"|useasboundingbox|pic|axis|matrix|put|multiput|line|vector|makebox|framebox"
    r"|qbezier|circle|oval|definecolor|color|includegraphics)\b|\\begin\{(tikzpicture|axis|scope|picture)\}"
)


def _in_tuple(line: str, m: re.Match) -> bool:
    """Совпадение стоит внутри скобочной группы с запятой-разделителем."""
    tail = line[m.end():]
    if not (tail[:1] in ")}" or tail.startswith("\\}") or tail.startswith("\\)")):
        return False
    head = line[:m.start()]
    op = max(head.rfind("("), head.rfind("{"))
    cl = max(head.rfind(")"), head.rfind("}"))
    if op <= cl:
        return False
    inner = head[op:]          # содержимое незакрытой скобки перед числом
    return inner.endswith(("(", "{", "(-", "{-", "(−", "{−")) or "," in inner


def _hits_in_text(text: str, answers_only: bool = False,
                  braced_only: bool = False) -> list[tuple[int, str, str]]:
    """-> [(номер строки, найденное число, вся строка)]"""
    out: list[tuple[int, str, str]] = []
    in_tikz = False
    for i, line in enumerate(text.splitlines(), 1):
        if r"\begin{tikzpicture}" in line:
            in_tikz = True
        if line.lstrip().startswith("%"):   # комментарий LaTeX - не материал
            continue
        if ESCAPE in line:
            if r"\end{tikzpicture}" in line:
                in_tikz = False
            continue
        patterns = [] if answers_only else [RE_BRACED]
        # Простая запятая - дробь везде, КРОМЕ чертёжного кода: `0,20` в прозе
        # условия («равна 0,10») - такая же ошибка, как `0{,}10` в формуле.
        if not braced_only and not in_tikz and not RE_TIKZ_LINE.search(line):
            patterns.append(RE_PLAIN)
        if r"\end{tikzpicture}" in line:
            in_tikz = False
        for rx in patterns:
            for m in rx.finditer(line):
                tail = line[m.end():]
                if RE_ELLIPSIS.match(tail) or RE_PERIOD.match(tail):
                    continue
                if rx is RE_PLAIN and RE_LIST_TAIL.match(tail):
                    continue
                # координата/кортеж/множество: `(0,0)`, `(-8,0)`, `(5, 0,0)`,
                # `\{10,20\}` - запятая там разделитель, а не десятичная
                if rx is RE_PLAIN and _in_tuple(line, m):
                    continue
                out.append((i, m.group(0), line.strip()))
    return out


def scan(roots):
    found = []
    for root in map(Path, roots):
        files = [root] if root.is_file() else sorted(p for ext in EXTENSIONS for p in root.rglob(ext))
        for path in files:
            if SKIP_PARTS & set(path.parts):
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
            # in Python and YAML a comma separates items, so only the 0{,}20 form is checked there
            for line_no, num, line in _hits_in_text(text, braced_only=path.suffix != ".tex"):
                found.append((path, line_no, num, line))
    return found


def selftest() -> int:
    """Мутационный самотест: подсунуть дефект и убедиться, что он падает."""
    cases_bad = [
        r"\textbf{Ответ:}~0,20\par",
        r"$P=\dfrac{120}{600}=0{,}20.$",
        r"$980{,}0 = 98h$",
        r"оценка $6{,}0$, сумма $19{,}20$",
        r"\otvet{$5,0$}",
        r"$2{,}0(x+9)$",
    ]
    cases_ok = [
        r"$P = \dfrac{8}{17} = 0{,}470\ldots \approx 0{,}47$",
        r"$0{,}2$ и $12{,}35$",
        r"периодическая дробь $2{,}0(9)$",
        r"7{,}00 & 11 \\  % TZ-OK деление уголком",
        r"\draw (1,0) -- (2,0);",
        r"числа $5$, $10$, $20$",
        r"Ответ: чётные числа $122,120,\ldots,62$",
        r"\textbf{Ответ а):} например, $6,0,3,1,1,1,0$.",
    ]
    ok = True
    for src in cases_bad:
        if not _hits_in_text(src):
            print(f"SELFTEST FAILED: missed -> {src}")
            ok = False
    for src in cases_ok:
        hits = _hits_in_text(src)
        if hits:
            print(f"SELFTEST FAILED: false alarm {hits} -> {src}")
            ok = False
    print("SELFTEST OK" if ok else "SELFTEST FAILED")
    return 0 if ok else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("roots", nargs="*", default=["."], help="files or folders")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()
    if args.selftest:
        return selftest()
    found = scan(args.roots)
    for path, line_no, num, line in found:
        print(f"{path}:{line_no}: {num}   | {line[:140]}")
    print(f"trailing zeros: {len(found)}")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
