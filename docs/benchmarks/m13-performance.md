# M13 performance validation — CPU and NVIDIA CUDA

Measurements collected on 2026-12-05. These are development validation results on one workstation, not minimum hardware requirements or a maximum-client-capacity claim.

## Environment and methodology

- Ubuntu 24.04.4 LTS, ROS 2 Jazzy, Python 3.12; AMD Ryzen Threadripper 1920X (12 physical cores, 24 logical CPUs), 62 GiB usable RAM.
- NVIDIA RTX 2060, 6,144 MiB VRAM, driver 595.112.07; CUDA wheel runtime 13.0. CPU PyTorch 2.14.0+cpu; GPU PyTorch 2.14.0+cu130 and Torchvision 0.29.0+cu130.
- Two independent ESP32-CAM monitoring streams. Operator-reported intended camera settings: Monitor 01 XGA (1024 x 768), Monitor 02 VGA (640 x 480), nominal frame interval 3 s. The different resolutions are intentional. The initial endurance test used an earlier, lower-resolution configuration on the first client.
- The isolated GPU checkout used the same application model; CPU and CUDA microbenchmarks reported the same model SHA-256 (`fb95ca23b71f4a9ffad6292007609e22ce8fcc35ea2df6a8dc8d2d546954a716`).
- Resource samples were taken from the monitoring systemd user unit at approximately 30 s intervals. Host CPU is calculated as the change in cumulative CPU time divided by elapsed wall time, expressed as percent of one logical CPU. Dividing by 24 gives the fraction of total logical CPU capacity. Host memory is cgroup memory, not a sum of process RSS; separate Web UI and browser are excluded. Reported peak is the highest recorded service-lifetime memory peak, not necessarily a peak that occurred within the sampling window.
- GPU card statistics were sampled approximately once per second; these include desktop and other applications. Per-process VRAM snapshots were matched to the two vision detector PIDs.

## Endurance and active monitoring

| Metric | Preliminary CPU endurance | Intended CPU configuration | CUDA configuration |
| --- | ---: | ---: | ---: |
| Duration | 60 min | 15 min | 15 min |
| Resource samples | 121 | 31 | 31 |
| Active CPU, mean (% of one logical CPU) | 25.68 | 26.76 | 6.44 |
| Active CPU, maximum interval average (%) | 31.35 | 27.90 | 6.78 |
| Active CPU, minimum interval average (%) | 2.76 | 25.72 | 4.66 |
| Average host memory (MiB) | 1363.91 | 1345.40 | 2785.63 |
| Minimum sampled memory (MiB) | 1354.19 | 1344.18 | 2783.68 |
| Maximum sampled memory (MiB) | 1380.80 | 1346.56 | 2786.78 |
| Recorded service memory peak (MiB) | 1414.99 | 1384.27 | 2814.39 |
| Service invocation changes | 0 | 0 | 0 |

Each series retained the same invocation ID and reported active state at its sampling points. The preliminary CPU test showed declining CPU usage toward the end; per-frame evidence was unavailable, so continuous delivery by both clients over that entire hour cannot be established from the archive. It is an endurance baseline, not a matched comparison with the later tests.

In the matched 15-minute tests, active CPU decreased by about 75.9% with CUDA, while mean host memory increased by about 107%. Active monitoring consumed approximately 1.115% and 0.268% of total logical CPU capacity, respectively. CPU and CUDA memory ranges were narrow (2.39 and 3.10 MiB). This does not establish leak-free long-term operation.

A separate 30 s idle CPU measurement gave 2.67% for CPU and 2.81% for CUDA. Initial idle host memory was 1324.33 and 1890.71 MiB respectively. The earlier CPU idle reading of approximately 27% was not reproduced; subsequent per-process measurements and source inspection showed event-driven vision processing with minimal idle CPU activity. Models and worker resources can remain resident after sessions end. No persistent idle-inference defect was established.

Both matched tests had recurring Telegram polling connection errors (90 CPU, 89 CUDA entries in the collected journals); no tight retry loop or backend exit was observed. Telegram delivery and recovery were tested separately by the operator. These resource tests do not establish online Telegram delivery or measure notification latency.

## Supplementary camera topic observations

Short ROS topic measurements, separate from the endurance and resource collection windows:

| Metric | Monitor 01 | Monitor 02 |
| --- | ---: | ---: |
| Configured resolution (operator-reported) | XGA | VGA |
| Observed rate (FPS) | 0.333 | 0.333 |
| Minimum / maximum arrival interval (s) | 2.936 / 3.086 | 2.972 / 3.032 |
| Interval standard deviation (ms) | 36.50 | 16.13 |
| Average serialized message size (KB) | 26.62 | 12.48 |
| Minimum / maximum size (KB) | 26.54 / 26.68 | 12.44 / 12.55 |
| Size samples | 10 | 10 |

At the nominal one-frame-per-three-seconds rate, the combined image message throughput is approximately 13.03 KB/s (104.3 kbit/s, decimal units). ROS message metadata is included; HTTP, Wi-Fi, DDS transport overhead and other messages are excluded. This is not a storage requirement or direct measurement of network-link throughput. No frame gap beyond the reported maxima was observed in the short rate samples, but complete per-frame logs were unavailable for the extended runs. Resolution was reported by the operator, not independently decoded in the collected evidence.

## Isolated model benchmark

One model process at a time, batch size 1, requested model image size 640, FP32 (`half=False`), deterministic synthetic JPEGs (quality 85), 10 warmups and 100 measured predictions per resolution/device. Wall time includes JPEG decoding and the prediction call, with CUDA synchronization; internal inference time is reported by Ultralytics. CPU and GPU logs reported matching JPEG sizes (595002 and 232759 bytes) and identical model hashes. These synthetic images are much larger than the typical ESP32 payloads and are not an accuracy dataset. Repeated `half` deprecation warnings may contribute to prediction-call overhead.

| Metric | CPU XGA | CUDA XGA | CPU VGA | CUDA VGA |
| --- | ---: | ---: | ---: | ---: |
| Mean prediction (ms) | 53.83 | 27.87 | 46.48 | 22.99 |
| Median (ms) | 54.23 | 27.67 | 45.41 | 22.99 |
| P95 (ms) | 60.40 | 29.35 | 52.11 | 23.91 |
| Internal inference mean (ms) | 32.19 | 3.74 | 29.30 | 3.75 |
| Sequential prediction rate (FPS) | 18.58 | 35.88 | 21.51 | 43.50 |

CUDA reduced complete prediction latency by 48.2% (XGA) and 50.5% (VGA), and internal inference time by factors of 8.61 and 7.81. These results do not include camera acquisition, transport, ROS queueing, fault buffering or printer response. Sequential prediction rate must not be extrapolated to supported client capacity.

## GPU card and process measurements

896 card-wide samples during the active CUDA run:

| Metric | Mean | Minimum | Maximum |
| --- | ---: | ---: | ---: |
| GPU utilization (%) | 0.74 | 0 | 8 |
| GPU memory-controller utilization (%) | 0.031 | 0 | 1 |
| Total VRAM occupied (MiB) | 843.64 | 805 | 940 |
| Temperature (C) | 51.07 | 45 | 55 |
| Card power (W) | 47.41 | 46.44 | 48.11 |

Each vision process reported 212 MiB of GPU memory (424 MiB combined) before and after the active run. Both disappeared from the GPU process listing after backend shutdown. These allocations establish production-process GPU use; the isolated benchmark separately confirms actual CUDA prediction execution. Card-wide power and utilization are not attributable solely to the application, and short inference bursts can be missed by one-second sampling. The isolated PyTorch allocator values of 37.84 MiB allocated / 80 MiB reserved are not the full process VRAM footprint.

## Deployment decision and evidence boundaries

CPU remains the default installer profile. Optional NVIDIA CUDA was manually validated on this workstation; see [optional NVIDIA CUDA deployment](../installation.md#8-optional-nvidia-cuda-deployment-manual). No automatic CUDA installer or support for other GPU platforms is claimed. The operator reported successful two-client physical and GPU functional tests. Resource archives alone do not independently establish each printer-control scenario or every frame and fault outcome. Maximum client capacity, camera-to-fault latency, long-duration GPU stability, pristine OS compatibility and detection accuracy are outside these performance measurements.

Evidence retained privately: the preliminary CPU archive, intended CPU archive, CUDA archive, isolated CPU/CUDA inference outputs and supplementary idle/topic console measurements. This report contains aggregate results only; raw logs, local paths, private runtime data and camera images should not be committed without review.
