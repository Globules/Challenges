# Helios Cold Storage — Intigriti CTF Challenge

A self-contained web challenge built around legacy PKZIP / ZipCrypto key reuse.

## Intended solve path

The portal exposes several retained PKZIP packages. Only two are part of the intended path:

1. **CAD Exports — 2026-08-14** → `cad-exports-2026-08-14.pkzip`
2. **Cold Storage Backup** → `backup.pkzip`

Both archives are shown in the UI as **Created by: `admin`**. Every decoy archive has a different creator. This is the intended clue that the same legacy ZIP protection may have been reused.

The CAD archive contains a stored STEP file:

```text
assembly/oxidizer_manifold_rev_c.step
```

ISO 10303-21 STEP files start with predictable bytes:

```text
ISO-10303-21;
HEADER;
```

That gives enough known plaintext for `bkcrack` to recover the ZipCrypto internal keys from the CAD archive.

Those recovered keys are then reused **directly against `backup.pkzip`**. There is no nested ZIP in the intended path. Decrypting the Cold Storage Backup exposes:

```text
flag.txt
```

## Build and run

```bash
docker build -t pkzip .
docker run --rm -p 80:80 pkzip
```

Open:

```text
http://127.0.0.1/
```

## Organizer health check

```bash
cd solve
./solve.sh http://127.0.0.1
```

The health check:

1. downloads the CAD export and Cold Storage Backup;
2. creates the known STEP header;
3. recovers ZipCrypto keys from the CAD export with `bkcrack`;
4. reuses those keys directly on `backup.pkzip`;
5. extracts and prints `flag.txt`.

## Challenge files

```text
.
├── Dockerfile
├── README.md
├── flag.txt
├── solve/
│   └── solve.sh
└── src/
    ├── server.py
    ├── data/
    │   ├── backup.pkzip
    │   ├── cad-exports-2026-08-14.pkzip
    │   ├── flight-telemetry-028.pkzip
    │   ├── legacy-facilities-maps.pkzip
    │   ├── materials-lab-batch-19.pkzip
    │   ├── supplier-handover-2025.pkzip
    │   └── thermal-sim-exports.pkzip
    └── static/
        ├── app.js
        └── style.css
```

## Organizer flag

```text
INTIGRITI{7c9d134e-6b21-4a8f-93d5-e2f047ab816c}
```
