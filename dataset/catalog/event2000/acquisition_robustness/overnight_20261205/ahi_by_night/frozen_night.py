"""Apply the released H64 respiratory and sleep heads to a native four-channel night."""
import hashlib
import json
import os
from pathlib import Path
import sys

import numpy as np


DEFAULT_RELEASE = '/mnt/data1/workspaces/yimiao/sleep/sah/timebase/runs/timebase_window_current_20261115/versions/7ccce9bf08a499c2'
WEIGHTS = {'respiratory': '7907cf40748054549bbf998f80537aa9ba7a3eb1058c232768feb3381e1ad8da',
           'sleep': 'a0889b01f8fe8b4aa236b9eb9847ca3334363306b872749083d97e3191760e3b'}
DECODERS = {'respiratory': '156dac37e1b6b9395ff51fc09a33e23f269fd7da74ba3a685c37d0427b13177c',
            'sleep': 'fdc5efb2648849c54f88f1d4c9db6986bd4e98fcbaeed4dd1831d74b57080806'}
THRESHOLD = 0.519871711730957


def verify(path, expected):
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError(f'File differs from frozen release: {path}')


class FrozenNight:
    def __init__(self, model_root=None, device='cuda:0'):
        import torch
        self.torch = torch
        self.device = torch.device(device)
        root = Path(model_root or os.environ.get('FROZEN_NIGHT_MODEL', DEFAULT_RELEASE))
        verify(root/'CONFIG.json', '742617e95f9d3bbe0b874a564f8e5d54944ea6e3323f41f4e1d0a7fa4278faa2')
        verify(root/'SOURCE_RELEASE.json', 'd3e625893af7e16b4f807948bab82eaa44efd22ae09c6800ac42597249da6d8f')
        files = json.loads((root/'SOURCE_RELEASE.json').read_bytes())['files']
        for name, expected in files.items():
            if name.startswith('timebase_window_current_v1/') and name.endswith('.py'):
                verify(root/'code'/name, expected)
        sys.path.insert(0, str(root/'code'))
        from timebase_window_current_v1.inference import point_prediction
        from timebase_window_current_v1.train import build, autocast
        from timebase_window_current_v1.runtime import set_seed
        set_seed(42, 2)
        self.point_prediction, self.autocast = point_prediction, autocast
        self.networks = []
        for task, expected in WEIGHTS.items():
            cp = root/'models'/task/'checkpoints'
            verify(cp/'best_model.pt', expected)
            verify(cp/'DECODER.json', DECODERS[task])
            net = build(json.loads((root/'CONFIG.json').read_bytes()), self.device)
            net.load_state_dict(torch.load(cp/'best_model.pt', map_location='cpu', weights_only=False)['model'], strict=True)
            self.networks.append(net.eval())

    def score(self, x, starts, duration_seconds):
        starts = np.asarray(starts)
        if x.ndim != 2 or x.shape[0] != 4 or x.dtype != np.float32 or x.shape[1] < int(duration_seconds)*32:
            raise ValueError('Expected prepared (4, samples) float32 data at 32 Hz')
        if starts.ndim != 1 or starts.dtype.kind not in 'iu' or (len(starts) and
                (starts[0] < 900 or starts[-1]+80 > duration_seconds-900 or np.any(np.diff(starts) <= 0) or np.any(starts%10))):
            raise ValueError('Unordered or invalid frozen input start times')
        centers = np.column_stack((starts+40, starts+50))
        scores = np.empty((2, len(starts)), dtype=np.float32)
        offsets = np.arange(2560)
        with self.torch.inference_mode(), self.autocast(self.device):
            for first in range(0, len(starts), 64):
                times = starts[first:first+64, None]*32 + offsets
                batch = np.ascontiguousarray(np.moveaxis(x[:, times], 0, 1))
                if not np.isfinite(batch).all():
                    raise ValueError('Nonfinite input inside declared valid window')
                tensor = self.torch.from_numpy(batch).to(self.device)
                for index, net in enumerate(self.networks):
                    logits = net(tensor)['main_logits'].float()
                    scores[index, first:first+len(times)] = logits.softmax(-1)[:,1].cpu().numpy()
        return self.point_prediction(centers, scores[0], scores[1], duration_seconds, THRESHOLD)
