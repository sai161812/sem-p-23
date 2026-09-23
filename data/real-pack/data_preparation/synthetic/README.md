# Synthetic software-test pack

`manifest.json` is the exact PRD starter integration seed. It is deliberately text-only and contains invented English tokens. It is not Tirukkural evidence, a manuscript pack, or an image-backed demo pack.

Every synthetic runtime reading uses `data_status: synthetic`, `transcription_method: synthetic`, and `verification_status: synthetic`. Keep generated assets in this directory only, label them synthetic, and record their actual dimensions and hashes if they are added.

`full_test_pack/manifest.json` is a separate importable pack covering the PRD behavior suite with generated text-only cases. `test_cases.json` maps every PASS fixture and isolated EXPECTED-FAIL regression test. None of these files may be represented as historical data.
