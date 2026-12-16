# Catalog format 2 comparison

On 2026-12-15 the production format 2 layout passed 18 paired checks against
frozen format 1. Every pair had the same fingerprint for the entire ordered
public page, the same point record within that page and all 6,000 expected
application links. This measures a fresh SQL catalog with many relationships.
The [earlier layout study](blob-keys-2026-12-15.md) remains separate.

## Space

The values below are bytes for format 1 → format 2. All three rounds agreed.
SQLite counts allocated database pages excluding WAL and index pages from
`dbstat`. PostgreSQL measures the whole database including its fixed overhead
and sums main forks of public indexes. The application link index is part of
the index total. Compare formats within a backend.

| Adapter | IDs | Database | All indexes | Link index |
| --- | --- | ---: | ---: | ---: |
| sqlite | short | 528384 → 458752 (-13.2%) | 245760 → 208896 (-15.0%) | 114688 → 65536 (-42.9%) |
| sqlite | uuid | 856064 → 491520 (-42.6%) | 409600 → 233472 (-43.0%) | 258048 → 65536 (-74.6%) |
| melddb | short | 528384 → 458752 (-13.2%) | 245760 → 208896 (-15.0%) | 114688 → 65536 (-42.9%) |
| melddb | uuid | 856064 → 491520 (-42.6%) | 409600 → 233472 (-43.0%) | 258048 → 65536 (-74.6%) |
| postgres | short | 9500339 → 9623219 (+1.3%) | 688128 → 778240 (+13.1%) | 90112 → 81920 (-9.1%) |
| postgres | uuid | 9713331 → 9696947 (-0.2%) | 729088 → 827392 (+13.5%) | 90112 → 81920 (-9.1%) |

The narrower application index saved more space on SQLite, especially with
UUIDs. PostgreSQL used more index space overall despite the smaller link index.
The new catalog still maintains a unique public key and checks the full
identity tuple. Fewer application links can leave less room to offset those
extra indexes.

## Rates and read latency

Each value is the median paired change from format 1, followed by the range
over three rounds. Higher rates and lower latencies are better. See the
[raw results](catalog-formats-2026-12-15.json) for individual rows per second,
milliseconds, fingerprints, package versions, source hashes and service settings.

| Adapter | IDs | Setup rows/s | Links/s | stat ms | find ms |
| --- | --- | ---: | ---: | ---: | ---: |
| sqlite | short | -23.5% (-33.6% to +4.9%) | +0.8% (+0.3% to +12.4%) | -15.2% (-42.1% to +15.1%) | -18.1% (-23.8% to +32.6%) |
| sqlite | uuid | +16.7% (-32.2% to +43.3%) | +18.3% (+16.8% to +21.9%) | +42.6% (+6.9% to +65.8%) | +29.2% (+6.7% to +46.3%) |
| melddb | short | -27.1% (-33.7% to -12.5%) | +12.4% (+11.4% to +14.8%) | -0.4% (-14.8% to +95.5%) | -5.8% (-39.3% to +46.9%) |
| melddb | uuid | +25.8% (-9.7% to +27.6%) | +17.6% (+16.7% to +41.7%) | +33.9% (+4.3% to +66.9%) | +12.6% (-28.2% to +15.4%) |
| postgres | short | -5.8% (-17.3% to +15.1%) | -0.4% (-1.7% to +6.5%) | +4.9% (-31.0% to +26.5%) | -8.2% (-32.3% to +32.0%) |
| postgres | uuid | +10.2% (-16.0% to +13.1%) | -2.4% (-11.4% to +2.2%) | -5.3% (-16.6% to -4.6%) | +6.5% (-1.9% to +8.8%) |

Both SQLite adapters inserted UUID links faster in every round. UUID point
reads also took longer on both, and the direct SQLite UUID page was slower
in all three rounds. The MeldDB SQLite short-ID setup rate fell in every
round. PostgreSQL link rates varied around zero change. These small samples
support explicit local links where space matters. They give no general
throughput guarantee.

## Reproduction and scope

Run from MeldStore `58648e733f0587cf990185aa44186fecccb26457`
with local history containing format 1 `38b841eaa6b1b70799c471e324285f90c8b4b2bd`.
Use a fresh path, Docker and the committed uv lockfile.

```console
uv run --frozen --all-extras python -m tools.compare_catalog_formats --output .qualification/format2-compare
```

- The driver launches isolated Python interpreters with the respective
  installer, SQL fixture and reader. Each round uses a new catalog per
  treatment and reverses version order in round two. Both versions use the
  same pinned MeldDB and Python environment.
- Setup includes schema installation and bulk creation of 300 synthetic
  ready rows with mixed encoding descriptors. No payloads exist. The
  application writes 20 references per blob in six transactions of 1,000.
  Format 1 uses text references. Format 2 includes integer resolution in
  each transaction. These results combine layout and application FK choice.
- Each read is warmed once. The recorded latency is the median of five
  calls for one public `stat` or one ordered 300-record `find`. Runs are
  bounded to ten minutes overall and one minute per worker.
- Windows, Python 3.13.15, SQLite 3.53.1, and one loopback
  PostgreSQL 17 Docker service. Only synthetic inputs were used. The pinned
  provider emitted psycopg closure warnings. This test does not establish
  long-running memory behavior, payload performance or deployment capacity.
