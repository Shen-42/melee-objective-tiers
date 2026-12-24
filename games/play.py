"""Adapted from the first project's tiers/play.py.

Play one suite of games on several emulators, with the models batched on the GPU. Safe to kill and rerun.

Every finished game is one line in games.jsonl. Rerunning plays only the games with no valid line yet.
Exit codes: 0 all played, 3 a Sheik or Zelda transformed (never continue), anything else: run it again.
"""
import argparse
import collections
import json
import multiprocessing as mp
import os
import random
import shutil
import signal
import sys
import time
from multiprocessing.connection import wait

import numpy as np

import schedule as games
import common
from p8_match import fix_row

MIN_FREE_GB, RESUME_GB = 1.5, 2.5  # stop starting games below the first, start again above the second
WORKER_GAMES = 40  # a worker process is replaced after this many games
MAIN_RSS_GB = 4.0  # the whole player restarts above this
MAX_TRIES = 8


def make_backend(melee, cfg, chars, cpu):
    from melee_rl.env.dolphin import LibmeleeBackend
    from p7_delay import pin_clock, setup_sheik
    import no_transform
    be = LibmeleeBackend(melee)
    be.prepare(cfg)
    pin_clock(be)
    if cpu and "Sheik" in chars:  # a CPU cannot hold A at the start; an agent's controller can
        assert "Zelda" not in chars
        setup_sheik(be, melee, only={p for p, c in zip((1, 2), chars) if c == "Sheik"})
    no_transform.install(be)
    return be


def worker(conn, outdir, port, view="faynt"):
    import logging
    logging.basicConfig(level=logging.ERROR)
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    import torch
    torch.set_num_threads(1)
    from melee_rl.env.dolphin import DolphinEnvConfig, _DolphinInstance
    from melee_rl.env.libmelee_frames import FrameBatch, import_melee
    from melee_rl.slp import summarize_replay
    if view == "faynt":
        from policy import pack_leaves
    else:
        import slippi_view
    from slp_deaths import deaths
    melee = import_melee()
    in_game = (melee.Menu.IN_GAME, melee.Menu.SUDDEN_DEATH)
    while True:
        try:
            job = conn.recv()
        except EOFError:
            return
        if job is None:
            return
        cpu = job["models"][1] == "cpu"
        want = {p: common.CHARACTERS[c] for p, c in zip((1, 2), job["chars"])}
        agents = (1,) if cpu else (1, 2)
        inst, t0 = None, time.time()
        rdir = os.path.join(outdir, "replays", f"game{job['game']:05d}_{job['attempt']}")
        shutil.rmtree(rdir, ignore_errors=True)  # partial replay of a game cut off before it was recorded
        try:
            cfg = DolphinEnvConfig(
                num_envs=1, players=("policy", "cpu" if cpu else "policy"), dolphin_path=str(common.DOLPHIN),
                iso_path=common.ISO, characters=(want[1], want[2]), costumes=(0, 1), stage=job["stage"], slippi_port=port,
                infinite_time=False, instant_match_restart=False, save_replays=True, replay_dir=rdir,
                rtc_values=(job["clock"],))
            inst = _DolphinInstance(0, cfg, make_backend(melee, cfg, job["chars"], cpu), melee, 9)
            gs = inst.launch()
            boot = time.time() - t0
            batch, sent, first, last, gaps, frames, echo, checked = FrameBatch(1), None, True, None, 0, 0, 0, 0
            changed = None
            parser = None if view == "faynt" else slippi_view.Parser(ports=(1, 2))
            while gs.menu_state in in_game and not (last is not None and gs.frame <= last):  # <=: a second match
                gaps += last is not None and gs.frame != last + 1
                last, frames = gs.frame, frames + 1
                for p in (1, 2):
                    c = gs.players[p].character.value
                    if c != want[p]:
                        changed = dict(port=p, frame=gs.frame, became=c)
                if changed:
                    break
                if sent and frames > 200:
                    for p, row in sent.items():
                        x, y = gs.players[p].controller_state.main_stick
                        checked += 1
                        echo += abs(x - row.main_x) < .02 and abs(y - row.main_y) < .02
                if parser:
                    q = slippi_view.pack(parser.get_game(gs))
                else:
                    batch.clear()
                    inst.converter.write(batch, 0, gs)
                    q = pack_leaves(batch.leaves)
                conn.send(("frame", first, q["float"], q["int"], q["bool"]))
                first = False
                sent = conn.recv()  # port -> controller row, or None to stop
                if sent is None:
                    raise KeyboardInterrupt
                inst.send({p - 1: row for p, row in sent.items()})
                gs = inst.console.step()
                if gs is None:
                    raise RuntimeError("emulator stopped answering for 30 s")
            for _ in range(20):
                inst._pump()
            inst.stop()
            slp = sorted(os.path.join(d, f) for d, _, fs in os.walk(rdir) for f in fs)[0]
            s, dd = summarize_replay(slp), deaths(slp)
            conn.send(("end", dict(
                job, seed=s.seed, winner=s.winner, end=s.end_method_name, frames=frames, frame_gaps=int(gaps),
                replay_frames=s.frames, replay_chars=[x.character for x in s.start.players], replay_stage=s.start.stage,
                cpu_levels=[x.cpu_level for x in s.start.players], stocks=[x.stocks_end for x in s.players],
                percent=[round(x.percent_end, 1) for x in s.players], dealt=[round(x.damage_dealt, 1) for x in s.players],
                deaths=[sum(d["port"] == p for d in dd) for p in (1, 2)],
                sds=[sum(d["port"] == p and d["last_hit_by"] != 2 - p for d in dd) for p in (1, 2)],
                character_changed=changed, echo=round(echo / max(checked, 1), 4), boot_s=round(boot, 1),
                wall_s=round(time.time() - t0, 1), slp=slp)))
        except (KeyboardInterrupt, EOFError, BrokenPipeError):
            if inst:
                inst.stop()
            return
        except Exception as e:
            if inst:
                inst.stop()
            conn.send(("end", dict(job, error=f"{type(e).__name__}: {e}"[:500])))


