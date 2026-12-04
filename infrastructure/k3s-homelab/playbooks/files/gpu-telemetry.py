#!/usr/bin/env python3
"""Publish GPU observations for the existing node-exporter textfile collector."""
import csv
import json
import math
import os
import socket
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Dict, List, Tuple

DIRECTORY = Path('/var/lib/kalaxy3/gpu-metrics')
OUTPUT = DIRECTORY / 'gpu.prom'
METRICS = (
    'memory_total_bytes', 'memory_used_bytes', 'utilization_ratio',
    'temperature_celsius', 'power_watts', 'clock_hertz',
)
Record = Tuple[Dict[str, str], Dict[str, float]]


def read_number(path: Path) -> float:
    """Read a numeric sysfs value from path."""
    return float(path.read_text().strip())


def nvidia_records() -> List[Record]:
    """Collect NVIDIA observations using the installed driver utility."""
    fields = ('name,pci.bus_id,memory.total,memory.used,utilization.gpu,'
              'temperature.gpu,power.draw,clocks.current.graphics')
    output = subprocess.check_output(
        ['/usr/bin/nvidia-smi', '--query-gpu=' + fields,
         '--format=csv,noheader,nounits'], text=True, timeout=10,
        env={**os.environ, 'LC_ALL': 'C'},
    )
    records = []
    for row in csv.reader(output.splitlines(), skipinitialspace=True):
        model, pci, *raw = row
        total, used, busy, temp, power, clock = map(float, raw)
        labels = {'vendor': 'nvidia', 'model': model.strip(),
                  'device': pci.strip(), 'power_scope': 'board'}
        values = (total * 2**20, used * 2**20, busy / 100,
                  temp, power, clock * 10**6)
        records.append((labels, dict(zip(METRICS, values))))
    return records


def amd_records() -> List[Record]:
    """Collect observations from the qualified Radeon 8060S sysfs device."""
    records = []
    for device in sorted(Path('/sys/bus/pci/devices').iterdir()):
        driver = device / 'driver'
        if not driver.is_symlink() or driver.resolve().name != 'amdgpu':
            continue
        if (device / 'device').read_text().strip() != '0x1586':
            continue
        sensors = [p for p in (device / 'hwmon').glob('hwmon*')
                   if (p / 'name').read_text().strip() == 'amdgpu']
        if len(sensors) != 1:
            raise ValueError(f'Unexpected GPU sensors: {sensors}')
        sensor = sensors[0]
        labels = {'vendor': 'amd', 'model': 'Radeon 8060S Graphics',
                  'device': device.name, 'power_scope': 'amdgpu_reported'}
        values = (
            read_number(device / 'mem_info_vram_total'),
            read_number(device / 'mem_info_vram_used'),
            read_number(device / 'gpu_busy_percent') / 100,
            read_number(sensor / 'temp1_input') / 1000,
            read_number(sensor / 'power1_average') / 10**6,
            read_number(sensor / 'freq1_input'),
        )
        records.append((labels, dict(zip(METRICS, values))))
    return records


def render(records: List[Record]) -> str:
    """Render valid finite GPU records with a freshness measurement."""
    if not records:
        raise ValueError('No supported GPU discovered')
    lines = []
    now = time.time()
    for metric in (*METRICS, 'sample_timestamp_seconds'):
        name = 'kalaxy3_gpu_' + metric
        lines.append(f'# TYPE {name} gauge')
        for labels, values in records:
            value = now if metric == 'sample_timestamp_seconds' else values[metric]
            if not math.isfinite(value):
                raise ValueError(f'Invalid {metric}: {value}')
            identity = {**labels, 'node': socket.gethostname()}
            if metric != 'power_watts':
                del identity['power_scope']
            label = ','.join(f'{k}={json.dumps(v)}' for k, v in identity.items())
            lines.append(f'{name}{{{label}}} {value:.16g}')
    return '\n'.join(lines) + '\n'


def publish(content: str) -> None:
    """Atomically replace the readable textfile with content."""
    with tempfile.NamedTemporaryFile(mode='w', dir=DIRECTORY,
                                     delete=False) as handle:
        temporary = Path(handle.name)
        try:
            handle.write(content)
            handle.flush()
            os.fchmod(handle.fileno(), 0o644)
            os.replace(temporary, OUTPUT)
        finally:
            temporary.unlink(missing_ok=True)


def main() -> None:
    """Sample the local GPU and remove stale output on failure."""
    try:
        records = (nvidia_records() if Path('/usr/bin/nvidia-smi').exists()
                   else amd_records())
        publish(render(records))
    except Exception:
        OUTPUT.unlink(missing_ok=True)
        raise


if __name__ == '__main__':
    main()
