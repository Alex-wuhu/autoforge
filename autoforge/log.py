"""Results logging for autoforge optimization runs."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

HEADER = ["iteration", "commit", "score", "prev_score", "status", "description"]


@dataclass
class LogEntry:
    iteration: int
    commit: str
    score: float
    prev_score: float
    status: str  # "keep" | "discard" | "crash"
    description: str


def init_log(path: str = "results.tsv") -> None:
    """Create results.tsv with header if it doesn't exist."""
    p = Path(path)
    if not p.exists():
        with open(p, "w", newline="") as f:
            writer = csv.writer(f, delimiter="\t")
            writer.writerow(HEADER)


def append_log(entry: LogEntry, path: str = "results.tsv") -> None:
    """Append one experiment result to the log."""
    with open(path, "a", newline="") as f:
        writer = csv.writer(f, delimiter="\t")
        writer.writerow([
            entry.iteration,
            entry.commit,
            f"{entry.score:.2f}",
            f"{entry.prev_score:.2f}",
            entry.status,
            entry.description,
        ])


def read_log(path: str = "results.tsv") -> list[LogEntry]:
    """Read all entries from the log."""
    entries = []
    p = Path(path)
    if not p.exists():
        return entries
    with open(p) as f:
        reader = csv.DictReader(f, delimiter="\t")
        for row in reader:
            entries.append(LogEntry(
                iteration=int(row["iteration"]),
                commit=row["commit"],
                score=float(row["score"]),
                prev_score=float(row["prev_score"]),
                status=row["status"],
                description=row["description"],
            ))
    return entries


def get_best_score(path: str = "results.tsv") -> float:
    """Return the best score so far, or 0.0 if no entries."""
    entries = read_log(path)
    if not entries:
        return 0.0
    return max(e.score for e in entries if e.status == "keep")
