#!/usr/bin/env python3
"""Runs a problem generator with several seeds and reports the seeds on which it fails.

A generator often works on the seed its author used and breaks on others: too small a pool of numbers,
a fraction that never ends, a loop that cannot find a solution.

  python3 check_seeds.py --seeds 1 7 42 999 -- python3 examples/generator.py --seed {seed}
"""
import argparse
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor


def run(command, seed, timeout):
    try:
        done = subprocess.run([part.replace("{seed}", str(seed)) for part in command], capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return seed, f"no result in {timeout} s", ""
    lines = (done.stderr.strip() or "no message").splitlines()
    return seed, None if done.returncode == 0 else lines[-1], done.stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--seeds", type=int, nargs="+", default=[1, 7, 42, 999])
    parser.add_argument("--timeout", type=float, default=60)
    parser.add_argument("command", nargs=argparse.REMAINDER, help="after --, with {seed} inside")
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    if not any("{seed}" in part for part in command):
        parser.error("the command must contain {seed}")
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(lambda seed: run(command, seed, args.timeout), args.seeds))
    for seed, error, _ in results:
        print(f"seed {seed}: " + ("ok" if error is None else f"FAILED: {error}"))
    outputs = [out for _, error, out in results if error is None]
    if len(outputs) > 1 and len(set(outputs)) == 1:
        print("warning: every seed gave the same output")
    return 1 if any(error is not None for _, error, _ in results) else 0


if __name__ == "__main__":
    sys.exit(main())
