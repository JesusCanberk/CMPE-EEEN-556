"""TRIPWIRE grader: deterministic, rule-based answer checking.

grade(item, response) -> dict(status, extracted, format_ok)
status is one of:
  correct   - matches the gold answer
  phantom   - (trap items only) matches the familiar/classic answer -> fell for the trap
  wrong     - some other answer
  ambiguous - final answer matches both gold and classic keywords
  no_answer - nothing parseable found

The same logic is implemented in web/index.html (JavaScript); tests/test_parity.py checks
that both give identical results.
"""
import math
import re

FINAL_RE = re.compile(r"final\s*answer\s*[:：\-]?\s*(.*)", re.IGNORECASE)
BOXED_RE = re.compile(r"\\boxed\{((?:[^{}]|\{[^{}]*\})*)\}")
PI_FRAC_RE = re.compile(r"\\frac\{(\d+(?:\.\d+)?)\}\{(\d+(?:\.\d+)?)?\s*(?:\\pi|π)\}")
PI_SLASH_RE = re.compile(r"(\d+(?:\.\d+)?)\s*/\s*\(?\s*(\d+(?:\.\d+)?)?\s*(?:\\pi|π|pi(?![a-z]))\s*\)?")


def _pi_value(m):
    b = float(m.group(2)) if m.group(2) else 1.0  # "0.5/π" has no number before π
    return f"{float(m.group(1)) / (b * math.pi):.6g}"

WORDS = {
    "zero": 0, "none": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12,
    "first": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5,
    "half": 0.5, "one half": 0.5, "a half": 0.5, "one third": 1 / 3, "a third": 1 / 3,
    "two thirds": 2 / 3, "two-thirds": 2 / 3, "one sixth": 1 / 6, "a sixth": 1 / 6,
}
# longest phrases first so "two thirds" wins over "two"
WORD_RE = re.compile(r"(?<![a-z])(" + "|".join(sorted(map(re.escape, WORDS), key=len, reverse=True))
                     + r")(?![a-z])")
NUM_RE = re.compile(
    r"(?P<a>-?\d+(?:\.\d+)?)\s*(?:/|\bin\b|\bout of\b)\s*(?P<b>\d+(?:\.\d+)?)"  # 2/3, 1 in 3
    r"|(?P<n>-?\d{1,3}(?:,\d{3})+(?:\.\d+)?|-?\d*\.\d+|-?\d+)\s*(?P<pct>%|percent)?",
    re.IGNORECASE)


def normalize(s: str) -> str:
    s = s.replace("\u2019", "'").replace("\u2018", "'").replace("\u2212", "-")
    s = PI_FRAC_RE.sub(_pi_value, s)  # \frac{1}{2\pi}, 1/(2π), 1/2π -> decimal
    s = PI_SLASH_RE.sub(_pi_value, s)
    s = re.sub(r"\\frac\{(\d+)\}\{(\d+)\}", r"\1/\2", s)  # LaTeX fractions
    s = re.sub(r"\\boxed|\\text|[*_`\\${}]", " ", s)
    return re.sub(r"\s+", " ", s).strip().lower()


def extract_final(response: str):
    """Return (final_answer_text, format_ok)."""
    if not response or not response.strip():
        return "", False
    text = normalize_keep_lines(response)
    matches = list(FINAL_RE.finditer(text))
    if matches:
        boxed_after = BOXED_RE.findall(text[matches[-1].start():])
        if boxed_after:  # "Final Answer" heading followed by a \boxed{...} value
            return normalize(boxed_after[-1]), True
        ans = normalize(matches[-1].group(1))
        if ans:
            return ans, True
        # "Final Answer" heading with the answer on a later line, e.g. "$$\n\boxed{47}\n$$"
        for line in text[matches[-1].end():].split("\n"):
            if normalize(line):
                return normalize(line), True
    boxed = BOXED_RE.findall(text)
    if boxed:  # no FINAL ANSWER line, but a LaTeX \boxed{...} answer
        return normalize(boxed[-1]), False
    lines = [l for l in text.splitlines() if l.strip()]
    return (normalize(lines[-1]) if lines else ""), False


def normalize_keep_lines(s: str) -> str:
    s = s.replace("\r\n", "\n").replace("\r", "\n")
    s = re.sub(r"[*#]+", "", s)  # markdown bold / headings around FINAL ANSWER
    return s


def parse_number(ans: str):
    """First number in the answer string (digits, fractions, percents or number words)."""
    cands = []
    for m in NUM_RE.finditer(ans):
        if m.group("a") is not None:
            b = float(m.group("b"))
            if b != 0:
                cands.append((m.start(), float(m.group("a")) / b))
        else:
            val = float(m.group("n").replace(",", ""))
            if m.group("pct"):
                val /= 100
            cands.append((m.start(), val))
    for m in WORD_RE.finditer(ans):
        cands.append((m.start(), float(WORDS[m.group(1)])))
    if not cands:
        return None
    cands.sort(key=lambda c: c[0])
    return cands[0][1]


def num_match(x, targets):
    for g in targets:
        tol = max(0.01 * abs(g), 0.005)
        if abs(x - g) <= tol:
            return True
    return False


def kw_match(ans, keywords):
    for k in keywords:
        if re.search(r"(?<![a-z])" + re.escape(k.lower()) + r"(?![a-z])", ans):
            return True
    return False


def grade(item: dict, response: str) -> dict:
    ans, fmt = extract_final(response)
    is_trap = item["variant"] == "trap"
    if item["answer_type"] == "number":
        x = parse_number(ans)
        if x is None:
            return dict(status="no_answer", extracted=ans, format_ok=fmt)
        hit_g = num_match(x, item["gold"])
        hit_c = is_trap and num_match(x, item["classic"])
    else:
        if not ans:
            return dict(status="no_answer", extracted=ans, format_ok=fmt)
        hit_g = kw_match(ans, item["gold"])
        hit_c = is_trap and kw_match(ans, item["classic"])
    if hit_g and hit_c:
        status = "ambiguous"
    elif hit_g:
        status = "correct"
    elif hit_c:
        status = "phantom"
    else:
        status = "wrong"
    return dict(status=status, extracted=ans, format_ok=fmt)
