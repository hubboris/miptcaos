import os
import re
import random
import subprocess
import pytest

# Директория самой задачи (на уровень выше директории tests)
TASK_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BINARY = os.path.join(TASK_DIR, "solution")
BINARY_ASAN = os.path.join(TASK_DIR, "solution_asan")
SOURCE = os.path.join(TASK_DIR, "str_to_int.c")

INT_MAX = 2**31 - 1
INT_MIN = -(2**31)

VALID_RE = re.compile(r"[+-]?[0-9]+")


def strip_comments(code: str) -> str:
    """Убирает комментарии, оставляя строковые литералы (нужны для #include "...")."""
    pattern = re.compile(
        r"""//[^\n]*|/\*.*?\*/|("(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*')""", re.S
    )
    return pattern.sub(lambda m: m.group(1) if m.group(1) else " ", code)


def strip_comments_and_literals(code: str) -> str:
    pattern = re.compile(
        r"""//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'""", re.S
    )
    return pattern.sub(" ", code)


def read_source():
    with open(SOURCE, encoding="utf-8") as f:
        return f.read()


@pytest.fixture(scope="module", autouse=True)
def build():
    """Сборка решения через make до тестов и очистка после."""
    subprocess.run(["make", "clean"], cwd=TASK_DIR, capture_output=True)
    res = subprocess.run(["make"], cwd=TASK_DIR, capture_output=True, text=True)
    assert res.returncode == 0, f"Команда make завершилась с ошибкой:\n{res.stderr}"
    assert os.path.exists(BINARY), "Исполняемый файл solution не найден в корне задачи"
    yield
    subprocess.run(["make", "clean"], cwd=TASK_DIR, capture_output=True)


def expected_line(s: str) -> str:
    if not VALID_RE.fullmatch(s):
        return "INVALID"
    value = int(s)
    if value < INT_MIN or value > INT_MAX:
        return "OVERFLOW"
    return f"OK {value}"


def run(lines, binary=BINARY, env=None):
    text = "".join(line + "\n" for line in lines)
    return subprocess.run(
        [binary], input=text, capture_output=True, text=True, timeout=30, env=env
    )


def check(lines, binary=BINARY, env=None):
    res = run(lines, binary, env)
    assert res.returncode == 0, (
        f"Код возврата {res.returncode}. stderr:\n{res.stderr[:1500]}"
    )
    got = res.stdout.split("\n")
    assert got[-1] == "", "Вывод должен заканчиваться переводом строки"
    got = got[:-1]
    assert len(got) == len(lines), (
        f"Ожидалось {len(lines)} строк вывода, получено {len(got)}"
    )
    for s, g in zip(lines, got):
        exp = expected_line(s)
        shown = s if len(s) <= 60 else s[:60] + "..."
        assert g == exp, f"Строка {shown!r}: ожидалось {exp!r}, получено {g!r}"


# ---------- проверки исходного кода ----------

def test_allowed_includes_only():
    code = strip_comments(read_source())
    includes = re.findall(r"^\s*#\s*include\s*([<\"][^>\"]*[>\"])", code, re.M)
    bad = [h for h in includes if h not in ('"str_to_int.h"', "<limits.h>")]
    assert not bad, (
        f"Подключать можно только \"str_to_int.h\" и <limits.h>, найдено: {', '.join(bad)}"
    )


FORBIDDEN_FUNCS = [
    "atoi", "atol", "atoll", "atof", "strtol", "strtoll", "strtoul", "strtoull",
    "strtoimax", "strtoumax", "strtod", "strtof", "sscanf", "scanf", "sprintf",
    "isdigit", "isspace", "isalnum", "strlen",
]


@pytest.mark.parametrize("name", FORBIDDEN_FUNCS)
def test_no_library_functions(name):
    code = strip_comments_and_literals(read_source())
    assert not re.search(rf"(?<![A-Za-z0-9_]){name}\s*\(", code), (
        f"Использовать функцию {name} запрещено"
    )


FORBIDDEN_TYPES = re.compile(
    r"(?<![A-Za-z0-9_])("
    r"long|unsigned|double|float|size_t|ssize_t|ptrdiff_t|__int128|_BitInt"
    r"|u?int\d+_t|u?int_(?:least|fast)\d+_t|u?intmax_t|u?intptr_t"
    r")(?![A-Za-z0-9_])"
)


def test_only_int_arithmetic():
    code = strip_comments_and_literals(read_source())
    m = FORBIDDEN_TYPES.search(code)
    assert m is None, (
        f"Все вычисления должны вестись в int, тип {m.group(1)} использовать нельзя"
    )


def test_uses_limits():
    code = strip_comments_and_literals(read_source())
    assert re.search(r"(?<![A-Za-z0-9_])INT_(MAX|MIN)(?![A-Za-z0-9_])", code), (
        "Границы типа нужно брать из <limits.h> (INT_MAX, INT_MIN)"
    )


# ---------- проверки работы ----------

EXAMPLE_IN = ["42", "-007", "+", "12a", "2147483647", "2147483648",
              "-2147483648", "99999999999x"]
EXAMPLE_OUT = "OK 42\nOK -7\nINVALID\nINVALID\nOK 2147483647\nOVERFLOW\nOK -2147483648\nINVALID\n"


def test_example():
    res = run(EXAMPLE_IN)
    assert res.returncode == 0
    assert res.stdout == EXAMPLE_OUT


def test_empty_input():
    res = subprocess.run([BINARY], input="", capture_output=True, text=True, timeout=5)
    assert res.returncode == 0
    assert res.stdout == ""


def test_last_line_without_newline():
    res = subprocess.run([BINARY], input="12\n-5", capture_output=True, text=True, timeout=5)
    assert res.returncode == 0
    assert res.stdout == "OK 12\nOK -5\n"


