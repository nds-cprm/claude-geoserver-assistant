# Upgrade notes, 2.27 onwards

Source: `doc/en/user/installation/upgrade2.md` and `upgrade3.md` in the GeoServer repository (read December 2026). Re-read them for the exact target version.

## Procedure

1. List version and modules of the old instance (`geoserver_api.py about`). Every extension must exist for the target version.
2. Run `check` and keep the JSON as baseline.
3. Stop writes, copy the data directory (and dump any database used by GeoFence, jdbcconfig or JDBC security).
4. Start the new version on the copy, in staging. Read the log from the first line: a missing extension shows up as unreadable configuration.
5. Run `check`, compare, and look at representative raster and labelled layers side by side.
6. Clear the tile cache of layers whose rendering changed.
7. Switch over. Keep the old data directory untouched until the new version is accepted: rollback means going back to that copy.

Skipping lines (2.27 to 3.0) may work in one go; if it fails, go through 2.28 first.

## 2.27
- Content-Security-Policy enabled by default; check the proxy base URL before upgrading.
- FreeMarker templates cannot call methods of sensitive classes: test custom GetFeatureInfo templates.
- New catalog loader. If startup deadlocks: `GEOSERVER_DATA_DIR_LOADER_ENABLED=false`.
- GeoFence's embedded H2 changed file format. H2 is discouraged there: move to PostgreSQL/PostGIS.

## 2.28
- **Java 17 minimum.**
- ImageN replaces JAI: JAI options leave the UI, `USE_JAI_IMAGEREAD` becomes `USE_IMAGEN_IMAGEREAD` (REST still accepts the old name). Re-test raster layers.

## 3.0
- **Tomcat 11** (Jakarta Servlet 6.1); Java 17 or 21. In-house extensions must be rebuilt for `jakarta.*`.
- Now extensions: WCS 1.0, WCS 1.1, WorldImage, ArcGRID.
- H2 data store removed: migrate those layers first.
- Log location only through `GEOSERVER_LOG_LOCATION`.
- NetCDF no longer uses `.idx` files or an index database.
- OAuth2 and Keycloak community plugins replaced by the OIDC extension. Prepare the new login on staging and keep a local admin that works.
- GeoFence: PostgreSQL/PostGIS only; the file is `geofence-datasource.properties` (was `geofence-datasource-ovr.properties`) with no bundled default; delete the old `security/auth/geofence` provider directory first; `*Any` REST filters renamed to `*Default`.

## 3.0.2 (and 2.28.6, 2.27.7 for the first item)
- `X-Forwarded-For` is trusted only from loopback unless `GEOSERVER_TRUSTED_PROXIES` is set. A customized `web.xml` needs the new `Remote IP Resolution` filter.
- WCS reads overviews by default when no policy was saved, so output pixels of scaled requests change.
