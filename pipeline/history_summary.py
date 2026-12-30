"""Summarize the daily bounded job sample stored in ``data/history.csv``."""

import csv
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path
from statistics import median
from typing import Any

DEFAULT_HISTORY_PATH = Path(__file__).resolve().parents[1] / "data" / "history.csv"


def summarize_history(path: str | Path = DEFAULT_HISTORY_PATH) -> dict[str, Any]:
    """Return day coverage and active-job statistics for each role family."""
    observations: dict[str, list[tuple[date, int]]] = defaultdict(list)
    days: set[date] = set()

    with Path(path).open(newline="", encoding="utf-8") as stream:
        reader = csv.DictReader(stream)
        required = {"day", "role_family", "active_jobs"}
        if reader.fieldnames is None or not required.issubset(reader.fieldnames):
            raise ValueError(f"History CSV must include columns: {', '.join(sorted(required))}")

        for row in reader:
            try:
                observed_day = date.fromisoformat(row["day"])
                family = row["role_family"]
                active_jobs = int(row["active_jobs"])
            except (TypeError, ValueError) as error:
                raise ValueError(f"Invalid history row {reader.line_num}: {row}") from error
            if not family:
                raise ValueError(f"Missing role_family on history row {reader.line_num}")
            days.add(observed_day)
            observations[family].append((observed_day, active_jobs))

    ordered_days = sorted(days)
    missing_days = []
    if ordered_days:
        observed = days
        current = ordered_days[0]
        while current < ordered_days[-1]:
            current += timedelta(days=1)
            if current not in observed:
                missing_days.append(current.isoformat())

    role_families = {}
    for family, rows in sorted(observations.items()):
        rows.sort(key=lambda observation: observation[0])
        values = [active_jobs for _, active_jobs in rows]
        role_families[family] = {
            "first_day": rows[0][0].isoformat(),
            "last_day": rows[-1][0].isoformat(),
            "first_active_jobs": values[0],
            "last_active_jobs": values[-1],
            "min_active_jobs": min(values),
            "median_active_jobs": median(values),
            "max_active_jobs": max(values),
        }

    return {
        "observation_days": len(ordered_days),
        "first_day": ordered_days[0].isoformat() if ordered_days else None,
        "last_day": ordered_days[-1].isoformat() if ordered_days else None,
        "missing_days": missing_days,
        "role_families": role_families,
    }


def format_summary(summary: dict[str, Any]) -> str:
    """Format a compact overview and per-family statistics table."""
    if not summary["observation_days"]:
        return "History contains no observations."

    lines = [
        f"History: {summary['observation_days']} observation days, "
        f"{summary['first_day']} to {summary['last_day']}",
        "Missing calendar days: " + (", ".join(summary["missing_days"]) or "none"),
        "",
        "Role family       First observed (jobs)   Last observed (jobs)   Min   Median   Max",
    ]
    for family, stats in summary["role_families"].items():
        first = f"{stats['first_day']} ({stats['first_active_jobs']})"
        last = f"{stats['last_day']} ({stats['last_active_jobs']})"
        lines.append(
            f"{family:<18} {first:<22} {last:<22} "
            f"{stats['min_active_jobs']:>3}   {stats['median_active_jobs']:>6g}   {stats['max_active_jobs']:>3}"
        )
    return "\n".join(lines)


def main() -> None:
    """Print the summary for the repository's history file."""
    print(format_summary(summarize_history(DEFAULT_HISTORY_PATH)))


if __name__ == "__main__":
    main()
