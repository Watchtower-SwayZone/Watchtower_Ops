=====================================================================
SWAYZONE DUAL-CCD PROCESS AFFINITY AND TARGETING GUIDELINES
=====================================================================
For Ryzen 9 9950X3D asymmetric topology:
- CCD0 (Cores 0-15 / Threads 0-15) features stacked 3D V-Cache (latency-sensitive gaming/sims).
- CCD1 (Cores 16-31 / Threads 16-31) operates at higher clock speeds (raw throughput compute).

Process Lasso Affinity Masks (Hexadecimal):
- Bind to CCD0 only (Cores 0-15): 0x0000FFFF
- Bind to CCD1 only (Cores 16-31): 0xFFFF0000
- Bind to All Cores (0-31):         0xFFFFFFFF

OBS & Streaming Optimization:
- Keep your Game bound exclusively to CCD0 (0x0000FFFF).
- Bind OBS Studio, browser overlays, and Discord daemons strictly to CCD1 (0xFFFF0000).
- This completely bypasses Inter-CCD Infinity Fabric latency tax.
=====================================================================
