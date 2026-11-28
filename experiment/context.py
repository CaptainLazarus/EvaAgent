"""Extract a small, text-only control-condition context for one Eva alarm."""

from dataclasses import asdict, dataclass
from pathlib import Path
import re


CONTROL = re.compile(r"\b(if|for|while|switch)\s*\(")
IDENTIFIER = re.compile(r"\b[A-Za-z_][A-Za-z0-9_]*\b")
INTEGER = re.compile(r"(?<![A-Za-z0-9_])[-+]?\d+(?![A-Za-z0-9_])")
KEYWORDS = {
    "break", "case", "char", "const", "continue", "default", "do", "double",
    "else", "enum", "float", "for", "goto", "if", "int", "long", "return",
    "short", "signed", "sizeof", "static", "struct", "switch", "typedef",
    "union", "unsigned", "void", "volatile", "while",
}


@dataclass(frozen=True)
class Candidate:
    id: str
    kind: str
    start_line: int
    end_line: int
    condition: str
    identifiers: tuple[str, ...]
    integer_constants: tuple[int, ...]

    def json(self):
        value = asdict(self)
        value["identifiers"] = list(self.identifiers)
        value["integer_constants"] = list(self.integer_constants)
        return value


def _mask_comments_and_literals(source: str) -> str:
    """Replace comments and literals with spaces while preserving newlines."""
    out = list(source)
    i = 0
    state = "code"
    while i < len(source):
        char = source[i]
        following = source[i + 1] if i + 1 < len(source) else ""
        if state == "code":
            if char == "/" and following == "/":
                out[i] = out[i + 1] = " "
                i += 2
                state = "line_comment"
                continue
            if char == "/" and following == "*":
                out[i] = out[i + 1] = " "
                i += 2
                state = "block_comment"
                continue
            if char == '"':
                out[i] = " "
                state = "string"
            elif char == "'":
                out[i] = " "
                state = "character"
        elif state == "line_comment":
            if char == "\n":
                state = "code"
            else:
                out[i] = " "
        elif state == "block_comment":
            if char == "*" and following == "/":
                out[i] = out[i + 1] = " "
                i += 2
                state = "code"
                continue
            if char != "\n":
                out[i] = " "
        elif state in {"string", "character"}:
            delimiter = '"' if state == "string" else "'"
            if char == "\\" and following:
                if char != "\n":
                    out[i] = " "
                if following != "\n":
                    out[i + 1] = " "
                i += 2
                continue
            if char == delimiter:
                out[i] = " "
                state = "code"
            elif char != "\n":
                out[i] = " "
        i += 1
    return "".join(out)


def _closing_parenthesis(text: str, opening: int) -> int | None:
    depth = 0
    for index in range(opening, len(text)):
        if text[index] == "(":
            depth += 1
        elif text[index] == ")":
            depth -= 1
            if depth == 0:
                return index
    return None


def _for_condition(expression: str) -> str:
    parts = []
    start = 0
    depth = 0
    for index, char in enumerate(expression):
        if char in "([{":
            depth += 1
        elif char in ")]}":
            depth -= 1
        elif char == ";" and depth == 0:
            parts.append(expression[start:index])
            start = index + 1
    parts.append(expression[start:])
    return parts[1] if len(parts) == 3 else expression


def extract_candidates(path: Path, alarm_line: int, radius: int = 80,
                       maximum: int = 24) -> list[Candidate]:
    source = path.read_text(errors="replace")
    masked = _mask_comments_and_literals(source)
    found = []
    for match in CONTROL.finditer(masked):
        opening = masked.find("(", match.start(), match.end())
        closing = _closing_parenthesis(masked, opening)
        if closing is None:
            continue
        # Conservative placement: only a control statement starting a physical
        # line. Inline statements, macros and do/while tails are unsupported.
        line_start = masked.rfind("\n", 0, match.start()) + 1
        if masked[line_start:match.start()].strip():
            continue
        if masked[closing + 1:].lstrip().startswith(";"):
            continue
        if match.group(1) == "for":
            initializer = masked[opening + 1:closing].split(";", 1)[0]
            if re.search(r"\b(int|unsigned|long|short|char|size_t|uint\w*_t)\b", initializer):
                continue
        start_line = masked.count("\n", 0, match.start()) + 1
        end_line = masked.count("\n", 0, closing) + 1
        if end_line < alarm_line - radius or start_line > alarm_line + radius:
            continue
        condition = masked[opening + 1:closing]
        if match.group(1) == "for":
            condition = _for_condition(condition)
        condition = " ".join(condition.split())
        if not condition:
            condition = "1"
        identifiers = tuple(sorted({m.group() for m in IDENTIFIER.finditer(condition)
                                    if m.group() not in KEYWORDS
                                    and not re.search(r"(?:\.|->)\s*$", condition[:m.start()])}))
        constants = []
        for literal in INTEGER.findall(condition):
            try:
                constants.append(int(literal))
            except ValueError:
                pass
        found.append((abs(start_line - alarm_line), start_line, match.group(1), end_line,
                      condition, identifiers, tuple(sorted(set(constants)))))
    found.sort(key=lambda item: (item[0], item[1]))
    candidates = []
    for number, item in enumerate(found[:maximum], 1):
        _, start_line, kind, end_line, condition, identifiers, constants = item
        candidates.append(Candidate(f"C{number:02d}", kind, start_line, end_line,
                                    condition, identifiers, constants))
    return candidates


def alarm_statement(path: Path, line: int) -> str | None:
    lines = path.read_text(errors="replace").split("\n")
    return lines[line - 1].strip() if 1 <= line <= len(lines) else None
