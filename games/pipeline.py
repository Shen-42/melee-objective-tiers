"""Plays every set of games without anyone watching. Run by the melee-objective user service.

Order: Faynt Expert on the 172 panel matchups (E), then the second set in the hours that are left. The second
set is named in $MELEE_LOCAL/runs/mot_second.json: "S" (slippi-ai) if its gate was passed, else "E2" (the
remaining Expert matchups). If nothing is decided two hours after E ends, E2 is played.
Every stage checks what is on disk, so this can be killed and started again. Exit code 3 needs a person: the
reason is in $MELEE_LOCAL/runs/mot_halt.txt.
"""
import json
import os
import signal
import subprocess
import sys
import time

import schedule as games

RUNS = games.common.RUNS
HALT, DONE, LOG, SECOND = RUNS / "mot_halt.txt", RUNS / "mot_done", RUNS / "mot_pipeline.log", RUNS / "mot_second.json"
SLIPPI_PY = games.common.LOCAL / "venv-mot-jax/bin/python"
child = [None]


def say(*x):
    line = f"{time.strftime('%F %T')} " + " ".join(map(str, x))
    print(line, flush=True)
    with open(LOG, "a") as f:
        f.write(line + "\n")


def halt(why):
    HALT.write_text(f"{time.strftime('%F %T')} {why}\n")
    say("HALTED:", why)
    sys.exit(3)


def stop(*_):
    if child[0]:
        child[0].terminate()
        try:
            child[0].wait(40)
        except subprocess.TimeoutExpired:
            child[0].kill()
    sys.exit(0)


def emulators():
    """True if an emulator is running now, from any project."""
    return subprocess.run(["pgrep", "-f", "usr/bin/dolphin-emu"], capture_output=True).returncode == 0


def play(suite):
    d = games.folder(suite)
    d.mkdir(parents=True, exist_ok=True)
    fails = 0
    while True:
        if emulators():
            time.sleep(60)
            if emulators():
                halt("another emulator is running")
        before = len(games.valid(d / "games.jsonl"))
        cmd = [str(SLIPPI_PY), "play_slippi.py"] if suite == "S" else [sys.executable, "play.py"]
        with open(d / "play.log", "a") as log:
            child[0] = subprocess.Popen([*cmd, "--suite", suite], cwd=games.REPO / "games", stdout=log, stderr=subprocess.STDOUT)
            child[0].wait()
        code, child[0] = child[0].returncode, None
        now = len(games.valid(d / "games.jsonl"))
        say(f"{suite}: exit {code}, {now} valid games, {games.hours_used():.2f} hours used in all")
        if code == 0:
            return
        if code == 3:
            halt(f"a Sheik or Zelda transformed in {d}")
        fails = 0 if now > before else fails + 1
        if fails >= 10:
            halt(f"{suite} failed 10 times in a row without finishing a game; see {d}/play.log")
        time.sleep(min(30 * 2 ** fails, 600) if code != 5 else 5)


def main():
    signal.signal(signal.SIGTERM, stop)
    if HALT.exists():
        print("halted earlier:", HALT.read_text())
        sys.exit(3)
    if DONE.exists():
        return
    say("pipeline started, pid", os.getpid())
    play("E")
    end = RUNS / "mot_E/finished"
    if not end.exists():
        end.touch()
    while not SECOND.exists():
        if time.time() - end.stat().st_mtime > 7200:
            games.write_json(SECOND, dict(suite="E2", why="no decision within two hours of the end of E"))
        time.sleep(30)
    second = json.loads(SECOND.read_text())["suite"]
    say("second set:", second)
    play(second)
    DONE.write_text(time.strftime("%F %T"))
    say("done")


if __name__ == "__main__":
    main()
