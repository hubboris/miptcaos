import os
import random
import re
import subprocess
import pytest

# Директория самой задачи (на уровень выше директории tests)
TASK_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BINARY = os.path.join(TASK_DIR, "solution")
BINARY_ASAN = os.path.join(TASK_DIR, "solution_asan")
SOURCE = os.path.join(TASK_DIR, "caesar.c")

INT_MAX = 2**31 - 1
INT_MIN = -(2**31)


def strip_comments(code: str) -> str:
    """Убирает комментарии, оставляя строковые литералы (нужны для #include \"...\")."""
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


# ---------- эталонная модель ----------

def shift_bytes(data: bytes, shift: int) -> bytes:
    """Эталон: сдвиг латинских букв на shift позиций вперёд, остальные байты не трогаем."""
    out = bytearray()
    for b in data:
        if 65 <= b <= 90:
            out.append(65 + (b - 65 + shift) % 26)
        elif 97 <= b <= 122:
            out.append(97 + (b - 97 + shift) % 26)
        else:
            out.append(b)
    return bytes(out)


def expected(lines, mode, k):
    shift = k if mode == "encrypt" else -k
    return b"".join(shift_bytes(line, shift) + b"\n" for line in lines)


def run(lines, mode, k, binary=BINARY, env=None):
    data = b"".join(line + b"\n" for line in lines)
    return subprocess.run(
        [binary, mode, str(k)], input=data, capture_output=True, timeout=30, env=env
    )


def check(lines, mode, k, binary=BINARY, env=None):
    res = run(lines, mode, k, binary, env)
    assert res.returncode == 0, (
        f"Код возврата {res.returncode}. stderr:\n{res.stderr[:1500].decode(errors='replace')}"
    )
    exp = expected(lines, mode, k)
    if res.stdout != exp:
        got_lines = res.stdout.split(b"\n")
        for i, line in enumerate(lines):
            e = shift_bytes(line, k if mode == "encrypt" else -k)
            g = got_lines[i] if i < len(got_lines) else b"<no line>"
            if e != g:
                shown = line if len(line) <= 60 else line[:60] + b"..."
                pytest.fail(
                    f"{mode} k={k}, строка {shown!r}: "
                    f"ожидалось {e[:60]!r}, получено {g[:60]!r}"
                )
        pytest.fail(f"{mode} k={k}: вывод не совпадает с ожидаемым (число строк?)")


# ---------- проверки исходного кода ----------

def test_allowed_includes_only():
    code = strip_comments(read_source())
    includes = re.findall(r"^\s*#\s*include\s*([<\"][^>\"]*[>\"])", code, re.M)
    bad = [h for h in includes if h != '"caesar.h"']
    assert not bad, f"Подключать можно только \"caesar.h\", найдено: {', '.join(bad)}"


def test_no_square_brackets():
    code = strip_comments_and_literals(read_source())
    assert "[" not in code and "]" not in code, (
        "Квадратные скобки использовать нельзя: работайте через указатели"
    )


FORBIDDEN_FUNCS = [
    "isalpha", "isupper", "islower", "isalnum", "isdigit", "toupper", "tolower",
    "strlen", "strcpy", "strncpy", "strcat", "strdup", "memcpy", "memmove", "memset",
    "malloc", "calloc", "realloc", "alloca", "sprintf", "snprintf", "printf", "puts",
]


@pytest.mark.parametrize("name", FORBIDDEN_FUNCS)
def test_no_forbidden_functions(name):
    code = strip_comments_and_literals(read_source())
    assert not re.search(rf"(?<![A-Za-z0-9_]){name}\s*\(", code), (
        f"Использовать функцию {name} запрещено"
    )


# ---------- проверки работы ----------

def test_example_encrypt():
    res = run([b"Hello, World!"], "encrypt", 3)
    assert res.returncode == 0
    assert res.stdout == b"Khoor, Zruog!\n"


