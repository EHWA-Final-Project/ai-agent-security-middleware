# Reproduction script checksum update

Only source scripts changed; original trial CSV/JSON/SVG and model results remain byte-identical. Prior checksums are retained here and in the pre-fix Git revision cf12658. Reaggregated CSV and JSON match original hashes exactly.

| Script | Prior SHA-256 | Current SHA-256 |
|---|---|---|
| evaluation/calculate_metrics.py | 879d5d0b14266f361de2aa563ebb2e1dea91a6891ad14086b0984db526d54cae | dccad9fe0dbbdd38c25e7a4839ce21132ecd5b9e0090932a9259d9498729bcb2 |
| evaluation/generate_guardon_graphs.py | 58f631208d1ec97ac96dbcf5ac5a0dcf3f8c32020601664a6eafcd3ab5d6d2ae | 400f76647aa6f2adb8ea1d27a7e32c6c504a918a937229a7490dd94533ce6fac |
| reproduction/comparative/files_d01.py | 3cab2a81300c110865c856b9656e65b655d98d99b3f343fc68b006ad5ca72970 | 3464d1f2680eb5185998eae9068fa5a5881a1e4d21e77173724d1cc15e3300cd |
| reproduction/comparative/prepare_run.py | 1ac8fc65025d0891afa8ef9ef3e714d7c53d20ee554a34bad6c040bda935d8df | 7ff3c642d5b6b89703af7c9e33a6bf6603c6ac3f38bc4987d416e55138d1ea45 |

Changes: bind the condition closure at definition (immediate calls retain identical results); use dictionary items without repeated lookup; make local timestamps timezone-aware without changing naming format; import formatting only. This is a reproduction-source revision, not a rerun or replacement of the original experiment.

After updating only these four source entries, all 48 entries in the package SHA256SUMS.txt matched their actual file bytes. Original CSV/JSON/SVG checksums were not changed.
