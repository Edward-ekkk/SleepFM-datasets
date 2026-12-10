"""Read Sentec LuMon v1 ZRI files from Zenodo 17423608.

Field identities and the separate signed image view follow EIT-ALIVE/eitprocessing
sentec.py, Git blob 5a252eda26284b063c91e461ab919e81e618007a. The scoped
decoder requires an image and its measured tick in the same packet. It retains
the raw image bits and both original clocks without filling gaps between files.
"""
from dataclasses import dataclass
from pathlib import Path
import struct

import numpy as np


@dataclass
class SentecRecording:
    raw_pixels: np.ndarray
    measurement_ticks_us: np.ndarray
    frame_packet_timestamps: np.ndarray
    all_packet_timestamps: np.ndarray
    configured_frequencies_hz: tuple[float, ...]

    @property
    def pixel_impedance(self):
        """Upstream display convention, the negative of the stored float32."""
        return -self.raw_pixels

    def relative_seconds(self):
        """Compute elapsed time for a single file with strictly increasing ticks."""
        ticks = self.measurement_ticks_us.astype(np.int64)
        if np.any(np.diff(ticks) <= 0):
            raise ValueError("Repeated, reversed or wrapped tick requires separate clock review")
        return (ticks - ticks[0]) / 1_000_000


def read_sentec_zri(path):
    """Return lossless native arrays for a verified v1 file with 32×32 images."""
    raw = memoryview(Path(path).read_bytes())
    if not raw or raw[0] != 1:
        raise ValueError("Unsupported or absent ZRI version (expected 1)")
    offset = 1
    timestamps, frame_packets, all_packets, images, rates = [], [], [], [], []
    while offset < len(raw):
        if len(raw) - offset < 10:
            raise ValueError(f"Truncated packet header at {offset}")
        packet_stamp, domain, field_count = struct.unpack_from("<QBB", raw, offset)
        offset += 10
        all_packets.append(packet_stamp)
        tick = image = None
        for _ in range(field_count):
            if len(raw) - offset < 3:
                raise ValueError(f"Truncated field header at {offset}")
            field, size = struct.unpack_from("<BH", raw, offset)
            offset += 3
            if len(raw) - offset < size:
                raise ValueError(f"Truncated field payload at {offset}")
            if (domain, field) == (16, 0):
                if size != 4 or tick is not None:
                    raise ValueError("Malformed or duplicate measurement tick")
                tick, = struct.unpack_from("<I", raw, offset)
            elif (domain, field) == (16, 5):
                if size != 4098 or tuple(raw[offset:offset+2]) != (32, 32) or image is not None:
                    raise ValueError("Malformed or duplicate v1 32×32 image")
                image = np.frombuffer(raw, dtype="<f4", count=1024, offset=offset + 2).reshape(32, 32)
            elif (domain, field) == (64, 1):
                if size != 4:
                    raise ValueError("Malformed sample frequency")
                rate, = struct.unpack_from("<f", raw, offset)
                rates.append(rate)
            offset += size
        if (tick is None) != (image is None):
            raise ValueError("Unpaired measurement tick and image")
        if image is not None:
            timestamps.append(tick)
            images.append(image)
            frame_packets.append(packet_stamp)
    if not images:
        raise ValueError("No timed images found")
    return SentecRecording(np.stack(images), np.asarray(timestamps, dtype="<u4"),
                           np.asarray(frame_packets, dtype="<u8"), np.asarray(all_packets, dtype="<u8"),
                           tuple(rates))
