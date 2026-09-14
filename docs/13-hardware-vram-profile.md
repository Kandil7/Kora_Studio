# 13 — Hardware / VRAM Profile

> Extracted from v1.0 monolith. Cross-reference with v1.1 additions (docs/28-34, contracts/).

## Baseline
- GPU: NVIDIA Quadro RTX 5000 Laptop GPU
- Architecture: Turing
- VRAM: 16 GB
- Compute capability: 7.5

## Policy
Hardware is a first-class constraint. It influences workflow eligibility, concurrency, resolution, frame count, offload and fallback.

Default:
```text
Heavy GPU concurrency = 1
Quality profile = BALANCED
```

## Profiles
- SAFE: maximum headroom.
- BALANCED: default production.
- QUALITY: highest validated settings.

## OOM
`OOM → lower resolution → lower frames → stronger offload if supported → degraded retry → fail.`

## Benchmark gate
A model/workflow becomes production-ready only after target-hardware evidence covering VRAM peak, runtime, quality, failure rate and repeatability.

## Important distinction
The hardware baseline is confirmed by the conversation. Exact measured VRAM peaks, temperatures and model runtimes are not confirmed and must be benchmarked.
