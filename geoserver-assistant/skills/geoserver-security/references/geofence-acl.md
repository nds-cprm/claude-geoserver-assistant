# GeoFence and GeoServer ACL

## GeoFence

- `geofence`: client of an external GeoFence. `geofence-server`: engine embedded in GeoServer. Do not install both blindly; read the installation page for the version.
- Use PostgreSQL/PostGIS. H2 is discouraged since 2.27 and gone in 3.0.
- Database file: `<data dir>/geofence/geofence-datasource-ovr.properties` in 2.x, `geofence-datasource.properties` in 3.x (or `GEOFENCE_DATASOURCE_FILE`). In 3.x, startup fails when it is missing.

Rules are ordered by `priority` and evaluated top to bottom. `ALLOW` and `DENY` end the search; `LIMIT` adds a restriction (area, catalog mode) to a later `ALLOW`. For users with several roles, results for each role are combined, so test with a real user. Put specific rules above generic ones and end with an explicit default.

REST (`/rest/geofence`, administrators only, `geofence-server`):

| Path | Verbs |
|---|---|
| `rules`, `rules/count`, `rules/id/{id}` | GET, POST; item: GET, POST (update), DELETE |
| `adminrules`, `adminrules/id/{id}` | workspace administration |
| `batch/exec` | POST several operations at once |

```json
{"Rule": {"priority": 10, "roleName": "ROLE_INTERNAL", "service": "WMS", "workspace": "internal", "layer": "wells", "access": "ALLOW"}}
```
Omitted fields mean "any": a rule with only `access` applies to **everything**. Inserting in the middle shifts priorities, so list rules again before the next change.

`ruleCache/invalidate` (PUT) clears the client's cache. If a change has no effect, check the cache before writing more rules.

IP rules need the real client address: set `GEOSERVER_TRUSTED_PROXIES` behind a proxy.

## GeoServer ACL

Community module plus a separate service (`geoservercloud/geoserver-acl` image). Configuration by environment: `GEOSERVER_ACL_CLIENT_BASEPATH`, `GEOSERVER_ACL_CLIENT_USERNAME`, `GEOSERVER_ACL_CLIENT_PASSWORD`. At startup GeoServer waits for the service (`GEOSERVER_ACL_CLIENT_INITTIMEOUT`, 5 s by default). `geoserver.acl.enabled=false` turns the plugin off: then the built-in rules decide, and by default those are open. An example composition is in `src/community/acl/assembly/compose.yml`.
