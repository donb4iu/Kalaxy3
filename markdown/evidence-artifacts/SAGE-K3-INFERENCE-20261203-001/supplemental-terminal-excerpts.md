# Supplemental terminal excerpts
Selected lines from session uploads; original file hashes below are hashes of the full uploaded paste, not of the excerpt. Raw log files referenced by the capture are not available here.

## Failed ROCm dispatch and device observation
Source: Pasted text(20261203-050748).txt; SHA-256 34b111010343e5c7d700ba78c4192378575b256b2809db2c5e6eda352d8b3ee5; lines 147-167.
```text
[ 1844.119807] qualification[9286]: segfault at 34 ip 00007163f3756424 sp 00007fff67a188e0 error 4 in libhsa-runtime64.so.1.18.70101[4e424,7163f3725000+132000] likely on CPU 6 (core 6, socket 0)
[ 1900.045651] diagnostic[9538]: segfault at 34 ip 0000758f84445424 sp 00007fffca72b920 error 4 in libhsa-runtime64.so.1.18.70101[4e424,758f84414000+132000] likely on CPU 22 (core 6, socket 0)ENTERED MAIN
START: hipInit(0)
RESULT: no error
START: hipGetDeviceCount(&count)
RESULT: no error
GPU count: 1
START: hipSetDevice(0)
RESULT: no error
START: hipGetDeviceProperties(&props, 0)
RESULT: no error
GPU: AMD Radeon 8060S
Architecture: gfx1151
START: hipMemGetInfo(&available, &total)
RESULT: no error
GPU total bytes: 103079215104
GPU free bytes: 102900957184
START: hipMalloc(&device, sizeof(int))
RESULT: no error
START: Kernel dispatch
timeout: the monitored command dumped corenon-zero return code
```

## GPU parity
Source: Pasted text(20261203-063639).txt; SHA-256 3b5a38053aa135f16fdf841355f86fb7e58d388b5d03c3240ef827868e8a83e4; lines 164-205.
```text
=== VERIFY ALL THREE GPU METRIC SERIES ===
Attempt 1: complete=False, fresh=True, textfile_healthy=False
Attempt 2: complete=False, fresh=True, textfile_healthy=False
Attempt 3: complete=False, fresh=True, textfile_healthy=False
Attempt 4: complete=False, fresh=True, textfile_healthy=False
Attempt 5: complete=False, fresh=True, textfile_healthy=False
Attempt 6: complete=True, fresh=True, textfile_healthy=False
Attempt 7: complete=True, fresh=True, textfile_healthy=False
Attempt 8: complete=True, fresh=True, textfile_healthy=False
Attempt 9: complete=True, fresh=True, textfile_healthy=False
Attempt 10: complete=True, fresh=True, textfile_healthy=True
memory_total_bytes amd64-03 103079215104
memory_total_bytes amd64-02 12884901888
memory_total_bytes amd64-01 25769803776
memory_used_bytes amd64-03 154939392
memory_used_bytes amd64-02 1048576
memory_used_bytes amd64-01 17825792
utilization_ratio amd64-03 0
utilization_ratio amd64-02 0
utilization_ratio amd64-01 0
temperature_celsius amd64-03 27
temperature_celsius amd64-02 43
temperature_celsius amd64-01 35
power_watts amd64-03 5.45
power_watts amd64-02 13.75
power_watts amd64-01 28.69
clock_hertz amd64-03 600000000
clock_hertz amd64-02 210000000
clock_hertz amd64-01 210000000
sample_timestamp_seconds amd64-03 1796279747.572141
sample_timestamp_seconds amd64-02 1796279747.85097
sample_timestamp_seconds amd64-01 1796279747.79767
PASS: Six GPU observations on all three nodes; eight healthy textfile collectors
NAME       STATUS   ROLES                AGE    VERSION
amd64-01   Ready    <none>               136d   v1.36.2+k3s1
amd64-02   Ready    <none>               134d   v1.36.2+k3s1
amd64-03   Ready    <none>               112m   v1.36.2+k3s1
arm64-01   Ready    control-plane,etcd   142d   v1.36.2+k3s1
arm64-02   Ready    control-plane,etcd   142d   v1.36.2+k3s1
arm64-03   Ready    control-plane,etcd   142d   v1.36.2+k3s1
arm64-04   Ready    <none>               142d   v1.36.2+k3s1
arm64-05   Ready    <none>               142d   v1.36.2+k3s1
```

