# GeoServer repositories

| Repository | Use it for |
|---|---|
| `geoserver/geoserver` | core, official extensions (`src/extension`), community modules (`src/community`), user and developer docs (`doc/en`), OpenAPI files (`doc/en/api/1.0.0`) |
| `geotools/geotools` | data stores, rendering, CRS, filters, SLD/CSS/YSLD parsing. Many "GeoServer" rendering and store bugs live here |
| `GeoWebCache/geowebcache` | tile layers, gridsets, seeding, blob stores |
| `geoserver/docker` | official image `docker.osgeo.org/geoserver` |
| `geoserver/geoserver-acl` | the ACL service used by the `acl` community module |
| `geoserver/geofence` | standalone GeoFence |
| `GeoNode/geonode-docker` | the GeoServer image GeoNode uses (`docker/geoserver`; branches such as `gs2.28.x`, `gs3.0.x`) |

## Matching versions

The versions are pinned in `src/pom.xml`: `revision` (GeoServer), `gt.version` (GeoTools), `gwc.version` (GeoWebCache). Read them there and check out the matching line in the other repositories; do not pair `main` of one with a stable branch of another.

Branch layout: `main` (next version), `3.0.x`, `2.28.x`, `2.27.x`, plus one branch per patch release (`3.0.3.x`) and one tag per release (`3.0.3`).

## Forks

```bash
git clone https://github.com/<user>/geoserver.git && cd geoserver
git remote add upstream https://github.com/geoserver/geoserver.git
git fetch upstream && git checkout -b <topic> upstream/main
```
Ask which fork to use. Never create forks, push or open PRs without explicit go-ahead.
