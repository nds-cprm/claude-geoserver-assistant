# Containers

## Official image

`docker.osgeo.org/geoserver:<version>`, or `<version>-gdal` with GDAL and its Java bindings. Tomcat 11 for 3.x, Tomcat 9 for 2.x. Verify variables against the README of `geoserver/docker` for the tag in use.

| Variable | Purpose |
|---|---|
| `GEOSERVER_DATA_DIR` | data directory, `/opt/geoserver_data/` by default |
| `SKIP_DEMO_DATA` | `true` starts with an empty data directory |
| `EXTRA_JAVA_OPTS` | JVM options, e.g. `-Xms2g -Xmx4g` |
| `INSTALL_EXTENSIONS`, `STABLE_EXTENSIONS`, `COMMUNITY_EXTENSIONS` | download extensions at start (needs internet) |
| `/opt/additional_libs` (mount) | extension JARs supplied locally |
| `/opt/additional_fonts` (mount) | `.ttf`/`.ttc` fonts for labels and symbols |
| `PROXY_BASE_URL`, `GEOSERVER_TRUSTED_PROXIES` | reverse proxy |
| `GEOSERVER_ADMIN_USER[_FILE]`, `GEOSERVER_ADMIN_PASSWORD[_FILE]` | initial admin; remove after setup, or later user changes may be overwritten on restart |
| `CORS_ENABLED`, `CORS_ALLOWED_ORIGINS` | CORS; list origins instead of `*` |
| `POSTGRES_JNDI_ENABLED`, `POSTGRES_*` | JNDI pool at `java:comp/env/jdbc/postgres` |
| `RUN_UNPRIVILEGED`, `RUN_WITH_USER_UID`, `RUN_WITH_USER_GID` | run as `tomcat` (999) instead of root |
| `WEBAPP_CONTEXT` | context path, `geoserver` by default |

## Compose example

```yaml
services:
  geoserver:
    image: docker.osgeo.org/geoserver:3.0.3
    environment:
      SKIP_DEMO_DATA: "true"
      EXTRA_JAVA_OPTS: "-Xms2g -Xmx4g"
      PROXY_BASE_URL: https://example.org/geoserver
      GEOSERVER_TRUSTED_PROXIES: 172.18.0.0/16   # subnet of this compose network
      GEOSERVER_ADMIN_USER: admin
      GEOSERVER_ADMIN_PASSWORD_FILE: /run/secrets/gs_admin
    secrets: [gs_admin]
    volumes:
      - gs-data:/opt/geoserver_data
      - ./libs:/opt/additional_libs:ro
    ports: ["127.0.0.1:8080:8080"]
    mem_limit: 6g
secrets:
  gs_admin:
    file: ./secrets/gs_admin.txt
volumes:
  gs-data:
```
Find the subnet with `docker network inspect <project>_default`.

## Podman

- Use fully qualified image names. The official one already is.
- SELinux: add `:z` or `:Z` to bind mounts.
- Rootless: ports from 1024 up; fix ownership with `podman unshare chown -R 999:999 <dir>` when running unprivileged.

## Kubernetes and OpenShift

- OpenShift's restricted SCC assigns an arbitrary UID in group 0. The official image starts as root and its startup script writes to `webapps`, `conf` and fonts, so do not assume it runs there. Options, in order of preference:
  1. derive an image that bakes extensions and fonts in, then gives group 0 write access (`chgrp -R 0 <dirs> && chmod -R g=u <dirs>`) to Tomcat's directories and the data directory. Test it with an arbitrary UID: `docker run --user 12345:0 ...`;
  2. ask the cluster administrator for an SCC. That is their decision.
- One replica with a `ReadWriteOnce` volume and `strategy: Recreate`: two pods writing the same data directory corrupt configuration.
- Memory limit above the heap: keep `-Xmx` near 60-70% of the limit, since rendering, metaspace and threads live outside the heap. Compare `OOMKilled` (limit) with `OutOfMemoryError` in the log (heap).
- `startupProbe` with generous `failureThreshold`: large catalogs take minutes. Probe the logo resource the image uses in its health check, or an inexpensive OWS request, not `/rest` (it needs credentials).
- Behind a Route or Ingress, set `PROXY_BASE_URL` with `https` and list the router's pod network in `GEOSERVER_TRUSTED_PROXIES`.
- Raise the route timeout for heavy GetFeature or GetCoverage (`haproxy.router.openshift.io/timeout`).
