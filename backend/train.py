"""Fetch historical regular-season standings, fit and evaluate a softmax ranking.
Run from project root: python -m backend.train
"""
import asyncio
import json
import math
from .mlb import standings
from .model import BASELINE, MODEL_PATH, features, probabilities

# MLB World Series champions, 2010–2025, keyed by MLB team ID.
CHAMPIONS = {2010:137, 2011:138, 2012:137, 2013:111, 2014:137, 2015:118,
             2016:112, 2017:117, 2018:111, 2019:120, 2020:119, 2021:144,
             2022:117, 2023:140, 2024:119, 2025:119}


def fit(seasons, steps=1200, rate=0.1, reg=0.025):
    if not seasons:
        raise ValueError('Training seasons required')
    weights = [0., 0.]
    for _ in range(steps):
        grad = [0., 0.]
        for teams, champion in seasons:
            p = probabilities(teams, weights)
            winner = next(t for t in teams if t['id'] == champion)
            for j, actual in enumerate(features(winner)):
                grad[j] += sum(prob * features(t)[j] for prob, t in zip(p, teams)) - actual
        weights = [w - rate*(g/len(seasons)+reg*w) for w,g in zip(weights,grad)]
    return weights


def evaluate(seasons, weights):
    losses, ranks = [], []
    for teams, winner in seasons:
        p = probabilities(teams, weights)
        ranked = sorted(zip(teams,p), key=lambda item: (-item[1],item[0]['id']))
        rank = next(i+1 for i,(t,_) in enumerate(ranked) if t['id']==winner)
        probability = ranked[rank-1][1]
        losses.append(-math.log(max(probability, 1e-15)))
        ranks.append(rank)
    return {'seasons':len(ranks), 'mean_log_loss':sum(losses)/len(losses),
            'top_1_accuracy':sum(r==1 for r in ranks)/len(ranks),
            'top_5_accuracy':sum(r<=5 for r in ranks)/len(ranks),
            'mean_champion_rank':sum(ranks)/len(ranks)}


async def main():
    history = {}
    for year, winner in CHAMPIONS.items():
        teams, source, _ = await standings(year)
        if len(teams) != 30 or len({t['id'] for t in teams}) != 30 or winner not in {t['id'] for t in teams}:
            raise ValueError(f'Incomplete standings for {year}')
        history[year] = (teams, winner)
        print(f'Loaded {year} ({source})')
    train = [history[y] for y in history if y <= 2021]
    holdout = [history[y] for y in history if y > 2021]
    weights = fit(train)
    report = {'training_years': [2010, 2021], 'holdout_years': [2022, 2025],
              'fitted': evaluate(holdout, weights), 'baseline': evaluate(holdout, BASELINE),
              'uniform': evaluate(holdout, [0.,0.])}
    # Keep fitted weights from the training split, so predictions for held-out years remain out of sample.
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    MODEL_PATH.write_text(json.dumps({'weights':weights, 'trained_through':2021, 'evaluation':report}, indent=2)+'\n')
    print(json.dumps(report, indent=2))

if __name__ == '__main__':
    asyncio.run(main())
