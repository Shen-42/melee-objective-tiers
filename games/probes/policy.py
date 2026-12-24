"""One Faynt model on one device, batched over every player of every emulator."""
import numpy as np
import torch

import common  # noqa: F401  (sets sys.path)
from controller_codec import ControllerLabels
from melee_rl.checkpoint import load_policy
from melee_rl.env.dolphin import controller_rows
from melee_rl.packed import FrameLayout, FramePacker
from melee_rl import graph_step

LAYOUT = FrameLayout()
KINDS = ("float", "int", "bool")
NP = {"float": np.float32, "int": np.int64, "bool": np.bool_}


def pack_leaves(leaves):
    """FrameBatch(1) leaves -> one flat array per dtype, in LAYOUT order."""
    out = {k: np.empty(LAYOUT.rows[k], NP[k]) for k in KINDS}
    for leaf in LAYOUT.leaves:
        v = leaves[".".join(leaf.path)]
        out[leaf.kind][leaf.offset:leaf.offset + leaf.width] = v[0]
    return out


def swap_index():
    """Row order that turns player 1's view into player 2's."""
    pos = {l.path: l for l in LAYOUT.leaves}
    idx = {k: np.arange(LAYOUT.rows[k]) for k in KINDS}
    for l in LAYOUT.leaves:
        if l.path[0] in ("p0", "p1"):
            o = pos[({"p0": "p1", "p1": "p0"}[l.path[0]],) + l.path[1:]]
            idx[l.kind][l.offset:l.offset + l.width] = np.arange(o.offset, o.offset + o.width)
    return idx


_faynt_sample = graph_step._sample
ROW_TEMPS = [None]  # one temperature per batch row, or None for Faynt's own single value


def _sample(logits, temperature, generator):
    if ROW_TEMPS[0] is not None:
        logits, temperature = logits.float() / ROW_TEMPS[0].view(-1, *[1] * (logits.ndim - 1)), 1.0
    return _faynt_sample(logits, temperature, generator)


graph_step._sample = _sample


class BatchedPolicy:
    def __init__(self, checkpoint, batch, device="cuda", graph=True, seed=0, temperature=1.0):
        self.temperature = temperature
        self.offstage_temperature = None  # if set, replaces temperature for rows marked in self.offstage
        self.offstage = np.zeros(batch, bool)
        self.model = load_policy(checkpoint, device=device, gradient_checkpointing=False).eval()
        self.model.requires_grad_(False)
        self.model.fast_step = self.model.fast_encoder = True
        self.model.fast_attention = "lean"
        self.model.graph_step = graph and device == "cuda"
        self.batch, self.device = batch, device
        self.packer = FramePacker(batch, device)
        self.stage = LAYOUT.empty((batch,), "cpu", pin_memory=device == "cuda")
        self.np = {k: v.numpy() for k, v in self.stage.items()}
        for v in self.np.values():
            v[...] = 0
        self.cache = self.model.init_cache(batch)
        self.gen = torch.Generator(device=device).manual_seed(seed)
        z = torch.zeros(batch, dtype=torch.long, device=device)
        self.prev = ControllerLabels(buttons=z, main_stick=z.clone())
        self.codec = self.model.codec

    @torch.no_grad()
    def step(self, reset):
        """Read self.np, return one ControllerRow per batch row. `reset`: bool array."""
        for k, buf in self.packer.buffers.items():
            buf.copy_(self.stage[k], non_blocking=True)
        r = torch.as_tensor(reset, device=self.device)
        prev = ControllerLabels(buttons=self.prev.buttons.masked_fill(r, 0),
                                main_stick=self.prev.main_stick.masked_fill(r, 0))
        ROW_TEMPS[0] = None
        if self.offstage_temperature is not None:
            assert self.model.graph_step
            ROW_TEMPS[0] = torch.as_tensor(np.where(self.offstage, self.offstage_temperature, self.temperature),
                                           dtype=torch.float32, device=self.device)
        out = self.model.step_sample(self.packer.tree, prev, r, self.cache,
                                     temperature=self.temperature, generator=self.gen).labels
        self.prev = ControllerLabels(buttons=out.buttons.clone(), main_stick=out.main_stick.clone())
        both = torch.stack([self.prev.buttons, self.prev.main_stick]).cpu()  # waits for the GPU
        return controller_rows(self.codec.decode(ControllerLabels(both[0], both[1])), self.batch)
