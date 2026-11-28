"""Rule-file loader. Classical rule data lives in YAML with a source (docs/01-data-policy.md)."""
from pathlib import Path
import yaml

_REQUIRED = ("rule_id", "system", "version", "source", "support", "data")
_SUPPORT = {"Agreed", "Majority", "Conflict", "Missing", "Resolved"}


def load_rule(name: str) -> dict:
    """Load rules/<name>.yaml and refuse files that lack provenance."""
    doc = yaml.safe_load((Path(__file__).parent / f"{name}.yaml").read_text(encoding="utf-8"))
    missing = [k for k in _REQUIRED if k not in doc]
    if missing:
        raise ValueError(f"rule file {name!r} lacks required keys: {missing}")
    if doc["support"] not in _SUPPORT:
        raise ValueError(f"rule file {name!r} has unknown support level {doc['support']!r}")
    return doc
