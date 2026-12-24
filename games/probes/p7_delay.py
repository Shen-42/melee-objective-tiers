"""Extra Phase 0 probe: Faynt 10M with added input delay, against the level 9 CPU, same character.

Delay d: the input chosen from frame t takes effect on frame t+1+d. The model's "previous
controller" input is the one the game actually executed, as Faynt's model card asks.
Criteria are in p7_criteria.md, written before the run. Safe to stop and restart with the same label.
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

CHARS, DELAYS, REPS = ("Fox", "Marth", "Sheik", "Jigglypuff"), (0, 6, 12, 18), 30
STAGES = list(common.STAGES.values())
CLOCK0 = 1_000_000_000  # emulated console clock; each attempt gets its own value


def schedule():
    """30 blocks. Each block has all 16 cells in random order on one stage: 5 games per stage per cell."""
    rng, jobs = random.Random(7), []
    for rep in range(REPS):
        block = [(c, d, rep, STAGES[rep % 6]) for c in CHARS for d in DELAYS]
        rng.shuffle(block)
        jobs += block
    return jobs


SHEIK_CODE = "$Zelda is Permanently Sheik at CSS [Achilles]\n043F0CC8 12130200\n"


def pin_clock(backend):
    """Faynt's runtime writes CustomRTCEnable, but this Dolphin reads EnableCustomRTC, so its clock setting is
    ignored. Add the right key: the console clock then decides the game's seed."""
    from melee_rl.env.dolphin import console_config_dir
    make_console = backend.make_console

    def console(*args):
        c = make_console(*args)
        ini = os.path.join(console_config_dir(c), "Dolphin.ini")
        text = open(ini).read()
        if text.count("[Core]\n") != 1 or "customrtcvalue" not in text.lower():
            raise RuntimeError("Dolphin.ini is not laid out as expected")
        open(ini, "w").write(text.replace("[Core]\n", "[Core]\nEnableCustomRTC = True\n"))
        return c

    backend.make_console = console


def setup_sheik(backend, melee, only=(1, 2)):
    """A CPU cannot hold A to become Sheik. This published code makes the Zelda icon give Sheik, for both
    ports; it changes the character select screen only. The menu helper still aims at the Zelda icon."""
    make_console = backend.make_console

    def console(*args):
        c = make_console(*args)
        ini = os.path.join(c._get_dolphin_home_path(), "GameSettings", "GALE01r2.ini")
        text = open(ini).read()
        text = text.replace("[Gecko_Enabled]\n", "[Gecko_Enabled]\n$Zelda is Permanently Sheik at CSS\n", 1)
        text = text.replace("[Gecko]\n", "[Gecko]\n" + SHEIK_CODE, 1)
        open(ini, "w").write(text)
        return c

    class Helper(melee.MenuHelper):
        def menu_helper_simple(self, gamestate, controller, character_selected, **kw):
            if controller.port in only:
                character_selected = melee.Character.ZELDA  # with the code on, holding A would turn Sheik back
            if gamestate.menu_state is melee.Menu.CHARACTER_SELECT:
                for p in gamestate.players.values():
                    if p.character is melee.Character.SHEIK:
                        p.character = melee.Character.ZELDA
            return super().menu_helper_simple(gamestate, controller, character_selected=character_selected, **kw)

    backend.make_console, backend.make_menu_helper = console, Helper


