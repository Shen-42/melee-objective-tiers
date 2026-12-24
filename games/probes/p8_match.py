"""Agent on port 1 against the level 9 CPU on port 2, with no Sheik/Zelda transformation.

Used for the transform test and the self-destruct fixes. If either player's character ever changes, the
game is marked invalid and the whole run stops. Resumes from games.jsonl if restarted with the same label.
"""
import argparse
import atexit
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

import common

STAGES = list(common.STAGES.values())
AGENTS = {  # name: (temperature, temperature while offstage, clock block)
    "t1.0": (1.0, None, 1), "t0.8": (0.8, None, 2), "t0.6": (0.6, None, 3), "t1.0_off0.5": (1.0, 0.5, 4),
}


def fix_row(row):
    """Send the shallow diagonals the model means. Melee shrinks sticks past radius 80 and then zeroes any
    axis under 23 of 80, so the model's (76.6, 23.2) and (39.6, 16.4) were both arriving as flat."""
    x, y = round((row.main_x - .5) * 160), round((row.main_y - .5) * 160)
    small, big = sorted((abs(x), abs(y)))
    if not 12 <= small <= 23:  # under 12, flat is the nearest position the game allows
        return row
    big = min(big, 76)
    a, b = (small, big) if abs(x) < abs(y) else (big, small)
    a, b = (max(a, 23), max(b, 23))
    return type(row)(**{**{f: getattr(row, f) for f in row.__dataclass_fields__},
                        "main_x": .5 + (a if x > 0 else -a) / 160, "main_y": .5 + (b if y > 0 else -b) / 160})


def make_backend(melee, cfg, char, cpu_char, block=True):
    from melee_rl.env.dolphin import LibmeleeBackend
    from p7_delay import pin_clock, setup_sheik
    import no_transform
    be = LibmeleeBackend(melee)
    be.prepare(cfg)
    pin_clock(be)
    if "Sheik" in (char, cpu_char):
        if "Zelda" in (char, cpu_char):
            raise ValueError("the Sheik code turns every Zelda pick into Sheik")
        setup_sheik(be, melee, only={p for p, c in ((1, char), (2, cpu_char)) if c == "Sheik"})
    if block:
        no_transform.install(be)
    return be


