---
name: geoserver-rest-api
description: "This skill should be used when the user asks to \"use the GeoServer REST API\", \"create a workspace or datastore via REST\", \"publish a layer in GeoServer\", \"publish a PostGIS table\", \"upload a shapefile or GeoTIFF to GeoServer\", \"script GeoServer\", \"list broken layers\", \"reload the GeoServer catalog\", \"automate GeoServer configuration\" or \"use gsconfig/geoserver-rest\", for GeoServer 2.27, 2.28 and 3.x. Also triggers on equivalent requests in Portuguese, such as \"usar a API REST do GeoServer\", \"publicar camada no GeoServer\", \"publicar tabela do PostGIS no GeoServer\", \"criar workspace pela API\", \"listar camadas quebradas\", \"recarregar o catálogo do GeoServer\", or in Spanish, such as \"publicar una capa en GeoServer\", \"usar la API REST de GeoServer\"."
metadata:
  version: "0.1.0"
---

# Using the GeoServer REST API

Respond in the language the user writes in (e.g. Portuguese, Spanish, English); keep code, commands, property names and file names unchanged.

Query and automate GeoServer (`/rest`) and GeoWebCache (`/gwc/rest`).

## 1. Establish the target

1. Base URL with context path (`http://localhost:8080/geoserver`) and version (`about`).
2. Credentials come from environment variables the user sets: `GEOSERVER_URL`, `GEOSERVER_USER`, `GEOSERVER_PASSWORD`. Never ask for a password in chat, and never write one to a file, command line or reply.
3. Reachability: test one read call. If the instance is not reachable from here (internal network, VPN), deliver the commands for the user to run.
4. Is this GeoServer managed by GeoNode? Then publish, delete and set permissions through GeoNode; use this API for reading, styles and diagnosis.

## 2. Bundled client

No dependencies. Reads are free; every write refuses to run without `--yes`. Store passwords are masked in the output.

```bash
G="python3 ${CLAUDE_PLUGIN_ROOT}/skills/geoserver-rest-api/scripts/geoserver_api.py"
$G about                                           # versions and modules
$G get workspaces/geology/datastores/pg.json
$G check --workspace geology --only-broken         # GetMap on every layer
$G backup --out ./before styles                    # copy data-dir files before a change
$G request POST workspaces/geology/datastores/pg/featuretypes ft.json --yes
$G upload geology faults faults.zip --yes          # .zip shapefile, .gpkg, .tif
$G style geology lithology lithology.sld --yes
$G gwc-truncate geology:lithology --yes
$G reload --yes
```

`check` sends one small GetMap per layer: on an instance with thousands of layers or slow stores, limit it with `--workspace` or `--max` and prefer quiet hours. It proves the layer renders, not that it looks right.

## 3. Writing

1. State what will change (workspace, store, layer, style, file) and get an explicit go-ahead. Deletions are confirmed separately.
2. Save the current state first: `get` the object to a file, or `backup` its files. Do not send a masked (`***`) copy back: it would overwrite the real password. To change a store, send only the fields that change.
3. Try one object, check it, then batch.

Order for a new layer: workspace → store → feature type or coverage (creates the layer) → style → assign the default style → check → seed if needed. Payloads are in `references/endpoints.md`.

Dangerous parameters, always spelled out to the user:
- `recurse=true` on a workspace, store or style deletes or detaches everything below it;
- `purge=all` on a coverage store **deletes the raster files**; `purge=true` on a style deletes the file;
- `PUT .../file.shp` on an existing store appends to or replaces its data (`update=overwrite`);
- `DELETE /rest/resource/...` works recursively on directories.

`reset` drops store and schema caches (use it after a table changed); `reload` re-reads the whole catalog from disk (use it after files changed). Both slow the server for a while; `reload` is rarely needed after REST calls. For a single changed table prefer `POST .../datastores/{store}/reset` or `.../featuretypes/{name}/reset`.

## 4. Deliverables

One-off: the exact request as `curl` and Python, with the expected status. Automation: an idempotent script that reads credentials from the environment, checks existence before creating (`quietOnNotFound=true`), has a dry-run mode, logs changes and stops at the first unexpected status.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| `401` | wrong credentials, or the proxy strips `Authorization` |
| `403` | authenticated without the admin role; rule in `rest.properties` |
| `404` on something visible in the UI | wrong workspace, or a dot in the name read as a format: append `.json` |
| `405` | wrong verb: `POST` creates on the collection, `PUT` edits the item |
| `409` on ACL rules | `POST` with an existing rule or `PUT` with an unknown one |
| `415` | missing or wrong `Content-Type`, common with CSS, YSLD and SLD 1.1 |
| `500` "already exists" | object exists: check first |
| broken accents in a style | send `; charset=UTF-8`; without it GeoServer decodes with the JVM default |
| layer created but map empty | bounding boxes or SRS: recalculate (see `references/endpoints.md`) |
