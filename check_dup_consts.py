#!/usr/bin/env python3
"""Finds top-level constants that are assigned twice in one Python file.

The second assignment silently replaces the first, and the first one still looks like the source of truth.
A generator with two `HINTS = {...}` blocks prints hints from the wrong problems.
`DOCS = [d for d in DOCS if ...]` is fine, because the new value reads the old one.

  python3 check_dup_consts.py generators/
  python3 check_dup_consts.py --selftest
"""
import ast
import pathlib
import sys
import tempfile

SKIP_DIRS = {"_archive", ".venv", ".git", "node_modules"}


def scan(path: pathlib.Path) -> list[tuple[str, list[int]]]:
    """Имена КОНСТАНТ, присвоенные на верхнем уровне больше одного раза."""
    try:
        tree = ast.parse(path.read_text(errors="replace"))
    except SyntaxError:
        return []
    seen: dict[str, list[int]] = {}
    reuse: set[str] = set()
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        names = {t.id for t in node.targets
                 if isinstance(t, ast.Name) and t.id.isupper() and len(t.id) > 2}
        if not names:
            continue
        used = {n.id for n in ast.walk(node.value) if isinstance(n, ast.Name)}
        for nm in names:
            if nm in used:               # само-фильтр: значение читает прежнее
                reuse.add(nm)
            seen.setdefault(nm, []).append(node.lineno)
    return [(nm, lines) for nm, lines in seen.items()
            if len(lines) > 1 and nm not in reuse]


def run(root: pathlib.Path) -> tuple[list[str], int]:
    fails, n = [], 0
    for p in sorted(root.rglob("*.py")):
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        n += 1
        rel = str(p.relative_to(root))
        for nm, lines in scan(p):
            fails.append(f"{rel}: {nm} assigned on lines {lines}, the last one wins")
    return fails, n


def selftest() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        d = pathlib.Path(tmp)
        (d / "bad.py").write_text("A_DICT = {1: 'x'}\nA_DICT = {1: 'y'}\n")
        (d / "ok_filter.py").write_text("DOCS = [1, 2]\nDOCS = [d for d in DOCS if d]\n")
        (d / "ok_single.py").write_text("A_DICT = {1: 'x'}\n")
        (d / "ok_local.py").write_text("def f():\n    A_DICT = 1\n    A_DICT = 2\n    return A_DICT\n")
        fails, _ = run(d)
        got = {f.split(":")[0] for f in fails}
        want = {"bad.py"}
        print(f"  подложный вход: поймано {sorted(got)}, ожидалось {sorted(want)}")
        ok = got == want
    print(f"мутационный самотест: {'пройден' if ok else 'ПРОВАЛЕН'}")
    return 0 if ok else 1


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        sys.exit(selftest())
    bad, total = run(pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "."))
    for line in bad:
        print(line)
    print(f"files: {total}, constants assigned twice: {len(bad)}")
    sys.exit(1 if bad else 0)