def worker(conn, outdir, port):
    import logging
    logging.basicConfig(level=logging.ERROR)
    import torch
    torch.set_num_threads(1)
    from melee_rl.env.dolphin import DolphinEnvConfig, _DolphinInstance
    from melee_rl.env.libmelee_frames import FrameBatch, import_melee
    from melee_rl.slp import summarize_replay
    from policy import pack_leaves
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
        gid, attempt, clock, char, cpu_char, stage, rep = job
        want = {1: common.CHARACTERS[char], 2: common.CHARACTERS[cpu_char]}
        inst, t0 = None, time.time()
        rdir = os.path.join(outdir, f"game{gid:04d}_{attempt}")
        base = dict(game=gid, attempt=attempt, char=char, cpu_char=cpu_char, stage=stage, rep=rep, clock=clock)
        shutil.rmtree(rdir, ignore_errors=True)  # partial replay of a game cut off before it was recorded
        try:
            cfg = DolphinEnvConfig(
                num_envs=1, players=("policy", "cpu"), dolphin_path=str(common.DOLPHIN), iso_path=common.ISO,
                characters=(want[1], want[2]), costumes=(0, 1), stage=stage, slippi_port=port, infinite_time=False,
                instant_match_restart=False, save_replays=True, replay_dir=rdir, rtc_values=(clock,))
            inst = _DolphinInstance(0, cfg, make_backend(melee, cfg, char, cpu_char), melee, 9)
            gs = inst.launch()
            batch, sent, first, last, gaps, frames, echo, checked, offstage = FrameBatch(1), None, True, None, 0, 0, 0, 0, 0
            seen, changed = {1: collections.Counter(), 2: collections.Counter()}, None
            while gs.menu_state in in_game and not (last is not None and gs.frame <= last):  # <=: a second match
                gaps += last is not None and gs.frame != last + 1
                last, frames = gs.frame, frames + 1
                for p in (1, 2):
                    c = gs.players[p].character.value
                    seen[p][c] += 1
                    if c != want[p] and changed is None:
                        changed = dict(port=p, frame=gs.frame, became=c)
                if changed:
                    break
                if sent and frames > 200:
                    x, y = gs.players[1].controller_state.main_stick
                    checked += 1
                    echo += abs(x - sent[0]) < .02 and abs(y - sent[1]) < .02
                batch.clear()
                inst.converter.write(batch, 0, gs)
                p, off = pack_leaves(batch.leaves), bool(gs.players[1].off_stage)
                offstage += off
                conn.send(("frame", first, off, p["float"], p["int"], p["bool"]))
                first = False
                row = conn.recv()
                if row is None:
                    raise KeyboardInterrupt
                sent = (row.main_x, row.main_y)
                inst.send({0: row})
                gs = inst.console.step()
                if gs is None:
                    raise RuntimeError("emulator stopped answering for 30 s")
            for _ in range(20):
                inst._pump()
            inst.stop()
            slp = sorted(os.path.join(d, f) for d, _, fs in os.walk(rdir) for f in fs)[0]
            s, dd = summarize_replay(slp), deaths(slp)
            me, cpu = s.players
            conn.send(("end", dict(
                base, seed=s.seed, winner=s.winner, end=s.end_method_name, frames=frames, frame_gaps=int(gaps),
                replay_frames=s.frames, replay_chars=[x.character for x in s.start.players],
                cpu_levels=[x.cpu_level for x in s.start.players], replay_stage=s.start.stage,
                stocks=[me.stocks_end, cpu.stocks_end], dealt=round(me.damage_dealt, 1), taken=round(me.damage_taken, 1),
                deaths=[sum(d["port"] == p for d in dd) for p in (1, 2)],
                sds=[sum(d["port"] == p and d["last_hit_by"] != 2 - p for d in dd) for p in (1, 2)],
                character_frames={p: dict(c) for p, c in seen.items()}, character_changed=changed, offstage_frames=offstage,
                echo=round(echo / max(checked, 1), 4), death_list=dd, wall_s=round(time.time() - t0, 1), slp=slp)))
        except (KeyboardInterrupt, EOFError, BrokenPipeError):
            if inst:
                inst.stop()
            return
        except Exception as e:
            if inst:
                inst.stop()
            conn.send(("end", dict(base, error=f"{type(e).__name__}: {e}"[:500])))


def make_agent(name, batch, seed):
    from policy import BatchedPolicy
    pol = BatchedPolicy(common.LOCAL / "models/Faynt-10M-Expert/checkpoint.pt", batch, seed=seed, temperature=AGENTS[name][0])
    pol.offstage_temperature = AGENTS[name][1]
    return pol, lambda reset: [fix_row(r) for r in pol.step(reset)]


