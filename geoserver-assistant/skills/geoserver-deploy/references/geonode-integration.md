# GeoServer inside GeoNode

GeoNode ships its own GeoServer build: image `geonode/geoserver:<version>`, WAR and data directory from `artifacts.geonode.org`, sources in `GeoNode/geonode-docker` under `docker/geoserver`. Checked in December 2026: GeoNode `master` pins `geonode/geoserver:2.28.x-latest`.

Differences from the official image:
- data directory `/geoserver_data/data`; JVM options through `GEOSERVER_JAVA_OPTS`, which **replaces** the defaults, so copy the full list from `.env` when changing the heap;
- login through GeoNode's OAuth2 provider and roles from the "geonode REST role service". Some configuration files are rewritten by the entrypoint at each start from environment variables: change the variables, not the files;
- permissions are GeoFence rules written by GeoNode. Rules added by hand are overwritten or left orphaned. Change permissions in GeoNode, and resync with
  `python manage.py sync_security_rules`;
- layers published directly in GeoServer do not exist in GeoNode until `python manage.py updatelayers` (filters: `--workspace`, `--store`, `--filter`). Deleting a layer only in GeoServer leaves a broken GeoNode dataset; `python manage.py find_geoserver_broken_layers` lists those (`--remove` deletes them: confirm first);
- upgrade GeoServer by upgrading GeoNode or by following the image tag of its release branch. A move to GeoServer 3 depends on GeoNode support (work is visible in the `gs3.0.x` and `gs3-oidc` branches of geonode-docker); do not try it on production.

For anything on the GeoNode side, use the geonode-assistant plugin if it is installed.
