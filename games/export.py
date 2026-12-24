"""Copies the results of finished games into data/, without paths, seeds of the machine or replays.

    python games/export.py E       -> data/ai_expert_games.csv
    python games/export.py S       -> data/ai_slippi_games.csv
Only whole rounds are exported, so every matchup has the same number of games.
"""
import csv
import sys

import schedule as games

FILE = {"E": "ai_expert_games.csv", "S": "ai_slippi_games.csv", "E2": "ai_expert_rest_games.csv"}

suite = sys.argv[1]
done, _ = games.rounds_done(suite)
stage = {v: k for k, v in games.common.STAGES.items()}
rows = [r for r in games.valid(games.folder(suite) / "games.jsonl") if r["round"] < done]
with open(games.REPO / "data" / FILE[suite], "w", newline="") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow("game round p1 p2 winner end stocks1 stocks2 dealt1 dealt2 sds1 sds2 stage seed frames model".split())
    for r in rows:
        w.writerow([r["game"], r["round"], *r["chars"], "" if r["winner"] is None else r["winner"], r["end"].strip("!"), *r["stocks"], *r["dealt"],
                    *r["sds"], stage[r["stage"]], r["seed"], r["frames"], r["models"][0]])
print(f"{len(rows)} games in {done} whole rounds -> data/{FILE[suite]}")
