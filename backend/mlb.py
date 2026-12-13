"""MLB client with a persistent, season-keyed SQLite response cache."""
import json
import os
import sqlite3
import time
from pathlib import Path

import httpx

BASE_URL = 'https://statsapi.mlb.com/api/v1'
CACHE_PATH = Path(os.getenv('DIAMONDIQ_CACHE', str(Path(__file__).resolve().parents[1] / 'data' / 'cache.sqlite3')))
TTL = 900


class MLBError(Exception):
    pass


def cache_read(key):
    CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(CACHE_PATH) as db:
        db.execute('CREATE TABLE IF NOT EXISTS responses (key TEXT PRIMARY KEY, body TEXT NOT NULL, fetched REAL NOT NULL)')
        row = db.execute('SELECT body, fetched FROM responses WHERE key=?', (key,)).fetchone()
    return (json.loads(row[0]), row[1]) if row else None


def cache_write(key, body, fetched):
    with sqlite3.connect(CACHE_PATH) as db:
        db.execute('INSERT OR REPLACE INTO responses VALUES (?, ?, ?)', (key, json.dumps(body), fetched))


async def fetch(path, params):
    key = path + '?' + json.dumps(params, sort_keys=True)
    old = cache_read(key)
    if old and time.time() - old[1] < TTL:
        return old[0], 'cached', old[1]
    try:
        async with httpx.AsyncClient(timeout=12.0) as client:
            response = await client.get(f'{BASE_URL}/{path}', params=params)
            response.raise_for_status()
            data = response.json()
        if not isinstance(data, dict):
            raise ValueError('Unexpected MLB response')
    except (httpx.HTTPError, ValueError) as exc:
        if old:
            return old[0], 'stale cache', old[1]
        raise MLBError('MLB data unavailable. Try again or use demo mode.') from exc
    fetched = time.time()
    cache_write(key, data, fetched)
    return data, 'MLB Stats API', fetched


def parse_standings(payload):
    teams = []
    try:
        for division in payload['records']:
            for row in division['teamRecords']:
                wins, losses = int(row['wins']), int(row['losses'])
                if wins + losses == 0:
                    continue
                scored, allowed = int(row['runsScored']), int(row['runsAllowed'])
                teams.append({'id': row['team']['id'], 'name': row['team']['name'],
                              'division': division.get('division', {}).get('id'),
                              'wins': wins, 'losses': losses, 'runs_scored': scored,
                              'runs_allowed': allowed})
    except (KeyError, TypeError, ValueError) as exc:
        raise MLBError('Unexpected standings format from MLB.') from exc
    if not teams:
        raise MLBError('No completed games found for this season.')
    return teams


async def standings(season):
    data, source, fetched = await fetch('standings', {'leagueId': '103,104', 'season': season, 'standingsTypes': 'regularSeason'})
    return parse_standings(data), source, fetched
