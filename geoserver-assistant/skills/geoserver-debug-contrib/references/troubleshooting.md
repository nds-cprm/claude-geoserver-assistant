# Troubleshooting

## Test requests

```bash
GS=http://localhost:8080/geoserver; L=geology:lithology
curl -s "$GS/wms?service=WMS&version=1.3.0&request=GetCapabilities" | head -c 600
curl -s -D- -o map.png "$GS/wms?service=WMS&version=1.1.1&request=GetMap&layers=$L&styles=&srs=EPSG:4326&bbox=-50,-20,-40,-10&width=512&height=512&format=image/png"
curl -s "$GS/wfs?service=WFS&version=2.0.0&request=GetFeature&typeNames=$L&count=2&outputFormat=application/json"
curl -s "$GS/wfs?service=WFS&version=2.0.0&request=DescribeFeatureType&typeNames=$L"
```
If `map.png` is small and does not open, run `head map.png`: it is probably an XML error. For hand-written WFS XML, post to `/ows?strict=true` to get validation errors.

## Axis order

EPSG:4326 in WMS 1.3.0 uses lat,lon in `bbox` (parameter `crs`); WMS 1.1.1 uses lon,lat (parameter `srs`). In WFS 1.1/2.0, `urn:ogc:def:crs:EPSG::4326` is lat,lon and the short form `EPSG:4326` is lon,lat. The same holds for other geographic systems such as EPSG:4674. A map that is empty or rotated by 90 degrees is usually this. `CRS:84` avoids the doubt.

## Messages

| Message | Meaning | Check |
|---|---|---|
| `Could not find layer` / `Feature type ... unknown` | wrong name, disabled, or hidden by security | name with workspace; try as admin |
| `Unable to obtain connection` / `Cannot get a connection` | pool exhausted or database down | sessions in the database, pool size, slow queries |
| `No such attribute` / schema mismatch | the table changed | `reset` the feature type, then the style and layer attributes |
| `ForbiddenClassException` | XStream blocked a class | extension version differs from GeoServer; `GEOSERVER_XSTREAM_WHITELIST` only as a workaround |
| `UnsupportedClassVersionError` | Java too old | Java 17 for 2.28 and 3.x |
| `NoClassDefFoundError: javax/servlet` or `jakarta/servlet` | extension or Tomcat of the wrong generation | 3.x needs Tomcat 11 and 3.x extensions |
| `NoSuchMethodError`, `LinkageError` | mixed JAR versions in `WEB-INF/lib` | duplicates left by a previous upgrade |
| `Rendering process failed` | see the last `Caused by` | style, geometry, font |
| `Requested ... memory` / `exceeds the max` | WMS limit | request size; raise the limit only with a reason |
| `Access is denied`, `Permission denied` | user of the process | ownership of data directory, cache, temp |
| `redirect_uri_mismatch`, login loop | OAuth2/OIDC | public URL, proxy base URL, clocks |

## Logging

Profile in Global Settings or `PUT /rest/logging` (`{"logging": {"level": "GEOSERVER_DEVELOPER_LOGGING", "stdOutLogging": true}}`). Profiles: `PRODUCTION_LOGGING`, `DEFAULT_LOGGING`, `VERBOSE_LOGGING`, `GEOSERVER_DEVELOPER_LOGGING`, `GEOTOOLS_DEVELOPER_LOGGING`. Names may differ by version: list `logs/` in the data directory. The GeoTools profile shows the SQL. In 3.x, the file location comes from `GEOSERVER_LOG_LOCATION`.

Request logging (Global Settings) records URLs, and optionally bodies and headers. Headers include `Authorization`: turn that off right after the test.

## Validity of data

```sql
SELECT ST_SRID(geom), GeometryType(geom), count(*), sum((NOT ST_IsValid(geom))::int) FROM t GROUP BY 1, 2;
SELECT ST_Extent(geom) FROM t;
```
SRID 0, mixed types and one far-away outlier explain many "empty layer" cases.
