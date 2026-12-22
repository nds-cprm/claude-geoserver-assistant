# Exploration guide

Paths are relative to `src/` and were checked on `main` (3.1-SNAPSHOT, December 2026). On other branches, confirm with `git ls-tree` or the inventory: WMS and WFS were split into several modules over time.

## Request flow

- **OGC services**: servlet filters (security chain) → `ows/.../org/geoserver/ows/Dispatcher.java` → KVP parsers or XML readers → service bean (WMS, WFS, WCS) → `Response` that encodes the result. `DispatcherCallback` hooks into each phase.
- **REST**: Spring MVC controllers in `rest`, `restconfig*` and `gwc-rest`, writing to the catalog.
- **Catalog**: `main/.../org/geoserver/catalog` (`Catalog`, `*Info` objects, `ResourcePool` caching stores and schemas). Access control wraps it with a secured catalog that asks a `ResourceAccessManager`.
- **Persistence**: XStream XML files in the data directory through the resource store in `platform`.

## Subsystems

| Subsystem | Modules |
|---|---|
| Platform, extension lookup, resource store | `platform` |
| Dispatcher and OWS framework | `ows` |
| Catalog, configuration, data security | `main` |
| Authentication, LDAP, JDBC security | `main` (package `org.geoserver.security`), `security`, `extension/security`, `extension/authkey` |
| WMS | `wms-core`, `wms1_1`, `wms1_3`, `wms-gml` |
| WFS | `wfs-core`, `wfs1_x`, `wfs2_x` |
| WCS | `wcs`, `wcs2_0`; WCS 1.0/1.1 in `extension/wcs` |
| Tiles | `gwc`, `gwc-rest` |
| REST configuration | `rest`, `restconfig`, `restconfig-wms`, `-wfs`, `-wcs`, `-wmts` |
| Admin UI (Wicket) | `web`, `theme` |
| OGC APIs | Features in `extension/ogcapi`; Tiles, Maps, Styles, Coverages, Processes and others in `community/ogcapi` |
| Styling languages | `extension/css`, `extension/ysld`, `extension/mbstyle` |
| Authorization engines | `extension/geofence`, `community/acl` |

## Common extension points

| Goal | Type to implement |
|---|---|
| New GetMap format | `GetMapOutputFormat` (often with `RenderedImageMapResponse`) |
| New GetFeature format | `WFSGetFeatureOutputFormat` |
| New GetFeatureInfo format | `GetFeatureInfoOutputFormat` |
| Observe or change any OWS request | `DispatcherCallback` |
| Change GetMap rendering | `GetMapCallback` |
| Rewrite generated URLs | `URLMangler` |
| Custom data authorization | `ResourceAccessManager` |
| Custom authentication | `GeoServerSecurityProvider` |
| Code at startup, reload or shutdown | `GeoServerInitializer`, `GeoServerLifecycleHandler` |
| New style language | `StyleHandler` |
| WPS process | annotated bean, see `doc/en/developer/programming-guide/wps-services` |
| New vector or raster source | GeoTools `DataStoreFactorySpi` / `Format`, not GeoServer |