def problems(r):
    """Technical faults only. The result of a game plays no part in whether it counts."""
    if "error" in r:
        return [r["error"]]
    bad = []
    if r["character_changed"]:
        bad.append(f"CHARACTER CHANGED {r['character_changed']}")
    if r["frame_gaps"] or r["frames"] != r["replay_frames"]:
        bad.append(f"frames missing: {r['frames']} played, {r['replay_frames']} in replay")
    if r["cpu_levels"] != [0, 9 if r["models"][1] == "cpu" else 0]:
        bad.append(f"cpu levels {r['cpu_levels']}")
    if r["end"] not in ("GAME!", "TIME!"):
        bad.append(f"ended by {r['end']}")
    if r["echo"] < .9:
        bad.append(f"inputs arrived on only {r['echo']:.0%} of frames")
    return bad


class Models:
    """Row layout: one model on both ports uses 2n rows (port 1 views, then port 2 views). Otherwise each
    model has n rows, one per emulator, holding the view of the port that it plays there."""

    def __init__(self, names, both_ports, n, seed):
        from policy import BatchedPolicy, swap_index
        self.n, self.both, self.swap = n, both_ports, swap_index()
        self.pol = {m: BatchedPolicy(common.LOCAL / "models" / m / "checkpoint.pt", 2 * n if both_ports else n, seed=seed + i)
                    for i, m in enumerate(names)}
        self.reset = {m: np.ones(p.batch, bool) for m, p in self.pol.items()}
        for m, p in self.pol.items():
            p.step(self.reset[m])

    def put(self, i, first, arrays, job):
        for port, m in zip((1, 2), job["models"]):
            if m == "cpu":
                continue
            row = i + (self.n if self.both and port == 2 else 0)
            for k, v in zip(("float", "int", "bool"), arrays):
                self.pol[m].np[k][:, row] = v if port == 1 else v[self.swap[k]]
            self.reset[m][row] = first

    def step(self, job):  # job: emulator -> job, for the emulators waiting for inputs
        out = {i: {} for i in job}
        for m, p in self.pol.items():
            rows = p.step(self.reset[m])
            self.reset[m][:] = True
            for i, j in job.items():
                for port, mm in zip((1, 2), j["models"]):
                    if mm == m:
                        out[i][port] = fix_row(rows[i + (self.n if self.both and port == 2 else 0)])
        return out


