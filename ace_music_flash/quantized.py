"""Row-wise INT8 layers for Qwen3-ASR on smaller cards."""

import torch
import torch.nn.functional as F

LEVELS = 127


def pack(weight):
    """One matrix as INT8 rows, and the scale each row was divided by.

    Symmetric and per row: a row whose largest magnitude is far from the
    matrix's own loses nothing to its neighbours. Measured on all 392 matrices
    of the released checkpoint, this reconstructs them to a cosine of 0.99990
    or better, 0.99996 on average, for about one percent of relative error --
    which is what INT8 costs at this width however the scales are arranged, and
    is why the setting that turns it on says the song changes.
    """
    values = weight.detach().float()
    scales = values.abs().amax(dim=1).clamp(min=1e-12) / LEVELS
    rows = torch.round(values / scales[:, None]).clamp_(-LEVELS, LEVELS)
    return rows.to(torch.int8), scales.to(weight.dtype)


class Packed(torch.nn.Module):
    """One linear layer as INT8 rows, unpacked for a single multiply.

    A LoRA is held beside the rows rather than folded into them: 'lora_down'
    (rank x in) and 'lora_up' (out x rank, strengths and scales multiplied in),
    every adapter of the run stacked along the rank. Folding would put the
    difference through the INT8 round trip, and a gentle adapter moves a weight
    by less than one step of a row -- measured on 2026-09-19, jpop-t4 moves the
    matrices it touches by 0.43 percent, while a step of INT8 is a percent or
    more. Beside the rows the product is taken in the model's dtype, and costs
    two thin multiplies per layer. Both are buffers, so they travel with the
    half like the rows do, and the CUDA graph captures them like any other work.
    """

    def __init__(self, linear, card=None):
        super().__init__()
        weight = linear.weight.detach()
        home = weight.device
        rows, scales = pack(weight if card is None else weight.to(card))
        self.register_buffer("rows", rows.to(home))
        self.register_buffer("scales", scales.to(home))
        bias = getattr(linear, "bias", None)
        self.register_buffer("bias", None if bias is None else bias.detach().to(home))
        self.register_buffer("lora_down", None)
        self.register_buffer("lora_up", None)
        self.out_features, self.in_features = int(weight.shape[0]), int(weight.shape[1])

    def adapt(self, down=None, up=None) -> None:
        """Hold a stacked low-rank adapter beside the rows, or none when both are None."""
        self.lora_down = down
        self.lora_up = up

    def forward(self, hidden):
        if torch.is_autocast_enabled():
            answer = F.linear(hidden, self._scaled_half())
        else:
            answer = F.linear(hidden, self.rows.to(hidden.dtype)) * self.scales
        if self.lora_down is not None:
            answer = answer + F.linear(F.linear(hidden, self.lora_down), self.lora_up)
        return answer if self.bias is None else answer + self.bias

    def _scaled_half(self):
        """The matrix for a multiply under float16 autocast: each row's scale in the weight, not in the answer.

        Autocast is on only for the acoustic stage on a card older than Ampere;
        see ``runtime.fused_attention``. There the usual order overflows: before
        its scale an answer is 127 over its row's largest weight times the true
        one, hundreds of times, and the true ones reach about 17,500 in this
        model, past float16's 65,504. Found on 2026-10-07 with that stage forced
        to float16 on a 5090: every low_vram song came out non-finite. The
        matrix is put together in float32 and then cast, which is what autocast
        does to a bfloat16 weight, at the price of writing it once more.
        """
        return (self.rows.float() * self.scales.float()[:, None]).to(torch.float16)

    def extra_repr(self):
        return "in_features={}, out_features={}, int8".format(
            self.in_features, self.out_features)