## Dashboard validation
Source: Pasted text(20261203-064410).txt; SHA-256 f52a1b99880b7097e6ea21a147d69552484902d2f72002015a4b5d042f867999; lines 1-115.
```text
=== VERIFY UPDATED READINESS QUERIES ===
PASS: Ready Nodes
{} 8
PASS: Total Nodes
{} 8
PASS: Fluent Bit Ready Targets
{} 8
=== VERIFY NEW CAPACITY AND SENSOR QUERIES ===
PASS: Cluster Logical CPU Capacity
{} 76
PASS: Cluster OS-visible Memory Capacity
{} 276424916992
PASS: Allocatable NVIDIA GPU Devices
{} 2
PASS: Allocatable AMD GPU Devices
{} 1
PASS: Dedicated K3s Filesystem Capacity
{'__name__': 'node_filesystem_size_bytes', 'container': 'node-exporter', 'device': '/dev/mapper/ubuntu--vg-k3s--data', 'endpoint': 'http-metrics', 'fstype': 'ext4', 'instance': '192.168.2.63:9100', 'job': 'node-exporter', 'mountpoint': '/var/lib/rancher/k3s', 'namespace': 'observability', 'pod': 'kube-prometheus-stack-prometheus-node-exporter-x64fd', 'service': 'kube-prometheus-stack-prometheus-node-exporter'} 1622228520960
PASS: Dedicated K3s Filesystem Available
{'__name__': 'node_filesystem_avail_bytes', 'container': 'node-exporter', 'device': '/dev/mapper/ubuntu--vg-k3s--data', 'endpoint': 'http-metrics', 'fstype': 'ext4', 'instance': '192.168.2.63:9100', 'job': 'node-exporter', 'mountpoint': '/var/lib/rancher/k3s', 'namespace': 'observability', 'pod': 'kube-prometheus-stack-prometheus-node-exporter-x64fd', 'service': 'kube-prometheus-stack-prometheus-node-exporter'} 1484456370176
PASS: GPU Memory Capacity by Device
{'__name__': 'kalaxy3_gpu_memory_total_bytes', 'container': 'node-exporter', 'device': '0000:c5:00.0', 'endpoint': 'http-metrics', 'instance': '192.168.2.63:9100', 'job': 'node-exporter', 'model': 'Radeon 8060S Graphics', 'namespace': 'observability', 'node': 'amd64-03', 'pod': 'kube-prometheus-stack-prometheus-node-exporter-x64fd', 'service': 'kube-prometheus-stack-prometheus-node-exporter', 'vendor': 'amd'} 103079215104
{'__name__': 'kalaxy3_gpu_memory_total_bytes', 'container': 'node-exporter', 'device': '00000000:01:00.0', 'endpoint': 'http-metrics', 'instance': '192.168.2.62:9100', 'job': 'node-exporter', 'model': 'NVIDIA GeForce RTX 3060', 'namespace': 'observability', 'node': 'amd64-02', 'pod': 'kube-prometheus-stack-prometheus-node-exporter-fv2hb', 'service': 'kube-prometheus-stack-prometheus-node-exporter', 'vendor': 'nvidia'} 12884901888
{'__name__': 'kalaxy3_gpu_memory_total_bytes', 'container': 'node-exporter', 'device': '00000000:01:00.0', 'endpoint': 'http-metrics', 'instance': '192.168.2.61:9100', 'job': 'node-exporter', 'model': 'NVIDIA GeForce RTX 3090', 'namespace': 'observability', 'node': 'amd64-01', 'pod': 'kube-prometheus-stack-prometheus-node-exporter-nznck', 'service': 'kube-prometheus-stack-prometheus-node-exporter', 'vendor': 'nvidia'} 25769803776
PASS: GPU Memory Used by Device
{'__name__': 'kalaxy3_gpu_memory_used_bytes', 'container': 'node-exporter', 'device': '0000:c5:00.0', 'endpoint': 'http-metrics', 'instance': '192.168.2.63:9100', 'job': 'node-exporter', 'model': 'Radeon 8060S Graphics', 'namespace': 'observability', 'node': 'amd64-03', 'pod': 'kube-prometheus-stack-prometheus-node-exporter-x64fd', 'service': 'kube-prometheus-stack-prometheus-node-exporter', 'vendor': 'amd'} 154939392
{'__name__': 'kalaxy3_gpu_memory_used_bytes', 'container': 'node-exporter', 'device': '00000000:01:00.0', 'endpoint': 'http-metrics', 'instance': '192.168.2.62:9100', 'job': 'node-exporter', 'model': 'NVIDIA GeForce RTX 3060', 'namespace': 'observability', 'node': 'amd64-02', 'pod': 'kube-prometheus-stack-prometheus-node-exporter-fv2hb', 'service': 'kube-prometheus-stack-prometheus-node-exporter', 'vendor': 'nvidia'} 1048576
{'__name__': 'kalaxy3_gpu_memory_used_bytes', 'container': 'node-exporter', 'device': '00000000:01:00.0', 'endpoint': 'http-metrics', 'instance': '192.168.2.61:9100', 'job': 'node-exporter', 'model': 'NVIDIA GeForce RTX 3090', 'namespace': 'observability', 'node': 'amd64-01', 'pod': 'kube-prometheus-stack-prometheus-node-exporter-nznck', 'service': 'kube-prometheus-stack-prometheus-node-exporter', 'vendor': 'nvidia'} 17825792
PASS: GPU Compute Utilization
{'__name__': 'kalaxy3_gpu_utilization_ratio', 'container': 'node-exporter', 'device': '0000:c5:00.0', 'endpoint': 'http-metrics', 'instance': '192.168.2.63:9100', 'job': 'node-exporter', 'model': 'Radeon 8060S Graphics', 'namespace': 'observability', 'node': 'amd64-03', 'pod': 'kube-prometheus-stack-prometheus-node-exporter-x64fd', 'service': 'kube-prometheus-stack-prometheus-node-exporter', 'vendor': 'amd'} 0
{'__name__': 'kalaxy3_gpu_utilization_ratio', 'container': 'node-exporter', 'device': '00000000:01:00.0', 'endpoint': 'http-metrics', 'instance': '192.168.2.62:9100', 'job': 'node-exporter', 'model': 'NVIDIA GeForce RTX 3060', 'namespace': 'observability', 'node': 'amd64-02', 'pod': 'kube-prometheus-stack-prometheus-node-exporter-fv2hb', 'service': 'kube-prometheus-stack-prometheus-node-exporter', 'vendor': 'nvidia'} 0
{'__name__': 'kalaxy3_gpu_utilization_ratio', 'container': 'node-exporter', 'device': '00000000:01:00.0', 'endpoint': 'http-metrics', 'instance': '192.168.2.61:9100', 'job': 'node-exporter', 'model': 'NVIDIA GeForce RTX 3090', 'namespace': 'observability', 'node': 'amd64-01', 'pod': 'kube-prometheus-stack-prometheus-node-exporter-nznck', 'service': 'kube-prometheus-stack-prometheus-node-exporter', 'vendor': 'nvidia'} 0
PASS: GPU Temperature
{'__name__': 'kalaxy3_gpu_temperature_celsius', 'container': 'node-exporter', 'device': '0000:c5:00.0', 'endpoint': 'http-metrics', 'instance': '192.168.2.63:9100', 'job': 'node-exporter', 'model': 'Radeon 8060S Graphics', 'namespace': 'observability', 'node': 'amd64-03', 'pod': 'kube-prometheus-stack-prometheus-node-exporter-x64fd', 'service': 'kube-prometheus-stack-prometheus-node-exporter', 'vendor': 'amd'} 27
{'__name__': 'kalaxy3_gpu_temperature_celsius', 'container': 'node-exporter', 'device': '00000000:01:00.0', 'endpoint': 'http-metrics', 'instance': '192.168.2.62:9100', 'job': 'node-exporter', 'model': 'NVIDIA GeForce RTX 3060', 'namespace': 'observability', 'node': 'amd64-02', 'pod': 'kube-prometheus-stack-prometheus-node-exporter-fv2hb', 'service': 'kube-prometheus-stack-prometheus-node-exporter', 'vendor': 'nvidia'} 43
{'__name__': 'kalaxy3_gpu_temperature_celsius', 'container': 'node-exporter', 'device': '00000000:01:00.0', 'endpoint': 'http-metrics', 'instance': '192.168.2.61:9100', 'job': 'node-exporter', 'model': 'NVIDIA GeForce RTX 3090', 'namespace': 'observability', 'node': 'amd64-01', 'pod': 'kube-prometheus-stack-prometheus-node-exporter-nznck', 'service': 'kube-prometheus-stack-prometheus-node-exporter', 'vendor': 'nvidia'} 35
PASS: GPU Reported Power
{'__name__': 'kalaxy3_gpu_power_watts', 'container': 'node-exporter', 'device': '0000:c5:00.0', 'endpoint': 'http-metrics', 'instance': '192.168.2.63:9100', 'job': 'node-exporter', 'model': 'Radeon 8060S Graphics', 'namespace': 'observability', 'node': 'amd64-03', 'pod': 'kube-prometheus-stack-prometheus-node-exporter-x64fd', 'power_scope': 'amdgpu_reported', 'service': 'kube-prometheus-stack-prometheus-node-exporter', 'vendor': 'amd'} 5.006
{'__name__': 'kalaxy3_gpu_power_watts', 'container': 'node-exporter', 'device': '00000000:01:00.0', 'endpoint': 'http-metrics', 'instance': '192.168.2.62:9100', 'job': 'node-exporter', 'model': 'NVIDIA GeForce RTX 3060', 'namespace': 'observability', 'node': 'amd64-02', 'pod': 'kube-prometheus-stack-prometheus-node-exporter-fv2hb', 'power_scope': 'board', 'service': 'kube-prometheus-stack-prometheus-node-exporter', 'vendor': 'nvidia'} 13.65
{'__name__': 'kalaxy3_gpu_power_watts', 'container': 'node-exporter', 'device': '00000000:01:00.0', 'endpoint': 'http-metrics', 'instance': '192.168.2.61:9100', 'job': 'node-exporter', 'model': 'NVIDIA GeForce RTX 3090', 'namespace': 'observability', 'node': 'amd64-01', 'pod': 'kube-prometheus-stack-prometheus-node-exporter-nznck', 'power_scope': 'board', 'service': 'kube-prometheus-stack-prometheus-node-exporter', 'vendor': 'nvidia'} 28.54
PASS: GPU Graphics Clock
{'__name__': 'kalaxy3_gpu_clock_hertz', 'container': 'node-exporter', 'device': '0000:c5:00.0', 'endpoint': 'http-metrics', 'instance': '192.168.2.63:9100', 'job': 'node-exporter', 'model': 'Radeon 8060S Graphics', 'namespace': 'observability', 'node': 'amd64-03', 'pod': 'kube-prometheus-stack-prometheus-node-exporter-x64fd', 'service': 'kube-prometheus-stack-prometheus-node-exporter', 'vendor': 'amd'} 600000000
{'__name__': 'kalaxy3_gpu_clock_hertz', 'container': 'node-exporter', 'device': '00000000:01:00.0', 'endpoint': 'http-metrics', 'instance': '192.168.2.62:9100', 'job': 'node-exporter', 'model': 'NVIDIA GeForce RTX 3060', 'namespace': 'observability', 'node': 'amd64-02', 'pod': 'kube-prometheus-stack-prometheus-node-exporter-fv2hb', 'service': 'kube-prometheus-stack-prometheus-node-exporter', 'vendor': 'nvidia'} 210000000
{'__name__': 'kalaxy3_gpu_clock_hertz', 'container': 'node-exporter', 'device': '00000000:01:00.0', 'endpoint': 'http-metrics', 'instance': '192.168.2.61:9100', 'job': 'node-exporter', 'model': 'NVIDIA GeForce RTX 3090', 'namespace': 'observability', 'node': 'amd64-01', 'pod': 'kube-prometheus-stack-prometheus-node-exporter-nznck', 'service': 'kube-prometheus-stack-prometheus-node-exporter', 'vendor': 'nvidia'} 210000000
=== VERIFY LONGHORN AND KUBECOST PANELS ===
PASS: Longhorn Storage Utilization
{} 19.166917677497423
PASS: Longhorn Volume Actual Size
{'volume': 'pvc-6730352f-5b00-464e-9b2a-feca9a0e918e'} 17489469440
{'volume': 'pvc-f635bc5b-c95e-4a63-ae4a-a8c406963b88'} 18483838976
{'volume': 'pvc-26e32a2e-06a0-4b0b-921f-3ec1048eddf0'} 64356012032
{'volume': 'pvc-cd68dcf6-f961-4d93-afd3-94e64035a274'} 51503104
{'volume': 'pvc-5948227a-e4a4-426e-8248-53eb2f445cd5'} 104103936
{'volume': 'pvc-75885121-8c1b-4024-aaf2-6d341244ea6d'} 6593286144
{'volume': 'pvc-5824a560-28fb-4d0e-884b-048f2af8c5f8'} 19851599872
{'volume': 'pvc-b0ce1f55-154d-4d3c-94d8-6439c616360e'} 483917824
{'volume': 'pvc-d477d9f7-1adb-41be-a9cd-f339042681e6'} 239992832
{'volume': 'pvc-c4251c6c-7478-4751-86fa-fb49ead2f860'} 1179979776
PASS: Longhorn Volume Write Throughput
{'volume': 'pvc-6730352f-5b00-464e-9b2a-feca9a0e918e'} 4096
{'volume': 'pvc-f635bc5b-c95e-4a63-ae4a-a8c406963b88'} 0
{'volume': 'pvc-26e32a2e-06a0-4b0b-921f-3ec1048eddf0'} 0
{'volume': 'pvc-cd68dcf6-f961-4d93-afd3-94e64035a274'} 0
{'volume': 'pvc-5948227a-e4a4-426e-8248-53eb2f445cd5'} 0
{'volume': 'pvc-75885121-8c1b-4024-aaf2-6d341244ea6d'} 0
{'volume': 'pvc-5824a560-28fb-4d0e-884b-048f2af8c5f8'} 0
{'volume': 'pvc-b0ce1f55-154d-4d3c-94d8-6439c616360e'} 0
{'volume': 'pvc-d477d9f7-1adb-41be-a9cd-f339042681e6'} 0
PASS: Kubecost Node Hourly Cost
{} 1.9996212439727783
PASS: Kubecost Management Hourly Cost
{} 0
PASS: Kubecost CPU Allocation
{'namespace': 'kubecost'} 9.098427305555575
PASS: Kubecost Memory Allocation
{'namespace': 'kubecost'} 37.264946937561035
PASS: All seven storage/cost queries returned live results
PASS: Candidate dashboard and contract generated
=== VALIDATE CANDIDATE ===
PASS dashboard identity and sidecar ConfigMap
PASS 32 panel queries match the repository contract
PASS Longhorn and Kubecost require live results
Kalaxy3 Grafana operations dashboard validation: PASS
configmap/kalaxy3-grafana-operations-dashboard configured (server dry run)
=== PERSIST VALIDATED REPOSITORY ARTIFACTS ===
 infrastructure/k3s-homelab/inventory/hosts.yml     |   3 +
 .../k3s-homelab/inventory/ssh_known_hosts          |   1 +
 .../grafana-operations-alerts-prometheusrule.yml   |   6 +-
 .../grafana-operations-dashboard-configmap.yml     | 597 ++++++++++++++++++++-
 .../grafana-operations-dashboard-contract.json     | 170 +++++-
 .../k3s-homelab/playbooks/prerequisites.yml        |   8 +
 .../k3s-homelab/playbooks/tasks/observability.yml  |   1 +
 infrastructure/k3s-homelab/requirements.txt        |   2 +
 .../scripts/validate-grafana-operations-alerts.py  |   2 +-
 .../validate-grafana-operations-dashboard.py       |  14 +-
 10 files changed, 775 insertions(+), 29 deletions(-)
=== DEPLOY ONLY EXISTING DASHBOARD CONFIGMAP ===
configmap/kalaxy3-grafana-operations-dashboard configured
=== VERIFY LIVE CONFIGMAP AND CONTRACT ===
PASS dashboard identity and sidecar ConfigMap
PASS 32 panel queries match the repository contract
PASS Longhorn and Kubecost require live results
Kalaxy3 Grafana operations dashboard validation: PASS
PASS: Live dashboard ConfigMap matches repository
=== CLUSTER HEALTH ===
NAME       STATUS   ROLES                AGE    VERSION
amd64-01   Ready    <none>               136d   v1.36.2+k3s1
amd64-02   Ready    <none>               134d   v1.36.2+k3s1
amd64-03   Ready    <none>               119m   v1.36.2+k3s1
arm64-01   Ready    control-plane,etcd   142d   v1.36.2+k3s1
arm64-02   Ready    control-plane,etcd   142d   v1.36.2+k3s1
arm64-03   Ready    control-plane,etcd   142d   v1.36.2+k3s1
arm64-04   Ready    <none>               142d   v1.36.2+k3s1
arm64-05   Ready    <none>               142d   v1.36.2+k3s1
PASS: Dashboard ConfigMap deployment; Grafana rendering remains to be verified
```