SIMPLE = ["0", "1", "7", "9", "10", "123", "-1", "-123", "+5", "+0", "-0", "000",
          "+000", "-000", "007", "-007", "0000000000000000000000000042"]

INVALID = ["", "+", "-", "++1", "--1", "+-1", "-+1", " 1", "1 ", " ", "1 2",
           "\t5", "5\t", "1.0", "1,0", ".5", "0x10", "0b1", "1e5", "12a", "a12",
           "abc", "1-", "1+", "-1-", "- 1", "+ 1", "٣", "１２", "1\x7f", "/", ":",
           "99999999999x", "x99999999999", "-99999999999 ", "+" + "9" * 50 + "-",
           "9" * 999 + "x", "-" + "9" * 998 + " "]

BOUNDARY = [
    str(INT_MAX), str(INT_MAX + 1), str(INT_MAX - 1), str(INT_MAX + 10),
    str(INT_MIN), str(INT_MIN - 1), str(INT_MIN + 1), str(INT_MIN - 10),
    "+" + str(INT_MAX), "+" + str(INT_MAX + 1), "+2147483648",
    "-2147483647", "-2147483648", "-2147483649", "2147483648", "2147483649",
    "2147483650", "2147483657", "-2147483650", "-2147483658",
    "214748364", "214748365", "2147483640", "2147483646",
    "-214748364", "-214748365", "-2147483640",
    "3000000000", "-3000000000", "4294967295", "4294967296", "-4294967296",
    "9999999999", "-9999999999", "10000000000", "21474836470", "-21474836480",
    "00000000002147483647", "-00000000002147483648",
    "00000000002147483648", "-00000000002147483649",
    "0" * 990 + "2147483647", "-" + "0" * 989 + "2147483648",
    "9" * 1000, "-" + "9" * 999, "+" + "1" * 999,
    "1" + "0" * 999, "-1" + "0" * 998,
    str(2**63), str(-(2**63)), str(2**63 - 1), str(2**64), str(2**32 + 5),
    str(2**32 * 3 + 7), str(-(2**32) - 7),
]


def short_id(s):
    return repr(s) if len(s) <= 30 else f"{s[:12]!r}...(len={len(s)})"


assert all(len(s) <= 1000 for s in SIMPLE + INVALID + BOUNDARY)


@pytest.mark.parametrize("s", SIMPLE, ids=short_id)
def test_simple(s):
    check([s])


@pytest.mark.parametrize("s", INVALID, ids=short_id)
def test_invalid(s):
    check([s])


@pytest.mark.parametrize("s", BOUNDARY, ids=short_id)
def test_boundary(s):
    check([s])


def test_out_not_modified_on_error():
    """main.c проверяет, что при ошибке *out остаётся прежним."""
    lines = INVALID + [s for s in BOUNDARY if expected_line(s) == "OVERFLOW"]
    res = run(lines)
    assert "ERROR" not in res.stdout, (
        "При ошибке значение *out не должно изменяться:\n"
        + "\n".join(l for l in res.stdout.splitlines() if "ERROR" in l)[:500]
    )


def test_many_lines_together():
    check(SIMPLE + INVALID + BOUNDARY)


def random_string(rnd):
    kind = rnd.random()
    if kind < 0.3:
        return str(rnd.randint(INT_MIN, INT_MAX))
    if kind < 0.5:
        sign = rnd.choice(["", "+", "-"])
        return sign + "".join(rnd.choice("0123456789") for _ in range(rnd.randint(1, 25)))
    if kind < 0.6:
        v = rnd.choice([INT_MAX, INT_MIN]) + rnd.randint(-1000, 1000)
        return ("+" if v >= 0 and rnd.random() < 0.3 else "") + str(v)
    alphabet = "0123456789+- x.\t"
    return "".join(rnd.choice(alphabet) for _ in range(rnd.randint(0, 15)))


@pytest.mark.parametrize("seed", range(10))
def test_random(seed):
    rnd = random.Random(seed)
    check([random_string(rnd) for _ in range(500)])


# ---------- проверка UB и памяти (AddressSanitizer + UndefinedBehaviorSanitizer) ----------

@pytest.fixture(scope="module")
def asan_binary():
    res = subprocess.run(["make", "asan"], cwd=TASK_DIR, capture_output=True, text=True)
    if res.returncode != 0:
        pytest.skip(f"Сборка с санитайзерами недоступна:\n{res.stderr}")
    return BINARY_ASAN


SANITIZER_ENV = dict(
    os.environ,
    ASAN_OPTIONS="detect_leaks=1:abort_on_error=0",
    UBSAN_OPTIONS="print_stacktrace=1:halt_on_error=1",
)


@pytest.mark.parametrize(
    "lines",
    [SIMPLE, INVALID, BOUNDARY],
    ids=["simple", "invalid", "boundary"],
)
def test_no_undefined_behavior(asan_binary, lines):
    res = run(lines, asan_binary, SANITIZER_ENV)
    assert res.returncode == 0 and "runtime error" not in res.stderr, (
        f"Санитайзер обнаружил проблему (переполнение int или ошибку памяти), "
        f"код {res.returncode}:\n{res.stderr[:1500]}"
    )
    check(lines, asan_binary, SANITIZER_ENV)


@pytest.mark.parametrize("seed", range(3))
def test_no_undefined_behavior_random(asan_binary, seed):
    rnd = random.Random(100 + seed)
    lines = [random_string(rnd) for _ in range(500)]
    res = run(lines, asan_binary, SANITIZER_ENV)
    assert res.returncode == 0 and "runtime error" not in res.stderr, (
        f"Санитайзер обнаружил проблему, код {res.returncode}:\n{res.stderr[:1500]}"
    )
