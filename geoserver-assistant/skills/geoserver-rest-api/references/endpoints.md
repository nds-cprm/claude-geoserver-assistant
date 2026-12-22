# Endpoints and payloads

Checked against `doc/en/api/1.0.0/*.yaml` and the controllers on `main` (December 2026). For another version, open the same files on its branch or https://docs.geoserver.org/ .

## Catalog (`/rest`)

| Path | Verbs |
|---|---|
| `about/version`, `about/manifest`, `about/status`, `about/system-status` | GET |
| `settings`, `settings/contact`, `workspaces/{ws}/settings` | GET, PUT |
| `workspaces`, `workspaces/{ws}` | GET, POST / GET, PUT, DELETE (`recurse`) |
| `workspaces/{ws}/datastores/{ds}` | GET, PUT, DELETE (`recurse`) |
| `workspaces/{ws}/datastores/{ds}/{file\|url\|external}.{shp\|gpkg\|...}` | PUT (`configure`, `update`, `charset`, `filename`) |
| `workspaces/{ws}/datastores/{ds}/featuretypes` | GET (`list=configured\|available\|available_with_geom\|all`), POST |
| `workspaces/{ws}/datastores/{ds}/featuretypes/{ft}` | GET, PUT (`recalculate`), DELETE (`recurse`) |
| `workspaces/{ws}/coveragestores/{cs}` | GET, PUT, DELETE (`recurse`, `purge`) |
| `workspaces/{ws}/coveragestores/{cs}/{file\|url\|external}.{geotiff\|imagemosaic\|...}` | PUT create, POST harvest mosaic granules |
| `workspaces/{ws}/coveragestores/{cs}/coverages/{c}` | GET, PUT (`calculate`), DELETE |
| `layers/{ws}:{layer}` | GET, PUT, DELETE |
| `layergroups`, `workspaces/{ws}/layergroups` | GET, POST; item: GET, PUT, DELETE |
| `styles`, `workspaces/{ws}/styles` | GET, POST; item: GET, PUT, DELETE (`purge`, `recurse`) |
| `services/{wms\|wfs\|wcs\|wmts}/settings`, `services/{svc}/workspaces/{ws}/settings` | GET, PUT |
| `resource/{path}` | GET, HEAD, PUT, DELETE on data-directory files |
| `reset`, `reload` | POST, PUT |
| `imports` | importer extension |
| `urlchecks` | external URL checks |
| `security/acl/{layers\|services\|rest}`, `security/acl/catalog` | see the `geoserver-security` skill |

Add `quietOnNotFound=true` to existence checks so a 404 does not fill the log.

## Payloads

Workspace: `{"workspace": {"name": "geology"}}`

PostGIS store (have the user fill in the password in their own file or through an environment placeholder; prefer a read-only role or JNDI):
```json
{"dataStore": {"name": "pg", "connectionParameters": {"entry": [
  {"@key": "dbtype", "$": "postgis"},
  {"@key": "host", "$": "db"}, {"@key": "port", "$": "5432"},
  {"@key": "database", "$": "gis"}, {"@key": "schema", "$": "geology"},
  {"@key": "user", "$": "gs_reader"}, {"@key": "passwd", "$": "<set by the user>"},
  {"@key": "Expose primary keys", "$": "true"},
  {"@key": "validate connections", "$": "true"}
]}}}
```

Publish a table (`POST .../datastores/pg/featuretypes`):
```json
{"featureType": {"name": "lithology", "nativeName": "lithology", "title": "Lithology", "srs": "EPSG:4674", "projectionPolicy": "FORCE_DECLARED"}}
```
Projection policy: `FORCE_DECLARED` (native SRS missing or equivalent), `REPROJECT_TO_DECLARED`, `NONE`. `FORCE_DECLARED` does not reproject: with a wrong code the layer lands in the wrong place. Check native coordinates first.

SQL view: add `metadata.entry` with `@key` `JDBC_VIRTUAL_TABLE` to the feature type. Give every parameter a strict `regexpValidator`: view parameters are a SQL injection surface.

Default style (`PUT layers/geology:lithology`):
```json
{"layer": {"defaultStyle": {"name": "lithology", "workspace": "geology"}}}
```

Recompute bounds after data changed: `PUT .../featuretypes/lithology.json?recalculate=nativebbox,latlonbbox` with body `{"featureType": {"name": "lithology", "enabled": true}}`.

## Style media types

| File | Content-Type |
|---|---|
| SLD 1.0 | `application/vnd.ogc.sld+xml` |
| SLD 1.1 / SE | `application/vnd.ogc.se+xml` |
| CSS | `application/vnd.geoserver.geocss+css` |
| YSLD | `application/vnd.geoserver.ysld+yaml` |
| MBStyle | `application/vnd.geoserver.mbstyle+json` |
| SLD plus icons | `application/zip` |

Add `; charset=UTF-8`. `raw=true` stores the file as sent instead of re-encoding it.

## GeoWebCache (`/gwc/rest`)

| Path | Verbs |
|---|---|
| `layers`, `layers/{layer}` | GET; item: GET, PUT, DELETE |
| `seed.json`, `seed/{layer}.json` | GET running and pending tasks |
| `seed/{layer}.xml` | POST a `seedRequest` (`seed`, `reseed`, `truncate`) |
| `masstruncate` | GET supported types; POST `<truncateLayer><layerName>ws:layer</layerName></truncateLayer>` |
| `gridsets`, `diskquota`, `blobstores` | configuration |
| `reload` | POST |