## Rendered cost configuration and shell failure
Source: Pasted text(20261203-070030).txt; SHA-256 b664dc07fb1dc325bb976c71aa010592d7e0188660f2022d872d18b451cd7d3b; lines 255-262.
```text
TASK [Render calibrated Kubecost Helm values] **********************************
changed: [arm64-01]

PLAY RECAP *********************************************************************
arm64-01                   : ok=34   changed=4    unreachable=0    failed=0    skipped=0    rescued=0    ignored=0

=== APPLY CALIBRATION TO EXISTING RELEASE ===
/Users/dbuddenbaum/Downloads/kalaxy3-kubecost-complete.command: line 165: chart: unbound variable
```

## Model tests and residency
Source: Pasted text(20261203-073141).txt; SHA-256 831dae02fd6c4309027a7fd3bfba2a2c2ce610ae9b84b298b5c9ff6ed616462b; lines 26-239.
```text
=== qwen3-coder:30b-a3b-q4_K_M: literal ===
{
  "model": "qwen3-coder:30b-a3b-q4_K_M",
  "created_at": "2026-12-03T07:21:36.758838271Z",
  "response": "{\"status\":\"ready\",\"count\":3}",
  "done": true,
  "done_reason": "stop",
  "total_duration": 212538465,
  "load_duration": 1098031,
  "prompt_eval_count": 26,
  "prompt_eval_cached_count": 4,
  "prompt_eval_duration": 72170000,
  "eval_count": 10,
  "eval_duration": 133048000
}
Generation rate (short sample): 75.16 tok/s
PASS: literal
=== qwen3-coder:30b-a3b-q4_K_M: lookup ===
{
  "model": "qwen3-coder:30b-a3b-q4_K_M",
  "created_at": "2026-12-03T07:21:36.983549469Z",
  "response": "{\"code\": 22}",
  "done": true,
  "done_reason": "stop",
  "total_duration": 213494531,
  "load_duration": 683042,
  "prompt_eval_count": 44,
  "prompt_eval_cached_count": 3,
  "prompt_eval_duration": 105854000,
  "eval_count": 8,
  "eval_duration": 102212000
}
Generation rate (short sample): 78.27 tok/s
PASS: lookup
=== qwen3-coder:30b-a3b-q4_K_M: arithmetic ===
{
  "model": "qwen3-coder:30b-a3b-q4_K_M",
  "created_at": "2026-12-03T07:21:37.267264846Z",
  "response": "{\n  \"total\": 416,\n  \"remainder\": 2\n}",
  "done": true,
  "done_reason": "stop",
  "total_duration": 269547067,
  "load_duration": 1055732,
  "prompt_eval_count": 52,
  "prompt_eval_cached_count": 51,
  "prompt_eval_duration": 13852000,
  "eval_count": 19,
  "eval_duration": 247345000
}
Generation rate (short sample): 76.82 tok/s
FAIL: arithmetic
OPEN: Arithmetic model-quality test remains failed
{
  "name": "qwen3-coder:30b-a3b-q4_K_M",
  "model": "qwen3-coder:30b-a3b-q4_K_M",
  "size": 18866430279,
  "digest": "06c1097efce0431c2045fe7b2e5108366e43bee1b4603a7aded8f21689e90bca",
  "details": {
    "parent_model": "",
    "format": "gguf",
    "family": "qwen3moe",
    "families": [
      "qwen3moe"
    ],
    "parameter_size": "30.5B",
    "quantization_level": "Q4_K_M"
  },
  "expires_at": "2026-12-03T07:31:37.26864086Z",
  "size_vram": 18866430279,
  "context_length": 4096
}
NAME                          ID              SIZE     PROCESSOR    CONTEXT    UNTIL
qwen3-coder:30b-a3b-q4_K_M    06c1097efce0    18 GB    100% GPU     4096       9 minutes from now

{
  "memory_total_bytes": 103079215104.0,
  "memory_used_bytes": 19373547520.0,
  "utilization_ratio": 0.0,
  "temperature_celsius": 29.0,
  "power_watts": 5.978,
  "clock_hertz": 606000000.0
}
PASS: qwen3-coder:30b-a3b-q4_K_M; basic output and GPU residency verified
=== PULL llama3.1:70b-instruct-q4_K_M ===
pulling manifest
pulling de20d2cf2dc4 0.0%
pulling de20d2cf2dc4 6.7%
pulling de20d2cf2dc4 13.4%
pulling de20d2cf2dc4 20.2%
pulling de20d2cf2dc4 26.9%
pulling de20d2cf2dc4 33.5%
pulling de20d2cf2dc4 40.3%
pulling de20d2cf2dc4 46.9%
pulling de20d2cf2dc4 53.8%
pulling de20d2cf2dc4 60.7%
pulling de20d2cf2dc4 67.3%
pulling de20d2cf2dc4 74.1%
pulling de20d2cf2dc4 81.0%
pulling de20d2cf2dc4 87.7%
pulling de20d2cf2dc4 94.3%
pulling 948af2743fc7 0.0%
pulling 0ba8f0e314b4 0.0%
pulling 56bb8bd477a5 0.0%
pulling 4bde18c49e43 0.0%
verifying sha256 digest
writing manifest
success
{
  "name": "llama3.1:70b-instruct-q4_K_M",
  "model": "llama3.1:70b-instruct-q4_K_M",
  "modified_at": "2026-12-03T07:30:01.381039382Z",
  "size": 42520412561,
  "digest": "711a9e8463afd8edd580debd3b5c521521ebe55ba95bb80d576f4149969e07c6",
  "details": {
    "parent_model": "",
    "format": "gguf",
    "family": "llama",
    "families": [
      "llama"
    ],
    "parameter_size": "70.6B",
    "quantization_level": "Q4_K_M",
    "context_length": 131072,
    "embedding_length": 8192
  },
  "capabilities": [
    "completion",
    "tools"
  ]
}
=== llama3.1:70b-instruct-q4_K_M: literal ===
{
  "model": "llama3.1:70b-instruct-q4_K_M",
  "created_at": "2026-12-03T07:30:14.147918857Z",
  "response": "{\"status\":\"ready\",\"count\":3}",
  "done": true,
  "done_reason": "stop",
  "total_duration": 12749830931,
  "load_duration": 10578646865,
  "prompt_eval_count": 28,
  "prompt_eval_cached_count": 0,
  "prompt_eval_duration": 367820000,
  "eval_count": 10,
  "eval_duration": 1799799000
}
Generation rate (short sample): 5.56 tok/s
PASS: literal
=== llama3.1:70b-instruct-q4_K_M: lookup ===
{
  "model": "llama3.1:70b-instruct-q4_K_M",
  "created_at": "2026-12-03T07:30:15.88390205Z",
  "response": "{\"code\": 22}",
  "done": true,
  "done_reason": "stop",
  "total_duration": 1724439573,
  "load_duration": 517326,
  "prompt_eval_count": 43,
  "prompt_eval_cached_count": 5,
  "prompt_eval_duration": 516847000,
  "eval_count": 7,
  "eval_duration": 1201567000
}
Generation rate (short sample): 5.83 tok/s
PASS: lookup
=== llama3.1:70b-instruct-q4_K_M: arithmetic ===
{
  "model": "llama3.1:70b-instruct-q4_K_M",
  "created_at": "2026-12-03T07:30:19.646451766Z",
  "response": "{\n  \"total\": 17,\n  \"remainder\": 2\n}",
  "done": true,
  "done_reason": "stop",
  "total_duration": 3752768170,
  "load_duration": 386020,
  "prompt_eval_count": 50,
  "prompt_eval_cached_count": 5,
  "prompt_eval_duration": 524126999,
  "eval_count": 17,
  "eval_duration": 3221549000
}
Generation rate (short sample): 5.28 tok/s
FAIL: arithmetic
OPEN: Arithmetic model-quality test remains failed
{
  "name": "llama3.1:70b-instruct-q4_K_M",
  "model": "llama3.1:70b-instruct-q4_K_M",
  "size": 43490192916,
  "digest": "711a9e8463afd8edd580debd3b5c521521ebe55ba95bb80d576f4149969e07c6",
  "details": {
    "parent_model": "",
    "format": "gguf",
    "family": "llama",
    "families": [
      "llama"
    ],
    "parameter_size": "70.6B",
    "quantization_level": "Q4_K_M"
  },
  "expires_at": "2026-12-03T07:40:19.647575466Z",
  "size_vram": 43490192916,
  "context_length": 4096
}
NAME                            ID              SIZE     PROCESSOR    CONTEXT    UNTIL
llama3.1:70b-instruct-q4_K_M    711a9e8463af    43 GB    100% GPU     4096       9 minutes from now

{
  "memory_total_bytes": 103079215104.0,
  "memory_used_bytes": 43961184256.0,
  "utilization_ratio": 0.0,
  "temperature_celsius": 35.0,
  "power_watts": 6.119,
  "clock_hertz": 600000000.0
}
PASS: llama3.1:70b-instruct-q4_K_M; basic output and GPU residency verified
PASS: Both AMD basic-output and residency tests; no pod restart
```