def worker(conn, outdir, port):
    import logging
    logging.basicConfig(level=logging.ERROR)
    import torch
    torch.set_num_threads(1)
    from melee_rl.env.dolphin import DolphinEnvConfig, LibmeleeBackend, _DolphinInstance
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
        gid, attempt, char, delay, rep, stage = job
        cid, inst, t0 = common.CHARACTERS[char], None, time.time()
        rdir = os.path.join(outdir, f"game{gid:04d}_{attempt}")
        base = dict(game=gid, attempt=attempt, char=char, delay=delay, rep=rep, stage=stage)
        try:
            cfg = DolphinEnvConfig(
                num_envs=1, players=("policy", "cpu"), dolphin_path=str(common.DOLPHIN), iso_path=common.ISO,
                characters=(cid, cid), costumes=(0, 1), stage=stage, slippi_port=port, infinite_time=False,
                instant_match_restart=False, save_replays=True, replay_dir=rdir,
                rtc_values=(CLOCK0 + 86_413 * (gid + 1000 * attempt),))
            be = LibmeleeBackend(melee)
            be.prepare(cfg)
            pin_clock(be)
            if char == "Sheik":
                setup_sheik(be, melee)
            inst = _DolphinInstance(0, cfg, be, melee, 9)
            gs = inst.launch()
            batch, chosen, first, last, gaps, frames, other = FrameBatch(1), [], True, None, 0, 0, [0, 0]
            echo = {k: 0 for k in DELAYS}  # added delay -> frames where the game's stick equals that choice
            checked = 0
            while gs.menu_state in in_game:
                gaps += last is not None and gs.frame != last + 1
                last, frames = gs.frame, frames + 1
                other = [n + (gs.players[p].character.value != cid) for p, n in zip((1, 2), other)]
                if len(chosen) > max(DELAYS) and frames > 200:
                    x, y = gs.players[1].controller_state.main_stick
                    checked += 1
                    for k in DELAYS:
                        cx, cy = chosen[-1 - k]
                        echo[k] += abs(x - cx) < .02 and abs(y - cy) < .02
                batch.clear()
                inst.converter.write(batch, 0, gs)
                p = pack_leaves(batch.leaves)
                conn.send(("frame", first, p["float"], p["int"], p["bool"]))
                first = False
                got = conn.recv()
                if got is None:
                    raise KeyboardInterrupt
                row, pick = got
                chosen.append(pick)
                del chosen[:-24]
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
                other_form_frames=other, echo={k: round(v / max(checked, 1), 3) for k, v in echo.items()},
                death_list=dd, wall_s=round(time.time() - t0, 1), slp=slp)))
        except (KeyboardInterrupt, EOFError, BrokenPipeError):
            if inst:
                inst.stop()
            return
        except Exception as e:
            if inst:
                inst.stop()
            conn.send(("end", dict(base, error=f"{type(e).__name__}: {e}"[:500])))


def make_policy(batch, seed, prev_mode="executed"):
    import torch
    from policy import BatchedPolicy, ControllerLabels
    from melee_rl.env.dolphin import controller_rows

    class DelayedPolicy(BatchedPolicy):
        """BatchedPolicy with a queue of chosen inputs per row. Every live row steps every call."""
        RING = 32

        def __init__(self):
            super().__init__(common.LOCAL / "models/Faynt-10M-Expert/checkpoint.pt", batch, seed=seed)
            self.hist = torch.zeros(self.RING, 2, batch, dtype=torch.long, device=self.device)  # 0 = neutral
            self.t, self.cols = 0, torch.arange(batch, device=self.device)

        def at(self, lag):
            return self.hist[(self.t - lag) % self.RING, :, self.cols].T

        @torch.no_grad()
        def step(self, reset, delay):
            for k, buf in self.packer.buffers.items():
                buf.copy_(self.stage[k], non_blocking=True)
            r = torch.as_tensor(reset, device=self.device)
            d = torch.as_tensor(delay, device=self.device)
            self.hist[:, :, r] = 0
            prev = self.at(1 + d if prev_mode == "executed" else torch.ones_like(d))
            out = self.model.step_sample(self.packer.tree, ControllerLabels(prev[0].clone(), prev[1].clone()), r,
                                         self.cache, temperature=1.0, generator=self.gen).labels
            self.hist[self.t % self.RING] = torch.stack([out.buttons, out.main_stick])
            both = torch.stack([self.at(d), self.at(torch.zeros_like(d))]).cpu()
            self.t += 1
            dec = [controller_rows(self.codec.decode(ControllerLabels(b[0], b[1])), self.batch) for b in both]
            return dec[0], [(x.main_x, x.main_y) for x in dec[1]]

    return DelayedPolicy()


