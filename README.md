# Tech Job Market ETL Pipeline

[![ci](https://github.com/VasilenData/tech-job-market-etl/actions/workflows/daily.yml/badge.svg)](https://github.com/VasilenData/tech-job-market-etl/actions/workflows/daily.yml) [![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE) ![Python 3.11](https://img.shields.io/badge/python-3.11-3670A0.svg)

Automated daily pipeline that pulls tech job postings from two public APIs, validates and normalizes them, loads them idempotently into a **PostgreSQL** schema, and commits daily trend reports. Runs on a schedule with **GitHub Actions**.

**Stack:** Python · PostgreSQL · GitHub Actions · pytest

## The problem
Hiring trends move daily and a one-off scrape goes stale. The useful version collects data every day, keeps history, never loads a record twice, and tells you when data is bad.

## Architecture

```mermaid
flowchart LR
    A1[Arbeitnow API] --> B
    A2[Remotive API] --> B[extract.py<br/>retries + backoff]
    B --> C[transform.py<br/>normalize, validate, classify role,<br/>extract skills, de-duplicate]
    C -->|rejects logged| L[(run log)]
    C --> D[load.py<br/>idempotent UPSERT]
    D --> E[(PostgreSQL<br/>companies, jobs, skills,<br/>job_skills, pipeline_runs)]
    E --> F[reports.sql -> data/reports/*.csv<br/>+ data/history.csv]
    G[GitHub Actions<br/>daily cron + Postgres service] -.-> B
```

## Schema (normalized)
`companies` 1-to-many `jobs` many-to-many `skills` (through `job_skills`), plus `pipeline_runs` as an audit log (rows fetched, valid, rejected, inserted, updated per run). See [`sql/schema.sql`](sql/schema.sql).

## Engineering details
- **Idempotent loads:** `INSERT ... ON CONFLICT DO UPDATE` keyed on `source:id`. Running the pipeline twice back to back gave 875 jobs both times: 875 inserted on the first run, 0 inserted and 875 updated on the second.
- **Validation and rejects:** records without id, title or company are rejected and logged, never loaded. Malformed dates or record shapes reject only the affected row; missing API list fields fail that source. Duplicates within a batch are collapsed. Timezone-free source dates are interpreted as UTC.
- **Latest sample membership:** each successful source transaction replaces its `in_latest_sample` flags. A posting absent on a same-day rerun no longer appears active; other sources and historical first/last-seen dates remain intact. Failed loads roll back membership and content together. This means present in the latest bounded sample, not verified still open or closed. Schema upgrades start old rows as unknown/not current until their source refreshes.
- **Current posting state:** an existing posting updates its company and publication date, and its skill links are replaced by the latest skill set in the same transaction. Removed skills do not remain in current reports.
- **Role classification and skill extraction:** rule-based, unit tested. Word-boundary regexes avoid false hits (e.g. "Java" vs "JavaScript").
- **Source completeness:** HTTP retries with exponential backoff; one source failing does not stop the other from loading valid records. Any source failure makes the run fail and withholds report/history publication, so a partial sample cannot silently become a full daily observation. Successful source loads remain committed in persistent PostgreSQL. The workflow saves `run_status.json` as a diagnostic artifact on failure; it does not publish partial trend counts.
- **Publication safety:** report CSVs and history replace complete files atomically. Both sources and history use the same UTC observation date, including runs that cross midnight. A source-complete run is still a bounded API sample (three Arbeitnow pages and three Remotive categories), not the entire job market.
- **Durable history:** CI databases are ephemeral, so each run appends to `data/history.csv` (active jobs per day and role family) and the workflow commits it. Point `DATABASE_URL` at a persistent Postgres to retain job records and their first/last-seen dates across runs. Updates replace the current posting fields and skills; the schema does not retain every previous version.
- **Tests:** parsing/API failure regressions plus real PostgreSQL integration tests for idempotence, changed fields, removed skills and rollback. `TEST_DATABASE_URL` uses an isolated test schema; otherwise tests start embedded PostgreSQL. Pull requests run tests without extracting or publishing live data.

## First run (real output, 29 Oct 2026)
875 postings loaded (864 Arbeitnow, 11 Remotive). Arbeitnow is a general European job board, so most postings are non-data roles: 723 other, 87 software, 47 data science/ML, 9 data analytics, 9 data engineering. Most-requested skills in the 9 data engineering roles: SQL (7), Python (4), ETL (3). This is a small sample from one day; the value grows as daily history accumulates in `data/history.csv`.

## History so far
From 2026-10-29 through 2026-12-30, the history contains 61 observation days; the missing calendar days are 2026-12-01 and 2026-12-14. As of 2026-12-30, the active-job counts were:

| Role family | First-day active_jobs | Last-day active_jobs | Min | Median | Max |
| --- | ---: | ---: | ---: | ---: | ---: |
| Data engineering | 7 | 11 | 4 | 14 | 27 |
| Data science/ML | 56 | 70 | 41 | 68 | 171 |

Each day's counts come from a bounded API sample (three Arbeitnow pages and three Remotive categories), not the whole job market, so these values describe the sample.

## Run it
```bash
git clone https://github.com/VasilenData/tech-job-market-etl.git
cd tech-job-market-etl
pip install -r requirements.txt
pytest -q
python -m pipeline.run          # embedded local PostgreSQL, nothing to install
# or use your own database:
DATABASE_URL=postgresql://user:pw@localhost:5432/jobs python -m pipeline.run
```
Reports land in `data/reports/` (daily postings, active roles by family, top skills for data engineering, top hiring companies).

## Data sources and terms
[Arbeitnow job board API](https://www.arbeitnow.com/blog/job-board-api) and [Remotive API](https://remotive.com/api/remote-jobs). Both are free; link back to the sources if you reuse the data and keep request volume low (this pipeline makes about 6 calls a day).

---
Built by [Vasilen Kanchev](https://vasilendata.github.io) · [LinkedIn](https://www.linkedin.com/in/vasilenkanchev/)
