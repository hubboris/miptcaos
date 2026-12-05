import random
import subprocess
from pathlib import Path

import pytest

TASK_DIR = Path(__file__).resolve().parents[1]
BINARY = TASK_DIR / "solution"
MASK = (1 << 32) - 1


@pytest.fixture(scope="module", autouse=True)
def build():
    subprocess.run(["make", "clean"], cwd=TASK_DIR, check=True)
    res = subprocess.run(["make"], cwd=TASK_DIR, capture_output=True, text=True)
    assert res.returncode == 0, res.stdout + res.stderr
    try:
        yield
    finally:
        subprocess.run(["make", "clean"], cwd=TASK_DIR, check=True)


def signed64(hi, lo):
    value = (hi << 32) | lo
    return value - (1 << 64) if value >= (1 << 63) else value


def expected(value):
    lo = value & MASK
    hi = (value >> 32) & MASK
    return (lo > hi) - (lo < hi)


def check(value):
    res = subprocess.run([str(BINARY)], input=f"{value}\n", capture_output=True,
                         text=True, timeout=5)
    assert res.returncode == 0, res.stderr
    assert res.stdout == f"{expected(value)}\n", f"Ввод: {value}; вывод: {res.stdout!r}"


@pytest.mark.parametrize("value", [0, 1, -1, -2, -(1 << 63), (1 << 63) - 1,
                                    1 << 32, (1 << 32) + 1, 1 << 31])
def test_boundaries(value):
    check(value)


@pytest.mark.parametrize("hi", [0, 1, 0x7fffffff, 0x80000000, 0xffffffff])
@pytest.mark.parametrize("lo", [0, 1, 0x7fffffff, 0x80000000, 0xffffffff])
def test_halves(hi, lo):
    check(signed64(hi, lo))


def test_random():
    rng = random.Random(2026)
    for _ in range(100):
        hi = rng.getrandbits(32)
        lo = rng.choice([hi, (hi + 1) & MASK, (hi - 1) & MASK, rng.getrandbits(32)])
        check(signed64(hi, lo))
