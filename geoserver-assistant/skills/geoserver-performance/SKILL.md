---
name: geoserver-performance
description: "This skill should be used when the user asks to \"make GeoServer faster\", \"tune GeoServer\", \"GeoServer is slow\", \"GeoServer out of memory\", \"configure GeoWebCache\", \"seed or truncate tiles\", \"configure control-flow\", \"tune the JVM for GeoServer\", \"optimize a GeoTIFF or mosaic for GeoServer\" or \"size GeoServer for production\", for GeoServer 2.27, 2.28 and 3.x. Also triggers on equivalent requests in Portuguese, such as \"GeoServer lento\", \"otimizar o GeoServer\", \"GeoServer sem memória\", \"configurar o GeoWebCache\", \"gerar tiles\", \"limpar o cache de tiles\", \"dimensionar o GeoServer\", or in Spanish, such as \"GeoServer lento\", \"optimizar GeoServer\", \"limpiar la caché de teselas\"."
metadata:
  version: "0.1.0"
---

# Performance: data, rendering, tiles, limits and JVM

Respond in the language the user writes in (e.g. Portuguese, Spanish, English); keep code, commands, property names and file names unchanged.

## Method

Measure, change one thing, measure again. Do not hand over a generic tuning list.

1. Get one slow request with its full URL (browser network tab, request log, monitoring extension) and time it three times.
2. Split the time:
   - same request directly on port 8080 and through the proxy: network and proxy;
   - small bbox and full extent: data volume;
   - with a trivial style: rendering;
   - the store's SQL under `EXPLAIN (ANALYZE, BUFFERS)`: database;
   - alone and with 10 parallel requests: concurrency.
3. Fix the largest part first. The usual order of gain is: data and indexes → scale-dependent styles → tiles → limits → JVM.

Load tests go to staging, or to production only with the user's agreement on time and intensity.

## Data

- Vector: a spatial database, not shapefiles, for busy layers. GiST index on the geometry in its native SRS, `ANALYZE`, index on fields used in style and layer filters, a primary key. Simplified tables or views for small scales.
- Store pool: `max connections` limits concurrent requests of that store. The sum over stores, workspaces and instances must stay below PostgreSQL's `max_connections`. Many stores pointing to one database: use a JNDI pool.
- Raster: tiled GeoTIFF with overviews; a mosaic for many files. Commands in `references/tuning.md`.

## Tiles

- Cache base layers and stable data. Do not cache data that changes hourly without a truncation step.
- Align clients to the gridset. With direct WMS integration, `tiled=true` and the response headers `geowebcache-cache-result` and `geowebcache-miss-reason` say whether the cache answered.
- Seeding grows fourfold per zoom level. Estimate tiles and disk first, seed low zooms only, let the rest fill on demand, and set a disk quota.
- After a data or style change truncate **that layer** (and groups that contain it), not everything.

```bash
G="python3 ${CLAUDE_PLUGIN_ROOT}/skills/geoserver-rest-api/scripts/geoserver_api.py"
$G gwc-status
$G gwc-seed geology:lithology --gridset EPSG:900913 --zoom 0-8 --threads 2 --yes
$G gwc-truncate geology:lithology --yes
```
Seeding competes with users for CPU and database connections: run it off-hours with few threads. Confirm before truncating large caches: rebuilding may take days.

## Limits

An unlimited server fails under one bad request. Set WMS memory, time and error limits, WFS maximum features, WPS limits, and install `control-flow`. Starting values are in `references/tuning.md`.

## JVM

- Start with a heap of 2-4 GB; more only if the heap is really used after GC. Same `-Xms` and `-Xmx`.
- Default G1 on Java 17/21 is a good start. Copying old flag lists causes harm: PermGen, CMS and `-XX:+UseParNewGC` no longer exist.
- `OutOfMemoryError: Java heap space`: find the request (huge WIDTH/HEIGHT, GetFeature in memory, many `FeatureTypeStyle`s) before raising the heap. Take `jcmd <pid> GC.heap_dump` or set `-XX:+HeapDumpOnOutOfMemoryError`; dumps contain data and credentials, so handle them as sensitive.
- Everything stuck with low CPU: `jcmd <pid> Thread.print` three times, 10 s apart. Threads waiting for the connection pool point to the database.

## Deliverable

A table with request, time before, change, time after, plus what was not measured.
