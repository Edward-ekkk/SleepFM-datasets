"""Context-connected dense adaptation of the archived 80s/10s TimeBase.

Each dense task uses the original full-context/target-summary MLP, concatenated
with local per-second moments. The original anchor uses the SAME computed MLP
features and dropout draw; its final output layer is auxiliary only. This is an
explicit architectural adaptation, not the unchanged original paper model.

``single_task_pair`` has independent event and sleep encoders AND context MLPs,
initialized identically. Only the unused sleep anchor-output layer is removed.
No smoothing, event decoding, labels, loss, or preprocessing is implemented here.
"""
from __future__ import annotations

import copy
from typing import Any

import torch
from torch import Tensor, nn
from torch.nn import functional as F

if __package__ == 'timebase_multitask_v1':
    from .vendor_timebase import TimeBaseClassifier
else:
    # Local candidate lives in the original TimeBase project. The published run
    # copies this file to timebase_multitask_v1/model.py beside the pinned vendor.
    from timebase_multitask_v1.vendor_timebase import TimeBaseClassifier


VENDOR_SOURCE_SHA256 = '8e7213f425dce62eecd00f73f280c47fd2f4206bf39c2240c47068e28e6dc7a3'
MODEL_CONFIG = {
    'input_channels': 4, 'seq_len': 2560, 'sampling_rate': 32.0,
    'target_start_sec': 40.0, 'target_end_sec': 50.0,
    'period_samples': 128, 'basis_num': 8, 'hidden_dim': 64, 'dropout': .15,
    'orthogonal_weight': 0.0, 'individual': True, 'use_raw_skip': True,
    'context_pool_bins': 8, 'target_pool_bins': 2,
}
VARIANTS = ('multitask', 'single_task_pair')
TARGET_SECONDS = 10
ARCHITECTURE_REVISION = 'context_connected_dense_v1'


class TimeBaseFeatureBackbone(TimeBaseClassifier):
    """Explicit original feature computation; no hooks or runtime monkeypatch."""

    def forward_features(self, x: Tensor, *, include_anchor_summary: bool = True) -> dict[str, Tensor]:
        if x.ndim != 3 or x.shape[1:] != (self.input_channels, self.seq_len):
            raise ValueError(f'expected [B,{self.input_channels},{self.seq_len}], got {tuple(x.shape)}')
        if not x.is_floating_point():
            raise TypeError('input must be a floating-point tensor')
        if x.shape[0] < 1:
            raise ValueError('nonempty batch required')
        batch_size = x.shape[0]
        temporal = x
        if self.pad_samples:
            previous_end = (self.segment_count - 1) * self.period_samples
            fill = x[..., previous_end - self.pad_samples:previous_end]
            temporal = torch.cat((temporal, fill), dim=-1)
        temporal = temporal.reshape(
            batch_size, self.input_channels, self.segment_count, self.period_samples
        ).transpose(-2, -1)
        if self.individual:
            basis = torch.stack(
                [layer(temporal[:, channel]) for channel, layer in enumerate(self.ts2basis)], dim=1)
            restored = torch.stack(
                [layer(basis[:, channel]) for channel, layer in enumerate(self.basis2ts)], dim=1)
        else:
            basis = self.ts2basis(temporal)
            restored = self.basis2ts(basis)
        restored = restored.transpose(-2, -1).reshape(
            batch_size, self.input_channels, -1)[..., :self.seq_len]
        features = torch.cat((x, restored), dim=1) if self.use_raw_skip else restored
        features = self.channel_mixer(features.transpose(1, 2)).transpose(1, 2)
        target = features[..., self.target_start:self.target_end]

        # All seconds use 32 original samples; no temporal interpolation and no
        # sample-wise dropout before moment pooling. This is the original moment
        # definition, now at 1s resolution instead of the anchor's 2 coarse bins.
        target_fp32 = target.float()
        mean = F.adaptive_avg_pool1d(target_fp32, TARGET_SECONDS)
        second_moment = F.adaptive_avg_pool1d(target_fp32.square(), TARGET_SECONDS)
        std = torch.sqrt((second_moment - mean.square()).clamp_min(0.) + 1e-6)
        second_features = torch.cat((mean, std), dim=1).transpose(1, 2)
        result = {
            'target_second_features': second_features,
            'orth_loss': self._orthogonal_loss(basis) if self.orthogonal_weight > 0.
            else target.new_zeros((), dtype=torch.float32),
        }
        if include_anchor_summary:
            context_summary = self._interval_summary(features, self.context_pool_bins)
            target_summary = self._interval_summary(target, self.target_pool_bins)
            result['anchor_summary'] = torch.cat((context_summary, target_summary), dim=1)
        return result


