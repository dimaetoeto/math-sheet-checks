"""A generator with a planted defect: on some seeds the second leg is not a whole number."""
import argparse
import math
import random

parser = argparse.ArgumentParser()
parser.add_argument("--seed", type=int, required=True)
rng = random.Random(parser.parse_args().seed)
hyp, leg = rng.choice([(5, 3), (13, 5), (10, 6), (9, 4)])
other = math.isqrt(hyp**2 - leg**2)
assert other**2 == hyp**2 - leg**2, f"legs {leg} and sqrt({hyp**2 - leg**2}): not a whole number"
print(f"Гипотенуза равна {hyp}, катет равен {leg}. Найдите второй катет. Ответ: {other}")
