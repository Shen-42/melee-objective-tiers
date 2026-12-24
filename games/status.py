"""How far the games are."""
import time

import schedule as games

for s in games.SUITES:
    f = games.folder(s) / "games.jsonl"
    if f.exists():
        r = games.load(f)
        ok = sum(x["valid"] for x in r)
        h = games.read_state(games.folder(s))["active_s"] / 3600
        print(f"{s:7s} {ok}/{len(games.jobs(s))} valid, {len(r) - ok} invalid, {h:.2f} h, {ok / max(h, 1e-9):.0f}/h, "
              f"rounds {games.rounds_done(s)[0] if s in games.SETS else '-'}, last game {time.strftime('%F %T', time.localtime(f.stat().st_mtime))}")
print(f"hours used {games.hours_used():.2f} of {games.TOTAL_HOURS:g}")
for n in ("mot_halt.txt", "mot_done", "mot_second.json"):
    p = games.common.RUNS / n
    if p.exists():
        print(n, p.read_text().strip())
