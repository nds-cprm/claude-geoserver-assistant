# geoserver-assistant

A Claude plugin that helps people who run, configure and contribute to [GeoServer](https://geoserver.org) 2.27, 2.28 and 3.x. Companion to geonode-assistant; works on its own.

## Skills

| Skill | Use it for |
|---|---|
| `geoserver-deploy` | Docker, Podman, Kubernetes/OpenShift and Tomcat; data directory, extensions, reverse proxy, upgrades (2.27 → 2.28 → 3.x), GeoServer inside GeoNode |
| `geoserver-rest-api` | Publishing and automating through REST; dependency-free client that only writes with `--yes`, finds broken layers and copies configuration before changes |
| `geoserver-styling` | SLD, CSS, YSLD and MBStyle; QGIS conversion; recipes for geological maps |
| `geoserver-security` | Layer, service and REST rules, GeoFence, GeoServer ACL, "why can't this user see the layer", hardening checklist |
| `geoserver-performance` | Data preparation, GeoWebCache, limits, control-flow, JVM |
| `geoserver-architecture` | Mapping modules, REST mappings, extension points and properties; docs-vs-code gaps; read-only inventory script |
| `geoserver-debug-contrib` | Reading logs, OGC test requests, building from source, Jira issues and pull requests under GeoServer's AI policy |

## Subagents

| Agent | Use it for |
|---|---|
| `geoserver-code-explorer` | Read-only exploration of one slice of GeoServer, GeoTools or GeoWebCache, returning a compact report with file:line citations. `geoserver-architecture` launches several in parallel for full maps and version comparisons |
| `geoserver-log-analyzer` | Read-only diagnosis from GeoServer, Tomcat, proxy and database logs: timeline, decisive redacted excerpts, up to three ranked hypotheses with a confirming check each |
| `geoserver-log-triage` | Fast, low-cost first pass (Haiku) over very large logs: extracts, deduplicates and redacts errors into a digest file, without diagnosing |

Skills trigger automatically in English, Portuguese or Spanish, e.g. "publicar tabela do PostGIS no GeoServer" or "upgrade GeoServer 2.27 to 3".

## Setup

No connectors needed. To let the REST client reach an instance, set `GEOSERVER_URL`, `GEOSERVER_USER` and `GEOSERVER_PASSWORD` in your environment. They are never written to files or replies.

## Notes

- Version facts were checked against the GeoServer repository in December 2026. Tell Claude your version.
- GeoServer is a trademark of OSGeo; this is an independent project.

## License

GPL-3.0-or-later.