def _new_head(width: int) -> nn.Linear:
    layer = nn.Linear(width, 2)
    nn.init.xavier_uniform_(layer.weight)
    nn.init.zeros_(layer.bias)
    return layer


class TimeBaseContextMultitaskV1(nn.Module):
    """Shared multi-task or independent event/sleep encoder control.

    Output shapes: anchor_logits/main_logits [B,2]; event_logits/sleep_logits
    [B,10,2]; onset_logits/offset_logits [B,10,2] only in the multitask variant;
    target_second_features/sleep_second_features [B,10,2H]; context_features
    and sleep_context_features [B,H]; fused features [B,10,3H]; orth_loss scalar.
    The head class order is negative, positive. Bins map to [40,41),...,[49,50).
    Main/anchor logits are the same tensor and must not be counted twice in loss.
    """

    def __init__(self, variant: str = 'multitask', **model_kwargs: Any) -> None:
        super().__init__()
        if variant not in VARIANTS:
            raise ValueError('UNKNOWN_TIMEBASE_VARIANT:' + str(variant))
        config = dict(MODEL_CONFIG)
        unknown = set(model_kwargs) - set(config)
        if unknown:
            raise ValueError('UNKNOWN_MODEL_CONFIG_FIELDS:' + ','.join(sorted(unknown)))
        config.update(model_kwargs)
        for key in ['input_channels', 'seq_len', 'sampling_rate', 'target_start_sec', 'target_end_sec']:
            if config[key] != MODEL_CONFIG[key]:
                raise ValueError('REGISTERED_4CH_80S_10S_INPUT_REQUIRED:' + key)
        self.variant = variant
        self.backbone = TimeBaseFeatureBackbone(**config)
        self.model_config = self.backbone.to_dict()
        width = 3 * self.backbone.hidden_dim

        # Construct the same heads in the same order for both variants. The
        # control retains only event/sleep heads, but their values match the
        # shared model exactly under the same fresh CPU seed.
        event_head, sleep_head = _new_head(width), _new_head(width)
        onset_head, offset_head = _new_head(width), _new_head(width)
        self.event_head, self.sleep_head = event_head, sleep_head
        if variant == 'multitask':
            self.onset_head, self.offset_head = onset_head, offset_head
        else:
            self.sleep_backbone = copy.deepcopy(self.backbone)
            # Keep the complete context MLP and both dropout sites. Its final
            # anchor-only Linear(H,2) is unused for sleep and must not be counted.
            self.sleep_backbone.classifier = nn.Sequential(*list(self.sleep_backbone.classifier.children())[:-1])

    @staticmethod
    def _context(backbone, summary, *, has_anchor):
        layers = list(backbone.classifier.children())
        for layer in layers[:-1] if has_anchor else layers:
            summary = layer(summary)
        return summary

    @staticmethod
    def _fuse(seconds, context):
        # Broadcast a single context/dropout realization to all ten seconds.
        return torch.cat((seconds, context.unsqueeze(1).expand(-1, TARGET_SECONDS, -1)), dim=-1)

    def forward(self, x: Tensor) -> dict[str, Tensor]:
        encoded = self.backbone.forward_features(x)
        context = self._context(self.backbone, encoded['anchor_summary'], has_anchor=True)
        anchor = self.backbone.classifier[-1](context)
        seconds = encoded['target_second_features']
        fused = self._fuse(seconds, context)
        if self.variant == 'multitask':
            sleep_seconds = seconds
            sleep_context, sleep_fused = context, fused
            orth_loss = encoded['orth_loss']
        else:
            sleep = self.sleep_backbone.forward_features(x)
            sleep_seconds = sleep['target_second_features']
            sleep_context = self._context(self.sleep_backbone, sleep['anchor_summary'], has_anchor=False)
            sleep_fused = self._fuse(sleep_seconds, sleep_context)
            orth_loss = encoded['orth_loss'] + sleep['orth_loss']
        result = dict(main_logits=anchor, anchor_logits=anchor,
                      event_logits=self.event_head(fused),
                      sleep_logits=self.sleep_head(sleep_fused),
                      target_second_features=seconds, sleep_second_features=sleep_seconds,
                      context_features=context, sleep_context_features=sleep_context,
                      target_fused_features=fused, sleep_fused_features=sleep_fused,
                      orth_loss=orth_loss)
        if self.variant == 'multitask':
            result['onset_logits'] = self.onset_head(fused)
            result['offset_logits'] = self.offset_head(fused)
        return result

    def to_dict(self) -> dict[str, Any]:
        return dict(variant=self.variant, architecture_revision=ARCHITECTURE_REVISION,
                    model_config=dict(self.model_config),
                    vendor_source_sha256=VENDOR_SOURCE_SHA256,
                    target_second_bins=TARGET_SECONDS,
                    dense_head='Linear(3*hidden_dim,2) on local mean/std plus original context MLP features',
                    dense_tasks_use_original_context_mlp=True,
                    context_mlp_evaluations_per_encoder_per_forward=1,
                    original_paper_architecture_unchanged=False,
                    anchor_output_preserved=True,
                    shared_event_sleep_encoder=self.variant == 'multitask',
                    boundary_auxiliary_heads=self.variant == 'multitask',
                    independent_sleep_anchor_output_removed=self.variant == 'single_task_pair',
                    independent_sleep_context_mlp_preserved=self.variant == 'single_task_pair',
                    orth_loss_combination='sum across active encoders; multiply configured weight once',
                    pretrained_weights_loaded=False)

    def parameter_report(self) -> dict[str, int | str | bool]:
        def count(module):
            return sum(p.numel() for p in module.parameters())
        anchor = count(self.backbone.classifier[-1])
        event_context = count(self.backbone.classifier) - anchor
        event_encoder = count(self.backbone) - event_context - anchor
        sleep_encoder = (count(self.sleep_backbone) - count(self.sleep_backbone.classifier)
                         if self.variant == 'single_task_pair' else 0)
        sleep_context = count(self.sleep_backbone.classifier) if self.variant == 'single_task_pair' else 0
        boundaries = count(self.onset_head) + count(self.offset_head) if self.variant == 'multitask' else 0
        report = dict(variant=self.variant,
                      architecture_revision=ARCHITECTURE_REVISION,
                      total=count(self), trainable=self.num_parameters(),
                      event_encoder=event_encoder,
                      event_context_mlp=event_context,
                      original_anchor_output_only=anchor,
                      dense_event_head=count(self.event_head),
                      dense_sleep_head=count(self.sleep_head),
                      sleep_encoder=sleep_encoder,
                      independent_sleep_context_mlp=sleep_context,
                      boundary_heads=boundaries,
                      event_prediction_path_parameters=event_encoder + event_context + count(self.event_head),
                      sleep_prediction_path_parameters=(event_encoder + event_context if self.variant == 'multitask'
                                                        else sleep_encoder + sleep_context) + count(self.sleep_head),
                      ahi_prediction_path_unique_parameters=count(self) - anchor - boundaries,
                      path_parameter_counts_overlap_for_shared_encoder=self.variant == 'multitask',
                      parameter_budget_matched=False,
                      inactive_trainable_parameters=0)
        return report

    def num_parameters(self, trainable_only: bool = True) -> int:
        return sum(p.numel() for p in self.parameters() if p.requires_grad or not trainable_only)


def build_model(variant: str = 'multitask', config: dict[str, Any] | None = None,
                seed: int = 42) -> TimeBaseContextMultitaskV1:
    """Fresh CPU construction only; preserves the caller's CPU/CUDA RNG states.

    No checkpoint is accepted here. Separate experiment admission must govern
    any loading/resume operation. Construct on CPU, then explicitly move device.
    """
    if isinstance(seed, bool) or not isinstance(seed, int) or seed < 0:
        raise ValueError('NONNEGATIVE_INTEGER_SEED_REQUIRED')
    with torch.random.fork_rng(devices=[]):
        torch.set_rng_state(torch.Generator(device='cpu').manual_seed(seed).get_state())
        return TimeBaseContextMultitaskV1(variant=variant, **(config or {}))


TimeBaseMultitaskV1 = TimeBaseContextMultitaskV1
TimeBaseMultiTask = TimeBaseContextMultitaskV1
