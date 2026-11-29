# Client Data Extraction

CMaNGOS needs extracted data from a matching WoW TBC 2.4.3 build 8606 client.

Build the lightweight extractor image:

```bash
EXTRACTOR_BUILD_JOBS=1 ./scripts/compose.sh --profile tools build extractors
```

Run extraction:

```bash
./scripts/extract-client-data.sh /path/to/independently-supplied-2.4.3-client
```

The client is mounted read-only. Extraction writes temporary files inside the
container and copies the final output into this repo.

By default the script skips mmaps and the server config disables mmap
pathfinding. This keeps the first local bring-up fast and memory-friendly. To
generate mmaps later, set:

```bash
EXTRACT_MMAPS=1
MMAP_THREADS=2
ENABLE_MMAPS=1
```

Output goes to:

```text
data/dbc/
data/maps/
data/vmaps/
data/mmaps/
```

These folders are ignored by git.