def rss_gb():
    return next(int(x.split()[1]) for x in open("/proc/self/status") if x.startswith("VmRSS")) / 1e6


def main(suites=("E", "E2", "smoke"), make_models=None, view="faynt", preload="policy"):
    make_models = make_models or Models
    ap = argparse.ArgumentParser()
    ap.add_argument("--suite", required=True, choices=suites)
    ap.add_argument("--emulators", type=int, default=games.EMULATORS)
    ap.add_argument("--port", type=int, default=56000)
    a = ap.parse_args()
    out = games.folder(a.suite)
    (out / "replays").mkdir(parents=True, exist_ok=True)
    log_path, main_run = out / "games.jsonl", a.suite in games.SETS
    old = games.load(log_path)
    if any(r.get("character_changed") for r in old):
        print("a character transformed in this run; it must not be continued")
        sys.exit(3)
    tries = collections.Counter(r["game"] for r in old)
    done, seeds = {r["game"] for r in old if r["valid"]}, {r["seed"] for r in old if "seed" in r}
    state = games.read_state(out)
    plan = [j for j in games.jobs(a.suite) if j["game"] not in done]
    if state["last_round"] is not None:
        plan = [j for j in plan if j["round"] <= state["last_round"]]
    todo = collections.deque(j for j in plan if tries[j["game"]] < MAX_TRIES)
    if len(todo) < len(plan):
        print(f"{len(plan) - len(todo)} games failed {MAX_TRIES} times and are left out", flush=True)
    if not todo:
        print("nothing left to play")
        return
    left = collections.Counter(j["round"] for j in todo)  # unfinished games per round
    n = min(a.emulators, len(todo))
    ctx = mp.get_context("forkserver")
    ctx.set_forkserver_preload(["schedule", "common", "torch", "melee", "melee_rl.env.dolphin", preload, "slp_deaths"])
    conns, procs, played = [None] * n, [None] * n, [0] * n

    def spawn(i):
        if conns[i] is not None:
            conns[i].close()
            procs[i].join(20)
            if procs[i].is_alive():
                procs[i].terminate()
        here, there = ctx.Pipe()
        procs[i] = ctx.Process(target=worker, args=(there, str(out), a.port + 100 * i, view))
        procs[i].start()
        there.close()
        conns[i], played[i] = here, 0

    for i in range(n):
        spawn(i)
    import torch
    torch.set_num_threads(2)
    sampling_seed = random.SystemRandom().randrange(2**31)
    names = sorted({m for j in games.jobs(a.suite) for m in j["models"]} - {"cpu"})
    models = make_models(names, True, n, sampling_seed)
    log = open(log_path, "a")
    live, busy, job = set(), set(), {}
    t0 = tick = time.time()
    active0, free, bad_row, code, stop, paused, drain, good = state["active_s"], common.mem_available_gb(), 0, 0, "", False, False, 0
    min_free = free
    print(json.dumps(dict(start=time.strftime("%F %T"), suite=a.suite, model=games.MODEL[a.suite], games_left=len(todo),
                          emulators=n, free_gb=round(free, 2), sampling_seed=sampling_seed)), flush=True)

    def close(*_):
        for c in conns:
            c.close()
        for p in procs:
            p.join(20)
            if p.is_alive():
                p.terminate()

    signal.signal(signal.SIGTERM, lambda *_: sys.exit("stopped by SIGTERM"))

    def save_state():
        state["active_s"] = active0 + time.time() - t0
        games.write_json(out / "state.json", state)

    def fits(r):
        """Before a new round starts: does it still fit in the hours allowed? Decided on time alone."""
        if not main_run or r == 0 or state["last_round"] is not None or left[r] < len(games.matchups(a.suite)):
            return True
        save_state()
        per_round = state["active_s"] / r
        if state["active_s"] + per_round <= (games.TOTAL_HOURS - games.hours_used(a.suite)) * 3600:
            return True
        state["last_round"] = r - 1
        save_state()
        print(f"round {r + 1} would pass {games.TOTAL_HOURS:g} hours in all: {r} rounds is the full run", flush=True)
        return False

    def give(i):
        if paused or drain or stop or not todo:
            return
        if not fits(todo[0]["round"]):
            todo.clear()
            return
        j = dict(todo.popleft())
        j["attempt"] = tries[j["game"]]
        tries[j["game"]] += 1
        j["clock"] = games.clock(a.suite, j["game"], j["attempt"])
        if played[i] >= WORKER_GAMES:
            spawn(i)
        played[i] += 1
        conns[i].send(j)
        job[i] = j
        busy.add(i)

    try:
        while (busy or todo) and not stop:
            if time.time() - tick > 10 or not busy:
                tick, free = time.time(), common.mem_available_gb()
                min_free = min(min_free, free)
                save_state()
                if free < MIN_FREE_GB and not paused:
                    paused = True
                    print(f"{time.strftime('%F %T')} paused: free RAM {free:.2f} GB", flush=True)
                elif paused and free > RESUME_GB:
                    paused = False
                    print(f"{time.strftime('%F %T')} resumed: free RAM {free:.2f} GB", flush=True)
                if rss_gb() > MAIN_RSS_GB:
                    drain = True
                if drain and not busy:
                    code, stop = 5, "restart to free memory"
                    break
                for i in set(range(n)) - busy:
                    give(i)
                if not busy:
                    time.sleep(1)
                    continue
            got, pending = {}, set(live)
            while pending or (not got and busy):
                ready = wait([conns[i] for i in (pending or busy)], timeout=120)
                if not ready:
                    raise RuntimeError("no emulator answered for 120 s")
                ids = {conns.index(c) for c in ready}
                if pending:
                    ids |= {i for i in busy - live if conns[i].poll(0)}
                for i in ids:
                    m = conns[i].recv()
                    pending.discard(i)
                    if m[0] == "frame":
                        live.add(i)
                        got[i] = job[i]
                        models.put(i, m[1], m[2:], job[i])
                        continue
                    live.discard(i), busy.discard(i)
                    r = dict(m[1], sampling_seed=sampling_seed, done_at=round(time.time()))
                    r["problems"] = problems(r) + (["seed already used"] if r.get("seed", -1) in seeds else [])
                    r["valid"] = not r["problems"]
                    if "seed" in r:
                        seeds.add(r["seed"])
                    if r["valid"] and main_run and r["round"] % 10:  # keep replays of rounds 1, 11 and 21
                        shutil.rmtree(out / "replays" / f"game{r['game']:05d}_{r['attempt']}", ignore_errors=True)
                        r["slp"] = None
                    log.write(json.dumps(r) + "\n"), log.flush(), os.fsync(log.fileno())
                    if r.get("character_changed"):
                        code, stop = 3, "A CHARACTER CHANGED"
                        print("STOP", r["game"], r["problems"], r["slp"], flush=True)
                        break
                    if r["valid"]:
                        good, bad_row = good + 1, 0
                        left[r["round"]] -= 1
                        if good % 20 == 0:
                            print(f"{time.strftime('%F %T')} {good} done, {good / (time.time() - t0) * 3600:.0f}/h, "
                                  f"{len(todo)} waiting, free {free:.1f} GB, player {rss_gb():.2f} GB", flush=True)
                    else:
                        bad_row += 1
                        print("INVALID", r["game"], r["problems"], flush=True)
                        if bad_row >= 6:
                            raise RuntimeError("6 invalid games in a row")
                        if tries[r["game"]] < MAX_TRIES:
                            todo.appendleft({k: r[k] for k in ("game", "round", "chars", "models", "stage")})
                    give(i)
                if stop:
                    break
            if got and not stop:
                for i, rows in models.step(got).items():
                    conns[i].send(rows)
    finally:
        save_state()
        close()
    wall = time.time() - t0
    print(json.dumps(dict(suite=a.suite, model=games.MODEL[a.suite], stopped=stop or "complete", emulators=n, games=good,
                          wall_min=round(wall / 60, 2), games_per_hour=round(good / wall * 3600, 1), min_free_gb=round(min_free, 2))), flush=True)
    sys.stdout.flush()
    os._exit(code)


if __name__ == "__main__":
    main()