def test_example_decrypt():
    res = run([b"Khoor, Zruog!"], "decrypt", 3)
    assert res.returncode == 0
    assert res.stdout == b"Hello, World!\n"


def test_example_wrap_and_digits():
    res = run([b"xyz XYZ 123"], "encrypt", 29)
    assert res.stdout == b"abc ABC 123\n"
    res = run([b"ABC"], "encrypt", -1)
    assert res.stdout == b"ZAB\n"


def test_empty_input():
    res = subprocess.run([BINARY, "encrypt", "5"], input=b"", capture_output=True, timeout=5)
    assert res.returncode == 0
    assert res.stdout == b""


def test_last_line_without_newline():
    res = subprocess.run(
        [BINARY, "encrypt", "1"], input=b"ab\nyz", capture_output=True, timeout=5
    )
    assert res.returncode == 0
    assert res.stdout == b"bc\nza\n"


def test_empty_lines():
    check([b"", b"a", b"", b"", b"Z"], "encrypt", 4)


ALPHABET = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
NON_LETTERS = (
    bytes(range(1, 10)) + bytes(range(11, 65)) + bytes(range(91, 97))
    + bytes(range(123, 256))
)
CYRILLIC = "Привет, Мир! Шифр Цезаря".encode("utf-8")

TEXTS = [
    ALPHABET,
    b"The quick brown fox jumps over the lazy dog",
    b"THE QUICK BROWN FOX JUMPS OVER THE LAZY DOG",
    b"@[`{ /:  boundary chars around letters: @ A Z [ ` a z {",
    b"0123456789 !?.,;:'\"()-_=+*&^%$#~|\\/<>",
    b"   leading and trailing spaces   ",
    b"\ttabs\tand\rCR",
    CYRILLIC,
    CYRILLIC + b" mixed with Latin text",
    NON_LETTERS,
    ALPHABET * 18 + b"xyz",
]

SHIFTS = [
    0, 1, 2, 3, 13, 25, 26, 27, 51, 52, 53, 100, 1000, 12345,
    -1, -2, -3, -13, -25, -26, -27, -52, -53, -100, -1000, -12345,
    INT_MAX, INT_MAX - 1, INT_MIN, INT_MIN + 1, INT_MIN + 2,
    2**31 - 26, 2**31 - 27, -(2**31) + 25, -(2**31) + 26, -(2**31) + 27,
]


def short_text(t):
    return repr(t) if len(t) <= 24 else f"{t[:12]!r}...(len={len(t)})"


@pytest.mark.parametrize("k", SHIFTS)
def test_encrypt_shifts(k):
    check(TEXTS, "encrypt", k)


@pytest.mark.parametrize("k", SHIFTS)
def test_decrypt_shifts(k):
    check(TEXTS, "decrypt", k)


@pytest.mark.parametrize("text", TEXTS, ids=short_text)
def test_each_text(text):
    for k in (3, -3, 13, 26, 29, INT_MIN, INT_MAX):
        check([text], "encrypt", k)
        check([text], "decrypt", k)


def test_all_letters_shift_3():
    res = run([b"ABCDEFGHIJKLMNOPQRSTUVWXYZ", b"abcdefghijklmnopqrstuvwxyz"], "encrypt", 3)
    assert res.stdout == b"DEFGHIJKLMNOPQRSTUVWXYZABC\ndefghijklmnopqrstuvwxyzabc\n"


def test_rot13_twice_is_identity():
    first = run(TEXTS, "encrypt", 13)
    assert first.returncode == 0
    lines = first.stdout.split(b"\n")[:-1]
    second = run(lines, "encrypt", 13)
    assert second.stdout == b"".join(t + b"\n" for t in TEXTS)


@pytest.mark.parametrize("k", [1, 3, 25, 26, -7, 1000, INT_MAX, INT_MIN])
def test_roundtrip(k):
    enc = run(TEXTS, "encrypt", k)
    assert enc.returncode == 0
    lines = enc.stdout.split(b"\n")[:-1]
    dec = run(lines, "decrypt", k)
    assert dec.stdout == b"".join(t + b"\n" for t in TEXTS), (
        f"decrypt не отменяет encrypt при k={k}"
    )


