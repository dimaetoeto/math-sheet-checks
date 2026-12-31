#!/usr/bin/env python3
"""Finds PDF files that lost their Russian text.

A sheet built with the wrong LaTeX engine can look fine: formulas, Latin letters and pictures are there,
the log has no errors, but every Russian word is gone. If the .tex source has Cyrillic text outside comments,
the PDF next to it must have some as well.

  python3 check_pdf_cyrillic.py sheets/
  python3 check_pdf_cyrillic.py sheets/ --days 7   # only fresh PDF files
  python3 check_pdf_cyrillic.py --selftest         # needs pdflatex

Needs `pdftotext` from Poppler.
"""
import argparse
import re
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SKIP_DIRS = (".venv", "_archive", ".claude", ".git")
# сколько кириллических букв в исходнике считаем осмысленным текстом (а не
# случайной буквой в имени файла или одиночной пометкой)
MIN_SRC_CYR = 20

CYR = re.compile(r"[А-Яа-яЁё]")
# комментарий LaTeX: % до конца строки, но не экранированный \%
COMMENT = re.compile(r"(?<!\\)%.*")


def cyr_outside_comments(src: str) -> int:
    return len(CYR.findall(COMMENT.sub("", src)))


def pdf_text(path: Path) -> str:
    r = subprocess.run(["pdftotext", str(path), "-"],
                       capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else ""


def pairs(root: Path, days: "float | None"):
    now = time.time()
    for tex in root.rglob("*.tex"):
        rel = tex.relative_to(root).as_posix()
        if rel.startswith(SKIP_DIRS):
            continue
        pdf = tex.with_suffix(".pdf")
        try:
            if days is not None and now - pdf.stat().st_mtime > days * 86400:
                continue
        except OSError:
            continue
        if pdf.exists():
            yield tex, pdf


def scan(root: Path, days: "float | None"):
    """Вернуть (список битых пар, сколько пар проверено)."""
    def probe(pair):
        tex, pdf = pair
        try:
            src = tex.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            return None
        if cyr_outside_comments(src) < MIN_SRC_CYR:
            return None
        return pdf, bool(CYR.search(pdf_text(pdf)))

    with ThreadPoolExecutor(8) as pool:
        results = [r for r in pool.map(probe, pairs(root, days)) if r]
    bad, checked = [pdf for pdf, ok in results if not ok], len(results)
    return bad, checked


def selftest() -> int:
    """Мутация: PDF без кириллицы при кириллическом исходнике обязан падать,
    правильно собранная пара - молчать, а русские КОММЕНТАРИИ при латинском
    выводе (чертежи `_build/fig/*.tex`) ложно срабатывать не должны."""
    ok = True
    body_ru = r"""\documentclass{article}
\usepackage[T2A]{fontenc}\usepackage[utf8]{inputenc}\usepackage[russian]{babel}
\begin{document}Треугольник со сторонами и углами, текст условия задачи.\end{document}
"""
    body_lat = r"""\documentclass{article}
\begin{document}Triangle ABC with sides and angles, task statement text.\end{document}
"""
    fig_ru_comment = r"""\documentclass{standalone}
\usepackage{tikz}
%% чертёж к задаче: вершины подписаны латиницей, пояснение только в комментарии
%% высота, медиана, биссектриса - всё это по-русски живёт здесь и не в выводе
\begin{document}\begin{tikzpicture}\draw (0,0)--(2,0)--(1,1)--cycle;
\node at (0,0) {$A$};\end{tikzpicture}\end{document}
"""
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)

        def build(name, body):
            (d / f"{name}.tex").write_text(body, encoding="utf-8")
            subprocess.run(["pdflatex", "-interaction=nonstopmode", f"{name}.tex"],
                           cwd=d, capture_output=True)
            return (d / f"{name}.pdf").exists()

        if not (build("good", body_ru) and build("lat", body_lat)
                and build("fig", fig_ru_comment)):
            print("SELFTEST FAIL: не собрались тестовые документы (нет pdflatex?)")
            return 1

        # мутация: рядом с кириллическим исходником лежит латинский PDF
        (d / "broken.tex").write_text(body_ru, encoding="utf-8")
        (d / "broken.pdf").write_bytes((d / "lat.pdf").read_bytes())

        bad, checked = scan(d, None)
        names = {p.name for p in bad}
        for cond, msg in (
            ("broken.pdf" in names, "мутация ловится (PDF без кириллицы)"),
            ("good.pdf" not in names, "верная пара молчит"),
            ("fig.pdf" not in names, "русские комментарии чертежа не ловятся"),
            (checked == 2, f"проверено пар: {checked} (ожидалось 2, чертёж отсеян)"),
        ):
            print(f"  {msg}: {'ok' if cond else 'ОШИБКА'}")
            ok &= bool(cond)
    print("SELFTEST OK" if ok else "SELFTEST FAIL")
    return 0 if ok else 1


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("root", nargs="?", default=".", type=Path)
    ap.add_argument("--days", type=float, default=None, help="only PDF files newer than this")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if not shutil.which("pdftotext"):
        sys.exit("pdftotext not found, install Poppler")
    if a.selftest:
        return selftest()
    bad, checked = scan(a.root, a.days)
    for p in bad:
        print(f"no Russian text: {p}")
    print(f"pairs checked: {checked}, broken: {len(bad)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
