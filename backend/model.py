"""Transparent baseline and optional historically fitted conditional softmax model."""
import json
import math
from pathlib import Path

MODEL_PATH = Path(__file__).resolve().parents[1] / 'data' / 'model.json'
FEATURES = ['win_pct_centered', 'run_diff_per_game']
BASELINE = [8.0, 0.7]


def features(team):
    games = team['wins'] + team['losses']
    return [(team['wins'] / games - 0.5) if games else 0,
            ((team['runs_scored'] - team['runs_allowed']) / games) if games else 0]


def probabilities(teams, weights):
    scores = [sum(w*x for w, x in zip(weights, features(t))) for t in teams]
    if not scores:
        return []
    highest = max(scores)
    exps = [math.exp(s - highest) for s in scores]
    total = sum(exps)
    return [v / total for v in exps]


def model_for(season, demo=False):
    if MODEL_PATH.exists() and not demo:
        model = json.loads(MODEL_PATH.read_text())
        if model['trained_through'] < season:
            return model['weights'], {'kind': 'historically fitted softmax', 'trained_through': model['trained_through']}
    return BASELINE, {'kind': 'heuristic baseline (not calibrated)', 'trained_through': None}


def rank_teams(teams, season, demo=False):
    weights, info = model_for(season, demo)
    ranked = []
    for t, probability in zip(teams, probabilities(teams, weights)):
        win_pct, rd = features(t)
        ranked.append({**t, 'win_pct': win_pct + 0.5, 'run_diff': t['runs_scored'] - t['runs_allowed'],
                       'run_diff_per_game': rd, 'contender_share': probability})
    ranked.sort(key=lambda t: (-t['contender_share'], t['name']))
    return [{**t, 'rank': i+1} for i, t in enumerate(ranked)], info
