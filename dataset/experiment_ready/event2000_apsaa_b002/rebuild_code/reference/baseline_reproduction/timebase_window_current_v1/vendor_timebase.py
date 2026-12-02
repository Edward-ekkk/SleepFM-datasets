"""A small TimeBase classifier for an observed respiratory target interval.

The temporal backbone follows the two linear segment-to-basis-to-segment maps
from TimeBase.  The forecasting head is replaced by a nonlinear channel mixer
and interval statistics.  There is no CNN, TCN, attention, or pretrained model.

Inputs must already use the training split's channel-wise preprocessing.  This
module deliberately does not perform per-window centering or variance scaling:
those operations would discard amplitude and absolute-level information.
"""

from __future__ import annotations

from typing import Any

import torch
from torch import Tensor, nn
from torch.nn import functional as F


class TimeBaseClassifier(nn.Module):
    """Classify the target interval within an offline context window.

    The default input is ``[batch, 3, 2560]`` (80 seconds at 32 Hz); the target
    interval is [40, 50) seconds.  TimeBase mixes the entire context, including
    samples after the target.  This is intentionally an offline classifier.

    ``use_raw_skip`` concatenates the uncompressed input with the reconstructed
    TimeBase features before channel mixing.  Disable it to measure what the
    compressed TimeBase branch contributes without this local bypass.

    ``orth_loss`` is unweighted.  Add ``orthogonal_weight * orth_loss`` exactly
    once in the trainer.  It follows the public implementation's *unsquared*
    off-diagonal Gram Frobenius norm, averaged over examples and channels.
    It is not a normalized correlation penalty or a reconstruction loss.
    """

    def __init__(
        self,
        input_channels: int = 3,
        seq_len: int = 2560,
        sampling_rate: float = 32.0,
        target_start_sec: float = 40.0,
        target_end_sec: float = 50.0,
        period_samples: int = 128,
        basis_num: int = 8,
        hidden_dim: int = 32,
        dropout: float = 0.1,
        orthogonal_weight: float = 0.0,
        individual: bool = False,
        use_raw_skip: bool = True,
        context_pool_bins: int = 8,
        target_pool_bins: int = 2,
    ) -> None:
        super().__init__()
        integer_options = {
            "input_channels": input_channels,
            "seq_len": seq_len,
            "period_samples": period_samples,
            "basis_num": basis_num,
            "hidden_dim": hidden_dim,
            "context_pool_bins": context_pool_bins,
            "target_pool_bins": target_pool_bins,
        }
        for name, value in integer_options.items():
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                raise ValueError(f"{name} must be a positive integer, got {value!r}")
        if not 0.0 < sampling_rate < float("inf"):
            raise ValueError("sampling_rate must be finite and positive")
        if not 0.0 <= target_start_sec < target_end_sec <= seq_len / sampling_rate:
            raise ValueError("target interval must lie inside the input window")
        if not 0.0 <= dropout < 1.0:
            raise ValueError("dropout must be in [0, 1)")
        if not 0.0 <= orthogonal_weight < float("inf"):
            raise ValueError("orthogonal_weight must be finite and nonnegative")
        if period_samples > seq_len:
            raise ValueError("period_samples cannot exceed seq_len")

        self.input_channels = input_channels
        self.seq_len = seq_len
        self.sampling_rate = float(sampling_rate)
        self.target_start_sec = float(target_start_sec)
        self.target_end_sec = float(target_end_sec)
        self.target_start = round(target_start_sec * sampling_rate)
        self.target_end = round(target_end_sec * sampling_rate)
        self.period_samples = period_samples
        self.basis_num = basis_num
        self.hidden_dim = hidden_dim
        self.dropout = float(dropout)
        self.orthogonal_weight = float(orthogonal_weight)
        self.individual = bool(individual)
        self.use_raw_skip = bool(use_raw_skip)
        self.context_pool_bins = context_pool_bins
        self.target_pool_bins = target_pool_bins
        self.segment_count = (seq_len + period_samples - 1) // period_samples
        self.pad_samples = self.segment_count * period_samples - seq_len
        if self.target_end <= self.target_start:
            raise ValueError("target interval must contain at least one sample")
        if context_pool_bins > seq_len:
            raise ValueError("context_pool_bins cannot exceed seq_len")
        if target_pool_bins > self.target_end - self.target_start:
            raise ValueError("target_pool_bins cannot exceed target sample count")
        if basis_num > min(self.segment_count, period_samples):
            raise ValueError(
                "basis_num cannot exceed min(segment_count, period_samples); "
                "use a genuinely low-rank configuration"
            )

        if self.individual:
            self.ts2basis = nn.ModuleList(
                nn.Linear(self.segment_count, basis_num)
                for _ in range(input_channels)
            )
            self.basis2ts = nn.ModuleList(
                nn.Linear(basis_num, self.segment_count)
                for _ in range(input_channels)
            )
        else:
            self.ts2basis = nn.Linear(self.segment_count, basis_num)
            self.basis2ts = nn.Linear(basis_num, self.segment_count)

        mixer_channels = input_channels * (2 if self.use_raw_skip else 1)
        self.channel_mixer = nn.Sequential(
            nn.Linear(mixer_channels, hidden_dim),
            nn.GELU(),
        )
        # Mean AND standard deviation retain levels and oscillation amplitude.
        # Coarse bins reduce dependence on the exact respiratory phase while
        # preserving where amplitude changes occur in the context and target.
        summary_dim = 2 * hidden_dim * (context_pool_bins + target_pool_bins)
        self.classifier = nn.Sequential(
            nn.Dropout(dropout),
            nn.Linear(summary_dim, hidden_dim),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, 2),
        )
        self.reset_parameters()

    def reset_parameters(self) -> None:
        for module in self.modules():
            if isinstance(module, nn.Linear):
                nn.init.xavier_uniform_(module.weight)
                nn.init.zeros_(module.bias)

    @staticmethod
    def _interval_summary(features: Tensor, bins: int) -> Tensor:
        # No dropout before moment pooling: sample-wise dropout would change
        # the measured amplitude between training and evaluation.
        features = features.float()
        mean = F.adaptive_avg_pool1d(features, bins)
        second_moment = F.adaptive_avg_pool1d(features.square(), bins)
        variance = (second_moment - mean.square()).clamp_min(0.0)
        std = torch.sqrt(variance + 1.0e-6)
        return torch.cat((mean.flatten(1), std.flatten(1)), dim=1)

    @staticmethod
    def _orthogonal_loss(basis: Tensor) -> Tensor:
        # [B,C,P,R] -> [B,C,R,R].  FP32 protects the Gram calculation under AMP.
        with torch.autocast(device_type=basis.device.type, enabled=False):
            basis = basis.float()
            gram = basis.transpose(-2, -1) @ basis
            off_diagonal = gram - torch.diag_embed(gram.diagonal(dim1=-2, dim2=-1))
            return torch.linalg.vector_norm(off_diagonal, dim=(-2, -1)).mean()

    def forward(self, x: Tensor) -> dict[str, Tensor]:
        if x.ndim != 3 or x.shape[1:] != (self.input_channels, self.seq_len):
            raise ValueError(
                f"expected [B,{self.input_channels},{self.seq_len}], got {tuple(x.shape)}"
            )
        if not x.is_floating_point():
            raise TypeError("input must be a floating-point tensor")

        batch_size = x.shape[0]
        temporal = x
        if self.pad_samples:
            # Match the public model: complete the final period from the
            # corresponding tail of the preceding complete period.
            previous_end = (self.segment_count - 1) * self.period_samples
            fill = x[..., previous_end - self.pad_samples:previous_end]
            temporal = torch.cat((temporal, fill), dim=-1)
        temporal = temporal.reshape(
            batch_size, self.input_channels, self.segment_count, self.period_samples
        ).transpose(-2, -1)

        if self.individual:
            basis = torch.stack(
                [layer(temporal[:, channel]) for channel, layer in enumerate(self.ts2basis)],
                dim=1,
            )
            restored = torch.stack(
                [layer(basis[:, channel]) for channel, layer in enumerate(self.basis2ts)],
                dim=1,
            )
        else:
            basis = self.ts2basis(temporal)
            restored = self.basis2ts(basis)
        restored = restored.transpose(-2, -1).reshape(
            batch_size, self.input_channels, -1
        )[..., :self.seq_len]

        features = torch.cat((x, restored), dim=1) if self.use_raw_skip else restored
        features = self.channel_mixer(features.transpose(1, 2)).transpose(1, 2)
        context_summary = self._interval_summary(features, self.context_pool_bins)
        target_features = features[..., self.target_start:self.target_end]
        target_summary = self._interval_summary(target_features, self.target_pool_bins)
        summary = torch.cat((context_summary, target_summary), dim=1)
        logits = self.classifier(summary)
        orth_loss = (
            self._orthogonal_loss(basis)
            if self.orthogonal_weight > 0.0
            else logits.new_zeros((), dtype=torch.float32)
        )
        return {"main_logits": logits, "orth_loss": orth_loss}

    def to_dict(self) -> dict[str, Any]:
        """Return constructor arguments for checkpoint/config serialization."""
        return {
            "input_channels": self.input_channels,
            "seq_len": self.seq_len,
            "sampling_rate": self.sampling_rate,
            "target_start_sec": self.target_start_sec,
            "target_end_sec": self.target_end_sec,
            "period_samples": self.period_samples,
            "basis_num": self.basis_num,
            "hidden_dim": self.hidden_dim,
            "dropout": self.dropout,
            "orthogonal_weight": self.orthogonal_weight,
            "individual": self.individual,
            "use_raw_skip": self.use_raw_skip,
            "context_pool_bins": self.context_pool_bins,
            "target_pool_bins": self.target_pool_bins,
        }

    def num_parameters(self, trainable_only: bool = True) -> int:
        return sum(
            parameter.numel()
            for parameter in self.parameters()
            if not trainable_only or parameter.requires_grad
        )


Classifier = TimeBaseClassifier