def problems(r):
    if "error" in r:
        return [r["error"]]
    bad = []
    if r["character_changed"]:
        bad.append(f"CHARACTER CHANGED {r['character_changed']}")
    if r["frame_gaps"] or r["frames"] != r["replay_frames"]:
        bad.append(f"frames missing: {r['frames']} played, {r['replay_frames']} in replay")
    if r["cpu_levels"][1] != 9 or r["end"] not in ("GAME!", "TIME!"):
        bad.append(f"cpu {r['cpu_levels']} end {r['end']}")
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--agent", required=True, choices=AGENTS)
    ap.add_argument("--label", required=True)
    ap.add_argument("--chars", default="Fox,Marth,Sheik,Jigglypuff", help="agent:cpu pairs or single names for mirrors")
    ap.add_argument("--reps", type=int, default=20)
    ap.add_argument("--emulators", type=int, default=8)
    ap.add_argument("--port", type=int, default=53000)
    ap.add_argument("--seconds", type=float, default=1e9)
    ap.add_argument("--clock-block", type=int, default=0, help="overrides the agent's own block of clock values")
    a = ap.parse_args()
    out = common.RUNS / a.label
    (out / "replays").mkdir(parents=True, exist_ok=True)
    log_path = out / "games.jsonl"
    old = [json.loads(l) for l in open(log_path)] if log_path.exists() else []
    if any(r.get("character_changed") for r in old):
        sys.exit("this run already saw a character change; it must not be continued")
    valid, seeds = {r["game"] for r in old if r.get("valid")}, {r["seed"] for r in old if "seed" in r}
    tries = collections.Counter(r["game"] for r in old)
    pairs, rng, plan = [(*c.split(":"), c)[:2] for c in a.chars.split(",")], random.Random(8), []
    for rep in range(a.reps):
        block = [(c, d, STAGES[rep % 6], rep) for c, d in pairs]
        rng.shuffle(block)
        plan += block
    todo = collections.deque((g, *j) for g, j in enumerate(plan) if g not in valid)
    if not todo:
        print("nothing left to run")
        return
    clock0 = 1_100_000_000 + (a.clock_block or AGENTS[a.agent][2]) * 10_000_000
    n, ctx = min(a.emulators, len(todo)), mp.get_context("forkserver")
    ctx.set_forkserver_preload(["common", "torch", "melee", "melee_rl.env.dolphin", "policy", "slp_deaths"])
    conns, procs = [], []
    for i in range(n):
        here, there = ctx.Pipe()
        procs.append(ctx.Process(target=worker, args=(there, str(out), a.port + 100 * i)))
        procs[-1].start()
        there.close()
        conns.append(here)
    import torch
    torch.set_num_threads(2)
    sampling_seed = random.SystemRandom().randrange(2**31)
    buf, step = make_agent(a.agent, n, sampling_seed)
    step(np.ones(n, bool))
    log = open(log_path, "a")
    live, busy, job, frames, done, bad_row, why = set(), set(), {}, 0, 0, 0, "schedule complete"
    t0 = tick = time.time()
    min_free = common.mem_available_gb()

    def shut_down():
        for c in conns:
            c.close()
        for p in procs:
            p.join(20)
            if p.is_alive():
                p.terminate()

    atexit.register(shut_down)
    signal.signal(signal.SIGTERM, lambda *_: sys.exit("stopped by SIGTERM"))

    def give(i):
        if todo:
            job[i] = j = todo.popleft()
            k = tries[j[0]]
            tries[j[0]] += 1
            conns[i].send((j[0], k, clock0 + 7919 * (j[0] + 1000 * k), *j[1:]))
            busy.add(i)

    for i in range(n):
        give(i)
    stop = False
    while busy and not stop:
        if time.time() - tick > 5:
            tick, free = time.time(), common.mem_available_gb()
            min_free = min(min_free, free)
            if free < 1.5:
                why = "free RAM below 1.5 GB"
                break
        if time.time() - t0 > a.seconds:
            why = "time limit"
            break
        got, reset, pending = set(), np.ones(n, bool), set(live)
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
                    live.add(i), got.add(i)
                    buf.offstage[i] = m[2]
                    for k, v in zip(("float", "int", "bool"), m[3:]):
                        buf.np[k][:, i] = v
                    reset[i] = m[1]
                    continue
                live.discard(i), busy.discard(i)
                r = dict(m[1], agent=a.agent, sampling_seed=sampling_seed)
                r["problems"] = problems(r) + (["seed already used"] if r.get("seed", -1) in seeds else [])
                r["valid"] = not r["problems"]
                if "seed" in r:
                    seeds.add(r["seed"])
                log.write(json.dumps(r) + "\n"), log.flush(), os.fsync(log.fileno())
                if r.get("character_changed"):
                    why, stop = "A CHARACTER CHANGED: run stopped", True
                    print("INVALID", r["game"], r["problems"], r["slp"], flush=True)
                    continue
                if r["valid"]:
                    done, bad_row = done + 1, 0
                    if done % 20 == 0:
                        print(f"{done} done, {(time.time() - t0) / 60:.1f} min, {len(todo)} waiting", flush=True)
                else:
                    bad_row += 1
                    print("INVALID", r["game"], r["problems"], flush=True)
                    if bad_row >= 6:
                        raise RuntimeError("6 invalid games in a row")
                    if tries[r["game"]] < 4:
                        todo.append(job[i])
                give(i)
        if got:
            rows = step(reset)
            for i in got:
                conns[i].send(rows[i])
            frames += len(got)
    wall = time.time() - t0
    print(json.dumps(dict(agent=a.agent, stopped=why, emulators=n, wall_min=round(wall / 60, 2), games=done,
                          frames_per_s=round(frames / wall), min_free_gb=round(min_free, 2))), flush=True)
    sys.exit(3 if stop else 0)


if __name__ == "__main__":
    main()
