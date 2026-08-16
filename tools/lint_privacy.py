"""Privacy lint (T0.4, CLAUDE.md "Privacy in code").

Fails the build if any log*/print call is passed `msg.content.text`, `sender.raw`, or a
variable assigned from either — directly, or via an f-string / .format() / %-format
argument. AST-based on purpose: grep can't see through a variable that quietly carries
tainted text three lines later.

This is deliberately conservative and flow-insensitive: once a name is assigned from a
tainted expression anywhere in a function, it stays tainted for the rest of that
function. False positives are cheap (add to the allowlist with a reason); a silent leak
is not.
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ALLOWLIST_PATH = ROOT / "tools" / "privacy_lint_allowlist.txt"

# Attribute chains that are PII by construction (doc 04 §4, ADR-0002).
_TAINTED_ATTR_CHAINS = {
    ("content", "text"),
    ("sender", "raw"),
}

_LOG_METHOD_NAMES = {"debug", "info", "warning", "warn", "error", "exception", "critical", "log"}


def _attr_chain(node: ast.expr) -> tuple[str, ...] | None:
    """Return ('content', 'text') for `anything.content.text`, else None."""
    parts: list[str] = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if not isinstance(node, (ast.Name, ast.Attribute, ast.Call)):
        return None
    parts.reverse()
    return tuple(parts)


def _is_tainted_expr(node: ast.expr, tainted_names: set[str]) -> bool:
    for sub in ast.walk(node):
        if isinstance(sub, ast.Attribute):
            chain = _attr_chain(sub)
            if chain is not None and tuple(chain[-2:]) in _TAINTED_ATTR_CHAINS:
                return True
        if isinstance(sub, ast.Name) and sub.id in tainted_names:
            return True
    return False


class Violation:
    def __init__(self, path: Path, lineno: int, detail: str) -> None:
        self.path = path
        self.lineno = lineno
        self.detail = detail

    def key(self) -> str:
        return f"{self.path.relative_to(ROOT).as_posix()}:{self.lineno}"

    def __str__(self) -> str:
        return f"{self.key()}: {self.detail}"


def _is_log_call(call: ast.Call) -> bool:
    func = call.func
    if isinstance(func, ast.Name):
        return func.id == "print"
    if isinstance(func, ast.Attribute):
        return func.attr in _LOG_METHOD_NAMES
    return False


def _scan_function(fn: ast.FunctionDef | ast.AsyncFunctionDef, path: Path) -> list[Violation]:
    violations: list[Violation] = []
    tainted_names: set[str] = set()

    # First pass: collect every name ever assigned from a tainted expression, anywhere
    # in the function body — flow-insensitive on purpose (see module docstring).
    for node in ast.walk(fn):
        if isinstance(node, ast.Assign):
            if _is_tainted_expr(node.value, tainted_names):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        tainted_names.add(target.id)
        elif (
            isinstance(node, ast.AnnAssign)
            and node.value is not None
            and isinstance(node.target, ast.Name)
            and _is_tainted_expr(node.value, tainted_names)
        ):
            tainted_names.add(node.target.id)

    # Second pass (needs the full tainted-name set from above, so it's separate):
    for node in ast.walk(fn):
        if isinstance(node, ast.Call) and _is_log_call(node):
            args = list(node.args) + [kw.value for kw in node.keywords]
            for arg in args:
                if _is_tainted_expr(arg, tainted_names):
                    violations.append(
                        Violation(path, node.lineno, "log/print call passed message text or sender.raw")
                    )
                    break
    return violations


def scan_file(path: Path) -> list[Violation]:
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    except SyntaxError:
        return []
    violations: list[Violation] = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            violations.extend(_scan_function(node, path))
    return violations


def load_allowlist() -> set[str]:
    if not ALLOWLIST_PATH.exists():
        return set()
    keys = set()
    for line in ALLOWLIST_PATH.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if line:
            keys.add(line)
    return keys


def scan_paths(paths: list[Path]) -> list[Violation]:
    allow = load_allowlist()
    violations: list[Violation] = []
    for base in paths:
        if not base.exists():
            continue
        files = [base] if base.is_file() else sorted(base.rglob("*.py"))
        for f in files:
            for v in scan_file(f):
                if v.key() not in allow:
                    violations.append(v)
    return violations


def main(argv: list[str]) -> int:
    targets = argv or ["engine", "backend", "channels", "tools"]
    paths = [ROOT / t for t in targets]
    violations = scan_paths(paths)
    if violations:
        for v in violations:
            print(v)
        print(f"\n{len(violations)} privacy violation(s). See CLAUDE.md \"Privacy in code\".")
        return 1
    print("privacy lint: clean")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
