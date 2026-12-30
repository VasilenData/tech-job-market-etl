import csv

from pipeline import history_summary


def _write_history(path):
    rows = [
        ["2026-01-01", "data_engineering", 10, 4],
        ["2026-01-01", "data_science_ml", 5, 2],
        ["2026-01-03", "data_engineering", 4, 3],
        ["2026-01-03", "other", 8, 1],
        ["2026-01-04", "data_engineering", 8, 4],
        ["2026-01-04", "data_science_ml", 7, 5],
    ]
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(["day", "role_family", "active_jobs", "remote_jobs"])
        writer.writerows(rows)


def test_summarize_history_reports_gaps_and_family_statistics(tmp_path):
    path = tmp_path / "history.csv"
    _write_history(path)

    summary = history_summary.summarize_history(path)

    assert summary == {
        "observation_days": 3,
        "first_day": "2026-01-01",
        "last_day": "2026-01-04",
        "missing_days": ["2026-01-02"],
        "role_families": {
            "data_engineering": {
                "first_day": "2026-01-01",
                "last_day": "2026-01-04",
                "first_active_jobs": 10,
                "last_active_jobs": 8,
                "min_active_jobs": 4,
                "median_active_jobs": 8,
                "max_active_jobs": 10,
            },
            "data_science_ml": {
                "first_day": "2026-01-01",
                "last_day": "2026-01-04",
                "first_active_jobs": 5,
                "last_active_jobs": 7,
                "min_active_jobs": 5,
                "median_active_jobs": 6,
                "max_active_jobs": 7,
            },
            "other": {
                "first_day": "2026-01-03",
                "last_day": "2026-01-03",
                "first_active_jobs": 8,
                "last_active_jobs": 8,
                "min_active_jobs": 8,
                "median_active_jobs": 8,
                "max_active_jobs": 8,
            },
        },
    }


def test_main_prints_a_short_table_for_the_history_file(tmp_path, monkeypatch, capsys):
    path = tmp_path / "history.csv"
    _write_history(path)
    monkeypatch.setattr(history_summary, "DEFAULT_HISTORY_PATH", path)

    history_summary.main()

    output = capsys.readouterr().out
    assert "History: 3 observation days, 2026-01-01 to 2026-01-04" in output
    assert "Missing calendar days: 2026-01-02" in output
    assert "data_engineering" in output
    assert "2026-01-03 (8)" in output
