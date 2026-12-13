import math
import asyncio
import httpx
import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend import mlb
from backend.demo import DEMO
from backend.model import rank_teams, probabilities
from backend.train import fit, evaluate

client = TestClient(app)

def test_original_routes():
    assert client.get('/').json()['message'] == 'Welcome to DiamondIQ!'
    assert client.get('/teams?demo=true').json()['count'] == len(DEMO)

def test_dashboard_assets():
    for path in ['/dashboard','/assets/app.js','/assets/style.css','/docs','/health']:
        assert client.get(path).status_code == 200

def test_demo_rankings():
    response = client.get('/predictions?season=2025&demo=true').json()
    assert response['source'] == 'fictional demo'
    assert response['demo'] is True
    assert response['teams'][0]['name'] == 'Brooklyn Comets'
    assert math.isclose(sum(t['contender_share'] for t in response['teams']),1)
    assert [t['rank'] for t in response['teams']] == list(range(1,len(DEMO)+1))

def test_standings():
    data = client.get('/standings?demo=true').json()
    assert 'contender_share' not in data['teams'][0]
    assert data['teams'][0]['win_pct'] >= data['teams'][-1]['win_pct']

def test_invalid_season():
    assert client.get('/predictions?season=1').status_code == 422

def test_parse_mlb_standings():
    data = {'records':[{'division':{'id':201},'teamRecords':[{'team':{'id':1,'name':'Test'},'wins':10,'losses':5,'runsScored':50,'runsAllowed':40}]}]}
    assert mlb.parse_standings(data)[0]['runs_scored'] == 50
    with pytest.raises(mlb.MLBError): mlb.parse_standings({'records':[]})

def test_live_with_mock(monkeypatch):
    async def mock(season): return DEMO, 'MLB Stats API', 1000000000
    monkeypatch.setattr(mlb,'standings',mock)
    r=client.get('/predictions?season=2025')
    assert r.status_code == 200 and not r.json()['demo']

def test_upstream_error(monkeypatch):
    async def fail(season): raise mlb.MLBError('unavailable')
    monkeypatch.setattr(mlb,'standings',fail)
    assert client.get('/predictions').status_code == 502

def test_cache(tmp_path,monkeypatch):
    monkeypatch.setattr(mlb,'CACHE_PATH',tmp_path/'cache.sqlite3')
    assert mlb.cache_read('a') is None
    mlb.cache_write('a',{'ok':True},123)
    assert mlb.cache_read('a') == ({'ok':True},123)

def test_cache_fallback(tmp_path,monkeypatch):
    monkeypatch.setattr(mlb,'CACHE_PATH',tmp_path/'cache.sqlite3')
    key='standings?{}'
    mlb.cache_read(key)
    mlb.cache_write(key,{'records':[]},1)
    async def fail(*args,**kwargs): raise httpx.ConnectError('offline')
    monkeypatch.setattr(httpx.AsyncClient,'get',fail)
    assert asyncio.run(mlb.fetch('standings',{}))[1]=='stale cache'

def test_training_synthetic():
    seasons=[(DEMO,DEMO[0]['id'])]*3
    weights=fit(seasons,steps=150)
    assert evaluate(seasons,weights)['mean_log_loss'] < evaluate(seasons,[0,0])['mean_log_loss']
    assert evaluate(seasons,weights)['top_1_accuracy']==1
