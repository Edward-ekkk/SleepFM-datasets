"""Read the original signed 16-bit counts on the publisher's EDF export clock."""
from array import array
from pathlib import PurePosixPath
import sys
from zipfile import ZipFile


def read_respiration(archive_path, member_name, start_sample=0, sample_count=None):
    """Read stored samples, including any partial final record, on one channel."""
    labels = {
        "NASAL L.edf": "NASAL L",
        "NASAL R.edf": "NASAL R",
        "NASAL V.edf": "NASAL V",
        "PARSED_NASAL V.edf": "NASAL V",
    }
    if member_name not in labels:
        raise ValueError(f"Choose a supported respiration EDF: {', '.join(labels)}")
    if not isinstance(start_sample, int) or start_sample < 0:
        raise ValueError("start_sample must be a nonnegative integer")
    if sample_count is not None and (not isinstance(sample_count, int) or sample_count < 1):
        raise ValueError("sample_count must be a positive integer or None")

    with ZipFile(archive_path) as archive:
        entries = [item for item in archive.infolist() if PurePosixPath(item.filename).name == member_name]
        if len(entries) != 1:
            raise ValueError(f"Expected one {member_name!r}, found {len(entries)}")
        with archive.open(entries[0]) as source:
            header = source.read(512)
            if len(header) != 512 or header[:8].strip() != b"0":
                raise ValueError("Expected the publisher's 16-bit EDF export")
            if int(header[252:256]) != 1 or int(header[184:192]) != 512:
                raise ValueError("Expected a single signal with a 512-byte header")
            if header[256:272].decode("ascii").strip() != labels[member_name]:
                raise ValueError(f"Unexpected signal label in {member_name}")
            # The video export declares a digital maximum of +32768. The actual
            # payload stores little-endian signed 16-bit counts; preserve them.
            samples_per_record = int(header[472:480])
            record_seconds = float(header[244:252])
            records = int(header[236:244])
            if samples_per_record <= 0 or record_seconds <= 0 or records < 0:
                raise ValueError("Invalid EDF export clock")
            total, odd_bytes = divmod(entries[0].file_size - len(header), 2)
            partial = total - records * samples_per_record
            if odd_bytes or not 0 <= partial < samples_per_record:
                raise ValueError("Payload length disagrees with EDF record count")
            count = total - start_sample if sample_count is None else sample_count
            if start_sample >= total or start_sample + count > total:
                raise ValueError("Requested samples fall outside the EDF")
            hz = samples_per_record / record_seconds
            source.seek(len(header) + 2 * start_sample)
            data = source.read(2 * count)
            if len(data) != 2 * count:
                raise ValueError("Truncated signal payload")
            values = array("h")
            if values.itemsize != 2:
                raise RuntimeError("This reader requires a 16-bit short")
            values.frombytes(data)
            if sys.byteorder != "little":
                values.byteswap()
            return {
                "digital_counts": values,
                "signal_label": labels[member_name],
                "export_rate_hz": hz,
                "start_seconds_from_edf_start": start_sample / hz,
                "header_duration_seconds": records * record_seconds,
                "total_stored_samples": total,
                "partial_final_record_samples": partial,
            }
