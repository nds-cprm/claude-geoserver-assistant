# Tuning reference

Values are starting points to measure against, not targets.

## Raster preparation

```bash
gdal_translate -of COG -co COMPRESS=DEFLATE -co PREDICTOR=2 -co BIGTIFF=IF_SAFER in.tif out.tif   # continuous data
gdal_translate -of COG -co COMPRESS=JPEG -co QUALITY=85 in.tif out.tif                            # imagery, lossy
gdaladdo -r average file.tif 2 4 8 16 32                                                        # plain GeoTIFF
```
Classified rasters: `-r nearest` or `mode`, or the overviews invent classes. `PREDICTOR=3` for floating point. Write new files and keep the originals.

Declare the SRS and no-data in the file. Reproject beforehand when most requests use one SRS.

ImageMosaic: index on the time or elevation attribute, footprint and overview levels consistent across granules. With hundreds of granules keep the index in PostGIS.

## WMS limits (Services > WMS)

| Option | Start |
|---|---|
| Max rendering memory | 65536 KB; the documentation's example is 16384, enough for 2048x2048 |
| Max rendering time | 60-120 s |
| Max rendering errors | 100-1000 |

WFS: set a maximum number of features globally, and higher only on layers that need bulk download.

## control-flow (`controlflow.properties` in the data directory)

```properties
timeout=60
ows.global=100
# about twice the CPU cores
ows.wms.getmap=16
ows.wfs.getfeature.application/msexcel=2
ows.gwc=32
user=6
ip=12
```
`ip` needs `GEOSERVER_TRUSTED_PROXIES` behind a proxy, otherwise it is one limit for the whole server; users behind the same NAT share it. Requests above the limit wait in a queue and are rejected after `timeout`.

## PostGIS

```sql
CREATE INDEX CONCURRENTLY ON geology.lithology USING gist (geom);
ANALYZE geology.lithology;
SELECT count(*), avg(ST_NPoints(geom)), max(ST_NPoints(geom)) FROM geology.lithology;
```
High vertex counts dominate small-scale maps: create a simplified table for them. `ST_Subdivide` helps queries but draws internal borders, so use it for analysis or unstroked fills. A function on the geometry (`ST_Transform(geom, ...)`) in a view disables the index unless an expression index exists.

Store options to check: `encode functions=true`, `Loose bbox=true` (faster, may return neighbours), `Estimated extends=true`, `fetch size=1000`.

## Tile arithmetic

Tiles at zoom z in the global Web Mercator gridset: 4^z. Cumulative through z: (4^(z+1) - 1) / 3. For a region multiply by its share of the world extent, then by formats and styles.

| Through zoom | Global tiles |
|---|---|
| 8 | 87,381 |
| 10 | 1,398,101 |
| 12 | 22,369,621 |
