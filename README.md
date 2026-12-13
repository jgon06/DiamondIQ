# DiamondIQ

An independent baseball analytics dashboard that explores MLB regular-season standings and ranks World Series contenders using a transparent statistical model. Built as a full-stack portfolio project around the original Python/FastAPI MLB Stats API integration.

## Quick start (macOS / Linux)

From the extracted `DiamondIQ` directory, run:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python -m uvicorn backend.main:app --reload
```

Open **http://127.0.0.1:8000/dashboard**. Use the season selector to view real MLB standings, or select Fictional demo if the API is unavailable. To open the demo directly: http://127.0.0.1:8000/dashboard?demo=true.

Interactive API docs: http://127.0.0.1:8000/docs. Stop the server with Ctrl+C.

If VS Code shows an invalid interpreter, open the Command Palette (`Cmd+Shift+P`), choose **Python: Select Interpreter**, and select the `.venv/bin/python` in the project root. This is a fresh environment, not the old backend environment.

## Features

- Team directory and season standings from the MLB Stats API.
- Contender rankings with win rate, runs scored, runs allowed and run differential.
- Responsive dashboard, sortable/searchable team table and performance charts.
- Persistent SQLite response cache with a 15-minute freshness window and labeled stale-data fallback.
- Explicit fictional demo mode, no API credentials required.
- Optional historical model fitting and chronological evaluation against fixed and uniform baselines.
- FastAPI OpenAPI documentation, automated tests, Dockerfile and GitHub Actions workflow.

## Architecture

```mermaid
flowchart LR
  UI[Browser dashboard] --> API[FastAPI routes]
  API --> Client[MLB client]
  Client --> Cache[(SQLite cache)]
  Client --> MLB[MLB Stats API]
  API --> Model[Softmax ranking model]
  Train[Historical training script] --> Client
  Train --> Weights[Model JSON]
  Weights --> Model
```

| Path | Purpose |
| --- | --- |
| `backend/main.py` | REST endpoints, static dashboard and error responses |
| `backend/mlb.py` | HTTPX requests, cache and standings parsing |
| `backend/model.py` | Features, softmax scoring and ranking |
| `backend/train.py` | Historical data retrieval, model fitting and holdout evaluation |
| `backend/demo.py` | Clearly labeled fictional teams |
| `frontend/` | HTML, CSS and JavaScript, served directly by FastAPI |
| `tests/` | API, cache, failure handling and model tests |
| `.github/workflows/ci.yml` | Continuous integration |

### API routes

All data routes accept `season` (1998–2100) and `demo=true` for fictional test data.

| Method | Route | Response |
| --- | --- | --- |
| GET | `/` | Welcome and links (original route retained) |
| GET | `/teams` | Team IDs and names (original route retained) |
| GET | `/standings` | Regular-season statistics ordered by win rate |
| GET | `/predictions` | Ranked contenders, model metadata and data provenance |
| GET | `/health` | Service health |
| GET | `/dashboard` | User interface |

```bash
curl 'http://127.0.0.1:8000/predictions?season=2025&demo=true'
```

## Model methodology

For each team with completed games, the two features are centered winning percentage (`wins / games - 0.5`) and run differential per game (`(runs_scored - runs_allowed) / games`). The baseline score is `8 * centered_win_pct + 0.7 * run_diff_per_game`. The softmax function normalizes scores across available teams to sum to one. The fixed coefficients are illustrative, not empirically fitted. These shares are **not calibrated championship probabilities**. The model does not simulate playoff eligibility, matchups, injuries, roster changes or home-field advantage. Completed seasons are retrospective; final regular-season standings must not be interpreted as a prediction made before the season.

### Train a historical model

While connected to the internet, run from the root of the project:

```bash
python -m backend.train
```

The script fetches regular-season standings for 2010–2025 and uses historical World Series winner IDs. It estimates two weights by minimizing regularized season-level cross entropy via gradient descent. Each season has exactly one champion. The training split is 2010–2021; 2022–2025 is a chronological holdout. Evaluation reports mean log loss, top-1 accuracy, top-5 accuracy, and mean champion rank against fixed and uniform baselines. The holdout has only four seasons, so results will be noisy. The saved weights are from the training split only. The API refuses to use the fitted weights for seasons in or before that training period. In-season use is exploratory because the training examples are end-of-regular-season snapshots.

The script writes `data/model.json`, loaded by the API when eligible. Model training and historical evaluation require live data and have not been run against the MLB API in the development environment. No real-world accuracy claims are made. Remove `data/model.json` to revert to the baseline. The synthetic demo always uses the baseline.

## Testing and deployment

```bash
python -m pytest -q
node --check frontend/app.js  # optional, if Node is installed
```

The local suite passed 11 tests using Python 3.13.5, covering the API, demo, parser, mocked upstream failures, cache and synthetic model fitting. The JavaScript syntax check also passed. The live upstream, browser interaction, Docker image build and hosted deployment still need verification on a network-enabled machine.

Optional Docker run:

```bash
docker build -t diamondiq .
docker run --rm -p 8000:8000 diamondiq
```

To persist cache/model data outside the container, mount a writable volume at `/app/data`. No secrets are required. The service is designed as a local portfolio demo; add rate limiting, cache concurrency controls and operational monitoring before public production use.

## Publish to GitHub

Create a new empty repository named `DiamondIQ` on GitHub (do not initialize it with a README). Then run from the extracted project directory:

```bash
git init
git add .
git commit -m "Build DiamondIQ MLB analytics dashboard"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/DiamondIQ.git
git push -u origin main
```

Replace `YOUR_USERNAME` with your GitHub username. If asked to authenticate, use GitHub's supported authentication flow. The `.gitignore` excludes virtual environments, cache databases, generated model weights and local environment files. Review `git status` before publishing. If this project already belongs to a repository, preserve its Git history and integrate the changes instead of reinitializing it.

## Data sources

- MLB Stats API: https://statsapi.mlb.com/api/v1/ (public-facing, community-documented endpoints; availability and usage terms may change).
- Endpoint reference: https://github.com/toddrob99/MLB-StatsAPI/wiki/Endpoints
- World Series history: https://www.mlb.com/postseason/history/world-series

Independent educational project, not affiliated with Major League Baseball. No MLB logos or third-party images are bundled. Fictional demo data is not real baseball data.


## Model Evaluation

The model was trained on MLB seasons from 2010–2021 and evaluated on held-out seasons from 2022–2025.

| Metric | Trained Model | Original Baseline |
|---|---:|---:|
| Top-1 Accuracy | 25% | 25% |
| Top-5 Accuracy | 100% | 100% |
| Mean Champion Rank | 3.0 | 3.0 |
| Log Loss | 2.290 | 2.465 |

The trained model achieved a 7.1% reduction in log loss compared with the original heuristic baseline. These preliminary results cover only four held-out seasons and do not establish reliable future championship predictions.

## Testing Results

- 11 out of 11 automated tests passed.
- Verified historical MLB data retrieval.
- Verified local frontend and backend integration.
- Verified database caching and error handling.
