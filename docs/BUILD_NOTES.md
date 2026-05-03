# Build Notes

CMaNGOS is a large C++ build. Running the compile with unrestricted parallelism can exhaust memory on a workstation.

This repo defaults to:

```text
BUILD_JOBS=2
PCH=0
```

Use these values for the first successful build. Increase `BUILD_JOBS` only after the baseline build is proven stable.

For very constrained machines:

```text
BUILD_JOBS=1
PCH=0
```

The build can still take several minutes. Prefer a slow successful build over a fast compile that forces the system into swap or kills the session.

