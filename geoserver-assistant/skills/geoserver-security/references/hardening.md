# Hardening checklist

| Area | Check | Action |
|---|---|---|
| Version | `about/version`; advisories at https://github.com/geoserver/geoserver/security/advisories | supported release; test then patch quickly |
| Default accounts | `admin` with factory password; keystore password | change both; root login stays disabled (`GEOSERVER_ROOT_LOGIN_ENABLED`) |
| Exposure | `/web` and `/rest` from outside | block at the proxy or limit by network; `-DGEOSERVER_CONSOLE_DISABLED=true` where the UI is not used |
| REST | `rest.properties` | `/**;GET,POST,PUT,DELETE=ROLE_ADMINISTRATOR` or stricter |
| Write | `*.*.w`, `wfs.Transaction` | role-restricted; WFS service level `BASIC` if nobody edits |
| Database | user of each store | read-only role unless WFS-T is needed |
| Unused parts | extensions, demo data, WPS, services | remove or disable |
| External URLs | Security > URL Checks | enabled, with a narrow allow list |
| Dynamic styles | `SLD`/`SLD_BODY` | disable per service if clients do not use them |
| Filesystem | workspace administrators | sandbox (`GEOSERVER_FILESYSTEM_SANDBOX` or `filesystemSandbox`); the importer does not respect it |
| Static files | `www/` | `GEOSERVER_DISABLE_STATIC_WEB_FILES=true` if unused |
| CSP, CSRF | strict CSP; `GEOSERVER_CSRF_DISABLED` | keep on; use `GEOSERVER_CSRF_WHITELIST` for the public host instead of disabling. GeoNode's image disables CSRF by default |
| Proxy | `X-Forwarded-For` | `GEOSERVER_TRUSTED_PROXIES`, header overwritten or appended |
| TLS | proxy | HTTPS only; Basic auth over HTTP exposes the password |
| CORS | allowed origins | explicit list; never credentials with `*` |
| Process | user, filesystem | not root; writes only to data directory, cache and temp |
| Limits | WMS memory and time, WFS max features, WPS | set them (`geoserver-performance` skill) |
| Logs | level, request bodies, headers | production profile; bodies and headers may contain credentials |
| Tiles | GWC data security | on when protected layers are cached |

Vulnerabilities found in GeoServer itself are reported privately (`SECURITY.md`: GitHub private reporting or geoserver-security@lists.osgeo.org), never in a public issue.
