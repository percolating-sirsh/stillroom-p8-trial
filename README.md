# Stillroom

Stillroom is a personal fermentation journal for curious home fermenters: a quiet home for batches, observations and the next check-in. Its parchment-and-olive interface is backed by a real Python/FastAPI service and SQLite database. This single-person edition runs locally and preserves journals across restarts.

[Public design preview](https://percolating-sirsh.github.io/stillroom-p8-trial/) · [Founding decision](https://github.com/percolating-sirsh/stillroom-p8-trial/pull/1)

The Pages site is a labelled static design preview. The working application runs on your computer; the preview does not save data.

## Run the application

From this project folder, with Python 3.12 installed:

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
sh scripts/run.sh
```

Open **http://127.0.0.1:8742**. Start a batch or load the optional fictional sample collection. Open a journal to add observations, choose the next check-in, mark a batch finished, or reopen it. Search matches names and notes; filters distinguish active and finished batches.

Data stays in `.local/stillroom.sqlite3`, which Git ignores. Stop with Ctrl-C and run the same command to resume. Use `sh scripts/run.sh --database /path/to/journal.sqlite3 --port 8742` to choose another database. Back up that SQLite file while the server is stopped. This edition binds only to loopback and has no accounts or remote-access deployment.

## Development

Settings: the P8 Build defaults. Activate `.venv` before running p8; the system Python may be too old or lack pytest. The trial began with checksum-verified p8 0.0.3 and continued on checksum-verified 0.0.7. The p8 source repository was not cloned.

```sh
p8 board
p8 verify --agent codex
p8b build
```

`p8 verify` checks a clean committed tree. `p8b build` generates the book in `.p8/book` and the process view in `.p8/site`. Neither generated view is the application. GitHub Actions builds only merged main and publishes only the static design preview.

- `store`: immutable SQLite snapshots, atomic revisions and persisted observations.
- `journal`: validated workflows, stable retry identifiers and explicit lifecycle changes.
- `web`: typed HTTP boundary, accessible browser controls and trusted local authority checks.
- `app`: dependency composition, loopback startup and complete acceptance journeys.

The schematic is `.p8/schematic.json`; signed product and design contracts live in `.p8/contracts`. Work is claimed, edited through p8 scratch copies, committed with acceptance clauses and delivered by rebase PRs. The history records actual milestones and fixes with their real dates.

## What was verified

Contract and composition tests cover persistence, revision conflicts, search, lifecycle changes, sample idempotence, validation and local request boundaries. Real-browser acceptance also exercised failed creation, a saved observation whose response was lost, safe retry, literal markup, reload persistence, desktop layout and a 390px phone layout. A separate check stopped and restarted the server and recovered the saved journal.

This is an observation journal, not a food-safety assessment or a prediction of readiness.
