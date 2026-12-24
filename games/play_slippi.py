"""Set S: slippi-ai's `gm` against itself, on the same runner as play.py.

The agent sees a frame and its input takes effect 21 frames later, as in training. Runs in its own environment
($MELEE_LOCAL/venv-mot-jax), never beside Faynt.
"""
import hashlib
import json
import os

os.environ.setdefault("XLA_PYTHON_CLIENT_PREALLOCATE", "false")
import numpy as np  # noqa: E402

import common  # noqa: E402
import play  # noqa: E402

MODEL = common.LOCAL / "models/slippi-ai/gm"
SHA256 = "14d5144555fcb9d8767d1abec19e63d599f07308cbac4df1ff32fda9849480bc"


class SlippiModels:
    """Rows: port 1's view of every emulator, then port 2's. One batch step serves all of them."""

    def __init__(self, names, both_ports, n, seed):
        import slippi_view as view
        from melee_rl.env.dolphin import ControllerRow, neutral_row
        from slippi_ai import eval_lib, saving
        assert both_ports and hashlib.sha256(MODEL.read_bytes()).hexdigest() == SHA256
        state = saving.load_state_from_disk(str(MODEL))
        self.n, self.view, self.Row, self.neutral = n, view, ControllerRow, neutral_row()
        self.agent = eval_lib.build_delayed_agent(
            state, console_delay=0, batch_size=2 * n, sample_temperature=1.0, batch_steps=4,
            jax=dict(seed=seed % 2**31, pack_args=True, dtype="float16"))
        self.agent.warmup()
        self.delay = self.agent.delay
        self.swap = view.swap_index()
        size = [sum(k == i for k, _ in view.KIND) for i in range(3)]
        self.rows = [np.zeros((s, 2 * n), t) for s, t in zip(size, view.KINDS)]
        self.reset = np.ones(2 * n, bool)
        self.age = np.zeros(2 * n, int)  # frames since this row's game began
        print(json.dumps(dict(agent=str(MODEL.name), delay=self.delay, rating=self.agent.rating, sha256=SHA256[:12])), flush=True)

    def put(self, i, first, arrays, job):
        for port, m in zip((1, 2), job["models"]):
            if m == "cpu":
                continue
            row = i + (self.n if port == 2 else 0)
            for a, v, s in zip(self.rows, arrays, self.swap):
                a[:, row] = v if port == 1 else v[s]
            self.reset[row] = first
            self.age[row] = 0 if first else self.age[row] + 1

    def step(self, job):
        import jax
        out = jax.device_get(self.agent.step(self.view.unpack(self.rows), self.reset.copy()).controller_state)
        c = self.agent.decode_controller(out)
        self.reset[:] = True
        b = [np.asarray(x) for x in c.buttons]
        mx, my, cx, cy, sh = (np.asarray(x, float) for x in (c.main_stick.x, c.main_stick.y, c.c_stick.x, c.c_stick.y, c.shoulder))
        res = {}
        for i, j in job.items():
            res[i] = {}
            for port, m in zip((1, 2), j["models"]):
                if m == "cpu":
                    continue
                k = i + (self.n if port == 2 else 0)
                # Inputs chosen for the game before this one are still in the queue: send nothing instead.
                res[i][port] = self.neutral if self.age[k] < self.delay else self.Row(
                    main_x=float(mx[k]), main_y=float(my[k]), c_x=float(cx[k]), c_y=float(cy[k]), shoulder=float(sh[k]),
                    buttons=tuple(bool(x[k]) for x in b))
        return res


if __name__ == "__main__":
    play.main(suites=("S", "smokeS", "gate"), make_models=SlippiModels, view="slippi", preload="slippi_view")
