"""docs/01 CI checks 3 and 5 as plain functions (used by test_policy.py)."""
import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROD = [p for p in ROOT.rglob("*.py") if "tests" not in p.parts]


def orphan_strings() -> list[tuple[str, int, str]]:
    """String literals that read like prose (contain a space) outside docstrings and raised errors."""
    bad = []
    for path in PROD:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        skip = set()
        for node in ast.walk(tree):
            if isinstance(node, (ast.Module, ast.FunctionDef, ast.ClassDef)) and node.body and \
                    isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Constant):
                skip.add(id(node.body[0].value))
            if isinstance(node, (ast.Raise, ast.Call)) and (
                    isinstance(node, ast.Raise) or getattr(node.func, "id", "") == "HTTPException"):
                for sub in ast.walk(node):
                    skip.add(id(sub))
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and " " in node.value.strip() \
                    and id(node) not in skip:
                bad.append((str(path.relative_to(ROOT)), node.lineno, node.value))
    return bad


def sample_words() -> list[tuple[str, int, str]]:
    hits = []
    for path in ROOT.rglob("*"):
        if path.is_file() and "tests" not in path.parts and path.suffix in (".py", ".yaml") and "__pycache__" not in path.parts:
            for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                low = line.lower()
                for w in ("sample", "dummy", "demo"):
                    if w in low:
                        hits.append((str(path.relative_to(ROOT)), i, w))
    return hits


if __name__ == "__main__":
    for x in orphan_strings():
        print("ORPHAN", x)
    for x in sample_words():
        print("SAMPLE", x)
