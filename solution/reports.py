"""Local outputs shared by bootstrap and the standalone benchmark scripts."""
import json
from pathlib import Path

REPORT_DIR = Path(__file__).resolve().parent / "results" / "benchmarks"


def write_report(path: Path, data: dict, *, indent: int = 1) -> None:
    """Create output directories on write so imports and read-only checks stay side-effect free."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=indent), encoding="utf-8")
