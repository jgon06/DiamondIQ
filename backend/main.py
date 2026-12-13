"""DiamondIQ REST API and same-origin dashboard."""
from datetime import date, datetime, timezone
from pathlib import Path
from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from . import mlb
from .demo import DEMO
from .model import rank_teams

app = FastAPI(title='DiamondIQ API', version='1.0.0')
FRONTEND = Path(__file__).resolve().parents[1] / 'frontend'
app.mount('/assets', StaticFiles(directory=FRONTEND), name='assets')


@app.get('/')
def home():
    return {'message': 'Welcome to DiamondIQ!', 'dashboard': '/dashboard', 'docs': '/docs'}


@app.get('/dashboard', include_in_schema=False)
def dashboard():
    return FileResponse(FRONTEND / 'index.html')


@app.get('/health')
def health():
    return {'status': 'ok'}


@app.get('/teams')
async def get_teams(season: int = Query(default=date.today().year, ge=1998, le=2100), demo: bool = False):
    if demo:
        teams = [{'id': t['id'], 'name': t['name']} for t in DEMO]
        return {'count': len(teams), 'teams': teams, 'source': 'fictional demo'}
    try:
        data, source, _ = await mlb.fetch('teams', {'sportId': 1, 'season': season})
        teams = [{'id': t['id'], 'name': t['name']} for t in data['teams']]
    except (mlb.MLBError, KeyError, TypeError) as exc:
        raise HTTPException(502, 'Could not retrieve MLB teams') from exc
    return {'count': len(teams), 'teams': teams, 'source': source}


@app.get('/predictions')
async def predictions(season: int = Query(default=date.today().year, ge=1998, le=2100), demo: bool = False):
    try:
        if demo:
            teams, source, fetched = DEMO, 'fictional demo', None
        else:
            teams, source, fetched = await mlb.standings(season)
    except mlb.MLBError as exc:
        raise HTTPException(502, str(exc)) from exc
    ranked, model = rank_teams(teams, season, demo)
    return {'season': season, 'demo': demo, 'source': source,
            'fetched_at': datetime.fromtimestamp(fetched, timezone.utc).isoformat() if fetched else None,
            'model': model, 'count': len(ranked), 'teams': ranked,
            'disclaimer': 'Relative contender scores, not calibrated championship probabilities. Regular-season snapshot; does not model playoff bracket or roster changes.'}


@app.get('/standings')
async def get_standings(season: int = Query(default=date.today().year, ge=1998, le=2100), demo: bool = False):
    result = await predictions(season, demo)
    result.pop('model')
    result.pop('disclaimer')
    result['teams'] = sorted(({k:v for k,v in t.items() if k not in ('rank','contender_share')} for t in result['teams']), key=lambda t: (-t['win_pct'], t['name']))
    return result
