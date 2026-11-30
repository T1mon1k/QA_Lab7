import re


NUMBER = r"\d+(?:\.\d+)?"
INTERVAL = re.compile(
    rf"\s*\[\s*\d+\]\s+(?P<interval>{NUMBER}-{NUMBER})\s+sec\s+"
    rf"(?P<transfer>{NUMBER})\s+(?P<transfer_unit>[KMGT]?Bytes)\s+"
    rf"(?P<bitrate>{NUMBER})\s+(?P<bitrate_unit>[KMGT]?bits/sec)\s+"
    rf"(?P<retr>\d+)\s+(?P<cwnd>{NUMBER})\s+(?P<cwnd_unit>[KMGT]?Bytes)\s*"
)
BYTE_SCALE = {prefix + "Bytes": 1024**power for power, prefix in enumerate(("", "K", "M", "G", "T"))}
BIT_SCALE = {prefix + "bits/sec": 1000**power for power, prefix in enumerate(("", "K", "M", "G", "T"))}


def parse_intervals(output):
    """Return TCP interval statistics in MBytes, Mbit/s and KBytes."""
    intervals = []
    for line in output.splitlines():
        match = INTERVAL.fullmatch(line)
        if match is None:
            continue
        intervals.append({
            "Interval": match["interval"],
            "Transfer": float(match["transfer"]) * BYTE_SCALE[match["transfer_unit"]] / 1024**2,
            "Bitrate": float(match["bitrate"]) * BIT_SCALE[match["bitrate_unit"]] / 1000**2,
            "Retr": int(match["retr"]),
            "Cwnd": float(match["cwnd"]) * BYTE_SCALE[match["cwnd_unit"]] / 1024,
        })
    return intervals
