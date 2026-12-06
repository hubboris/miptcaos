import random
import subprocess
from pathlib import Path

import pytest

TASK_DIR = Path(__file__).resolve().parents[1]
BINARY = TASK_DIR / "solution"
MASK = (1 << 64) - 1


@pytest.fixture(scope="module", autouse=True)
def build():
    subprocess.run(["make", "clean"], cwd=TASK_DIR, check=True)
    res = subprocess.run(["make"], cwd=TASK_DIR, capture_output=True, text=True)
    assert res.returncode == 0, res.stdout + res.stderr
    try:
        yield
    finally:
        subprocess.run(["make", "clean"], cwd=TASK_DIR, check=True)


def signed64(value):
    return value - (1 << 64) if value >= (1 << 63) else value


def expected(value):
    return 64 - (value & MASK).bit_count()


def check(value):
    res = subprocess.run([str(BINARY)], input=f"{value}\n", capture_output=True,
                         text=True, timeout=5)
    assert res.returncode == 0, res.stderr
    assert res.stdout == f"{expected(value)}\n", f"Ввод: {value}; вывод: {res.stdout!r}"


@pytest.mark.parametrize("value", [0, 1, 5, -1, -2, -(1 << 63), (1 << 63) - 1,
                                    1 << 32, -(1 << 32), 0x5555555555555555,
                                    signed64(0xAAAAAAAAAAAAAAAA)])
def test_boundaries(value):
    check(value)


@pytest.mark.parametrize("bit", range(64))
def test_single_bit(bit):
    check(signed64(1 << bit))
    check(signed64(MASK ^ (1 << bit)))


def test_random():
    rng = random.Random(2026)
    for _ in range(100):
        check(signed64(rng.getrandbits(64)))


def test_no_popcnt():
    res = subprocess.run(["objdump", "-d", "-Mintel", str(TASK_DIR / "solution.o")],
                         capture_output=True, text=True, check=True)
    import re
    assert not re.search(r"\b(?:v?popcnt[a-z]*)\b", res.stdout, re.IGNORECASE)