## Controller and repository checks
Source: Pasted text(20261203-075944).txt; SHA-256 2a744ff9817c2109200888d252239a54c3bb649feaf819158fff760446a8985a; lines 1-43.
```text
=== VERIFY REPOSITORY AND CONTROLLER ===
.venv/bin/python scripts/controller-preflight.py --scope core
PASS repository virtual environment /Users/dbuddenbaum/dvlp/Kalaxy3/infrastructure/k3s-homelab/.venv
PASS uv 0.11.32 (darwin-amd64)
PASS uv binary SHA-256 07653d52bc37cecadab5f968aebc27dd5cd0a485c20d9adbff147ba268698bae
PASS uvx binary SHA-256 1f3ed6259d6c02e466dc49c6d5c57c1ab24e510cc7f611a06b277779cf4c8544
PASS Python 3.12.4
PASS ansible-core 2.18.7
PASS ansible.posix 1.6.2
PASS community.general 10.3.0
PASS kubernetes.core 5.1.0
PASS SSH host trust 8 nodes
PASS SSH authentication is configured for noninteractive mode
Kalaxy3 controller preflight (core): PASS
PASS Kubernetes Python adapter imports

playbook: playbooks/amd-hardware-enablement.yml

playbook: playbooks/amd-local-storage.yml

playbook: playbooks/k3s-worker-admission.yml

playbook: playbooks/amd-gpu.yml

playbook: playbooks/gpu-telemetry.yml

playbook: playbooks/ollama-amd.yml

playbook: playbooks/amd-worker-release.yml

playbook: playbooks/kubecost-calibration-only.yml

playbook: playbooks/prerequisites.yml
PASS dashboard identity and sidecar ConfigMap
PASS 32 panel queries match the repository contract
PASS Longhorn and Kubecost require live results
Kalaxy3 Grafana operations dashboard validation: PASS
PASS recording and alert mutation negative tests
PASS PrometheusRule identity and selection labels
PASS two SLO recording rules and three actionable alerts
Kalaxy3 Grafana operations alert validation: PASS
=== CREATE REVIEWABLE EVIDENCE CANDIDATE ===
PASS: Candidate evidence prepared: /Users/dbuddenbaum/Downloads/kalaxy3-amd-publication-candidate.json
```