@pytest.mark.parametrize("k", [3, 27, 1000, INT_MAX])
def test_shift_equivalent_mod_26(k):
    a = run(TEXTS, "encrypt", k).stdout
    b = run(TEXTS, "encrypt", k - 26).stdout
    c = run(TEXTS, "decrypt", -k).stdout if k != INT_MIN else b""
    assert a == b, f"сдвиги {k} и {k - 26} должны давать одинаковый результат"
    assert a == c, f"encrypt {k} должен совпадать с decrypt {-k}"


def test_max_length_line():
    rnd = random.Random(7)
    line = bytes(rnd.choice(ALPHABET + b" 0123.,") for _ in range(1000))
    assert len(line) == 1000
    check([line], "encrypt", 11)
    check([line], "decrypt", INT_MIN)


def random_line(rnd):
    n = rnd.randint(0, 80)
    pool = ALPHABET * 3 + b"  0123456789.,!?-" + CYRILLIC
    return bytes(rnd.choice(pool) for _ in range(n))


@pytest.mark.parametrize("seed", range(10))
def test_random(seed):
    rnd = random.Random(seed)
    lines = [random_line(rnd) for _ in range(200)]
    k = rnd.choice([rnd.randint(-100, 100), rnd.randint(INT_MIN, INT_MAX)])
    check(lines, "encrypt", k)
    check(lines, "decrypt", k)


# ---------- проверка аргументов командной строки (реализовано в main.c) ----------

@pytest.mark.parametrize(
    "args",
    [[], ["encrypt"], ["encrypt", "1", "2"], ["Encrypt", "1"], ["foo", "1"],
     ["encrypt", "abc"], ["encrypt", "3x"], ["encrypt", ""], ["encrypt", "1.5"],
     ["encrypt", str(INT_MAX + 1)], ["decrypt", str(INT_MIN - 1)],
     ["decrypt", "99999999999999999999"]],
)
def test_bad_arguments(args):
    res = subprocess.run([BINARY] + args, input=b"abc\n", capture_output=True, timeout=5)
    assert res.returncode == 1
    assert res.stdout == b""
    assert res.stderr.startswith(b"Usage: ")


def test_plus_sign_in_shift():
    res = subprocess.run([BINARY, "encrypt", "+3"], input=b"abc\n", capture_output=True, timeout=5)
    assert res.returncode == 0
    assert res.stdout == b"def\n"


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

ASAN_SHIFTS = [0, 1, 3, 26, -1, -27, 12345, INT_MAX, INT_MIN, INT_MIN + 1]


@pytest.mark.parametrize("mode", ["encrypt", "decrypt"])
@pytest.mark.parametrize("k", ASAN_SHIFTS)
def test_no_undefined_behavior(asan_binary, mode, k):
    res = run(TEXTS, mode, k, asan_binary, SANITIZER_ENV)
    stderr = res.stderr.decode(errors="replace")
    assert res.returncode == 0 and "runtime error" not in stderr, (
        f"Санитайзер обнаружил проблему (переполнение int или ошибку памяти), "
        f"код {res.returncode}:\n{stderr[:1500]}"
    )
    check(TEXTS, mode, k, asan_binary, SANITIZER_ENV)


@pytest.mark.parametrize("mode", ["encrypt", "decrypt"])
def test_no_undefined_behavior_max_line(asan_binary, mode):
    line = bytes(ALPHABET[i % len(ALPHABET)] for i in range(1000))
    res = run([line, b"", line], mode, INT_MIN, asan_binary, SANITIZER_ENV)
    stderr = res.stderr.decode(errors="replace")
    assert res.returncode == 0 and "runtime error" not in stderr, (
        f"Санитайзер обнаружил проблему, код {res.returncode}:\n{stderr[:1500]}"
    )