def problems(r):
    """Reasons a finished game cannot count. Empty list = valid."""
    if "error" in r:
        return [r["error"]]
    bad = []
    if r["frame_gaps"] or r["frames"] != r["replay_frames"]:
        bad.append("frames missing")
    if r["cpu_levels"][1] != 9 or r["end"] not in ("GAME!", "TIME!"):
        bad.append(f"cpu {r['cpu_levels']} end {r['end']}")
    if max(r["echo"], key=r["echo"].get) != r["delay"]:
        bad.append(f"measured delay differs: {r['echo']}")
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--emulators", type=int, default=8)
    ap.add_argument("--label", default="p7_delay")
    ap.add_argument("--games", type=int, default=10**9, help="only the first N of the schedule")
    ap.add_argument("--seconds", type=float, default=1e9, help="speed test: stop after this long")
    ap.add_argument("--delays", default="", help="keep only these delays, e.g. 6")
    ap.add_argument("--chars", default="", help="keep only these characters")
    ap.add_argument("--prev", default="executed", choices=("executed", "chosen"))
    a = ap.parse_args()
    out = common.RUNS / a.label
    (out / "replays").mkdir(parents=True, exist_ok=True)
    log_path = out / "games.jsonl"
    old = [json.loads(l) for l in open(log_path)] if log_path.exists() else []
    valid = {r["game"]: r for r in old if r.get("valid")}
    seeds = {r["seed"] for r in old if "seed" in r}
    tries = collections.Counter(r["game"] for r in old)
    keep = {int(x) for x in a.delays.split(",")} if a.delays else set(DELAYS)
    keep_c = a.chars.split(",") if a.chars else CHARS
    todo = collections.deque((g, *j) for g, j in enumerate(schedule()[:a.games])
                             if g not in valid and j[1] in keep and j[0] in keep_c)
    if not todo:
        print("nothing left to run")
        return
    print(f"{len(valid)} valid games on file, {len(todo)} to run", flush=True)
    n, ctx = a.emulators, mp.get_context("forkserver")
    ctx.set_forkserver_preload(["common", "torch", "melee", "melee_rl.env.dolphin", "policy", "slp_deaths"])
    conns, procs = [], []
    for i in range(n):
        here, there = ctx.Pipe()
        procs.append(ctx.Process(target=worker, args=(there, str(out), 53000 + 100 * i)))
        procs[-1].start()
        there.close()  # so a worker sees the end of the pipe if this process goes away
        conns.append(here)
    import torch
    torch.set_num_threads(2)
    sampling_seed = random.SystemRandom().randrange(2**31)
    pol = make_policy(n, sampling_seed, a.prev)
    delay = np.zeros(n, np.int64)
    pol.step(np.ones(n, bool), delay)
    log = open(log_path, "a")
    live, busy, job, frames, done, bad_row = set(), set(), {}, 0, 0, 0
    t0 = tick = time.time()
    min_free = common.mem_available_gb()

    def give(i):
        if todo:
            j = todo.popleft()
            tries[j[0]] += 1
            job[i], delay[i] = j, j[2]
            conns[i].send((j[0], tries[j[0]] - 1, *j[1:]))
            busy.add(i)

    for i in range(n):
        give(i)
    def shut_down():
        for c in conns:
            c.close()
        for p in procs:
            p.join(20)
            if p.is_alive():
                p.terminate()

    atexit.register(shut_down)
    signal.signal(signal.SIGTERM, lambda *_: sys.exit("stopped by SIGTERM"))
    why = "schedule complete"
    while busy:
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
                    for k, v in zip(("float", "int", "bool"), m[2:]):
                        pol.np[k][:, i] = v
                    reset[i] = m[1]
                    continue
                live.discard(i), busy.discard(i)
                r = dict(m[1], sampling_seed=sampling_seed, prev=a.prev)
                r["problems"] = problems(r) + (["seed already used"] if r.get("seed", -1) in seeds else [])
                r["valid"] = not r["problems"]
                if "seed" in r:
                    seeds.add(r["seed"])
                log.write(json.dumps(r) + "\n"), log.flush(), os.fsync(log.fileno())
                if r["valid"]:
                    done, bad_row = done + 1, 0
                    if r["rep"] == 0:  # the replay kept for each cell is fixed in advance: block 0
                        shutil.copy(r["slp"], out / "replays" / f"{r['char']}_delay{r['delay']:02d}.slp")
                    if done % 20 == 0:
                        print(f"{done} done, {(time.time() - t0) / 60:.1f} min, {len(todo)} waiting", flush=True)
                else:
                    bad_row += 1
                    print("INVALID", r["game"], r["problems"], flush=True)
                    if bad_row >= 8:
                        raise RuntimeError("8 invalid games in a row")
                    if tries[r["game"]] < 4:
                        todo.append(job[i])
                give(i)
        if got:
            rows, picks = pol.step(reset, delay)
            for i in got:
                conns[i].send((rows[i], picks[i]))
            frames += len(got)
    wall = time.time() - t0
    print(json.dumps(dict(stopped=why, emulators=n, wall_min=round(wall / 60, 2), games=done,
                          frames_per_s=round(frames / wall), min_free_gb=round(min_free, 2), prev=a.prev)), flush=True)


if __name__ == "__main__":
    main()
