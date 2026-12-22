---
name: geoserver-deploy
description: "This skill should be used when the user asks to \"install GeoServer\", \"run GeoServer with docker\", \"run GeoServer with podman\", \"deploy GeoServer on Kubernetes or OpenShift\", \"configure the GeoServer data directory\", \"set the proxy base URL\", \"install a GeoServer extension\", \"upgrade GeoServer\", \"migrate GeoServer 2.x to 3\", \"GeoServer login page is broken behind a proxy\" or \"cluster GeoServer\", for GeoServer 2.27, 2.28 and 3.x. Also triggers on equivalent requests in Portuguese, such as \"subir o GeoServer com docker\", \"implantar o GeoServer no OpenShift\", \"atualizar o GeoServer\", \"migrar o GeoServer para a versão 3\", \"configurar o data dir\", \"instalar extensão no GeoServer\", or in Spanish, such as \"instalar GeoServer\", \"actualizar GeoServer\", \"desplegar GeoServer en OpenShift\"."
metadata:
  version: "0.1.0"
---

# Deploying, configuring and upgrading GeoServer

Respond in the language the user writes in (e.g. Portuguese, Spanish, English); keep code, commands, property names and file names unchanged.

## 1. Establish the target

- **Version**: prefer the current stable or maintenance line and check it at https://geoserver.org/download/ (December 2026: 3.0.x stable, 2.28.x maintenance; 2.27.x is no longer offered there, so plan its upgrade).
- **Who runs it**: standalone, or the GeoServer inside a GeoNode stack. For GeoNode use the image and version pinned by that GeoNode's `docker-compose.yml`; do not swap in the official image or a newer major version. See `references/geonode-integration.md`.
- **Runtime**: Docker, Podman, Kubernetes/OpenShift, or a WAR on Tomcat.

| GeoServer | Java | Tomcat |
|---|---|---|
| 3.0.x | 17 or 21 | 11 |
| 2.28.x | 17 or 21 | 9 |
| 2.27.x | 11 | 9 |

Run commands only from a shell that reaches the engine or cluster. In an isolated workspace, give the user the commands and read the output they send back. Never report an instance as up without a successful HTTP probe.

## 2. Data directory

- Keep it outside the webapp, on a persistent volume, and back it up before every change of version.
- Setting order: Java system property, then servlet context parameter, then environment variable. The first one found wins.
- Do not edit catalog XML by hand on a running server. Use the REST API or UI; if files did change on disk, `POST /rest/reload`.
- Keep secrets out of the repository. With `ALLOW_ENV_PARAMETRIZATION=true` (Java system property) store parameters can be written as `${NAME}` and resolved from the environment.
- Never commit `security/` of a real instance: it holds password digests, keystores and encrypted store passwords.

## 3. Containers

Read `references/containers.md` for the official image's variables, a compose example, and Podman and OpenShift notes. Non-negotiable points:
- pin an exact tag (`3.0.3`), not a moving one;
- set `SKIP_DEMO_DATA=true` outside demos;
- change the `admin` password at first start, through a secret (`GEOSERVER_ADMIN_PASSWORD_FILE`), and remove it from the environment after setup;
- extension versions must match GeoServer exactly. For production, bake extensions into an image instead of downloading at startup.

## 4. Reverse proxy

1. Set the proxy base URL (`PROXY_BASE_URL`, or Global Settings) to the public URL, with the right scheme and the context path.
2. Forward `Host`, `X-Forwarded-Proto` and `X-Forwarded-For` (append the client, never pass it through unchanged).
3. List the proxy in `GEOSERVER_TRUSTED_PROXIES` (3.0.2, 2.28.6, 2.27.7 and newer). By default only loopback is trusted, so in containers every client looks like the proxy: IP rules, control-flow limits and brute-force delay then act on everyone at once.
4. Since 2.27 a Content-Security-Policy is on by default. A frozen login or admin page after an upgrade is usually a proxy base URL whose scheme or host differs from the browser's. Fix that first; `-Dorg.geoserver.web.csp.strict=false` (report-only) is for diagnosis, not a permanent setting.
5. Do not publish `/geoserver/web` and `/geoserver/rest` to the internet unless needed; restrict them at the proxy.

## 5. Upgrades

Read `references/upgrade.md`. In short: copy the data directory, start the new version on the **copy**, read the startup log, run the layer check, and only then switch. A data directory opened by a newer version may not open in the older one.

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/skills/geoserver-rest-api/scripts/geoserver_api.py check --only-broken
```
Run it before and after the upgrade and compare: layers that were already broken are not regressions.

## 6. More than one instance

Decide on one writer. The simple, robust layout is a shared or replicated read-only data directory, configuration changed on one node, then `reload` on the others. Active clustering uses community modules (`jms-cluster`, or `hz-cluster` with `jdbcconfig`), which carry weaker guarantees; say so. The documentation does not recommend the embedded GeoWebCache across several instances: plan the tile cache separately (standalone GeoWebCache, or a shared blob store after testing).

## Safety

- Confirm before anything that removes volumes, data directories or tile caches (`down -v`, `volume rm`, `oc delete pvc`).
- Propose, do not run, `sudo`, SELinux or cluster-wide changes.
- Never print passwords from env files, secrets or store configuration.
