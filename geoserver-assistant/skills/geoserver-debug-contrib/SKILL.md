---
name: geoserver-debug-contrib
description: "This skill should be used when the user asks to \"debug GeoServer\", \"analyze the GeoServer log\", \"GeoServer error 500\", \"ServiceException in GetMap\", \"layer not rendering in GeoServer\", \"GeoServer does not start\", \"WFS returns no features\", \"wrong axis order\", \"open a GeoServer Jira issue\", \"prepare a pull request to GeoServer\" or \"build GeoServer from source\", for GeoServer 2.27, 2.28 and 3.x. Also triggers on equivalent requests in Portuguese, such as \"depurar o GeoServer\", \"analisar o log do GeoServer\", \"GeoServer não sobe\", \"camada não aparece no GeoServer\", \"erro no GetMap\", \"preparar um PR para o GeoServer\", \"compilar o GeoServer\", or in Spanish, such as \"depurar GeoServer\", \"GeoServer no arranca\", \"preparar un pull request para GeoServer\"."
metadata:
  version: "0.1.0"
---

# Debugging GeoServer and contributing upstream

Respond in the language the user writes in (e.g. Portuguese, Spanish, English); keep code, commands, property names and file names unchanged.

## Debugging method

1. Collect: exact version (`about`), how it is deployed, extensions, what changed recently, the full failing URL, and the response body. OGC services often answer HTTP 200 with a `ServiceException` inside, so read the body, not the status.
2. Reproduce with the smallest request, directly on GeoServer, then through the proxy.
3. Read the log at that moment. In a Java stack trace, start from the **last** `Caused by`.
4. Form at most three hypotheses ranked by likelihood, each with one check that confirms or rules it out.
5. Fix, verify, and explain how to undo it.

| Symptom | Look at |
|---|---|
| does not start | start of the log: Java version, missing extension, data directory permission, unreachable GeoFence database |
| one layer fails | store connection, attribute change in the table (`reset`), SRS, style |
| many layers fail | database, pool exhausted, disk full; `check --only-broken` shows the pattern |
| empty image, no error | bbox and SRS, scale limits, filter, security rule |
| admin page frozen | browser console for CSP errors, proxy base URL |
| capabilities with internal URLs | proxy base URL |
| works directly, fails through the proxy | URL length, body size, timeout, dropped headers |
| old map after an edit | tile or browser cache |

`references/troubleshooting.md` has error messages, OGC test requests and logging levels.

### Delegating log analysis

- **Large logs, or several services**: launch `geoserver-assistant:geoserver-log-analyzer` for steps 3 and 4, so raw logs stay out of the conversation. Give it the symptom with time and timezone, the failing URL, version and deployment, where the logs are, and whether to search upstream.
- **Thousands of lines per service, or three or more services**: first launch `geoserver-assistant:geoserver-log-triage` once per service, in the same turn, then pass the digest paths to the analyzer.
- **Short logs**: read them directly.

Check the decisive excerpt before presenting the diagnosis: hypotheses from the agent are not conclusions. If subagents are not available, do the same steps in sequence.

Logs can hold passwords, tokens and personal data: ask for the relevant lines and redact them before quoting. Set verbose profiles back after the test.

If the instance belongs to GeoNode, first decide which side fails: the same GetMap as GeoServer admin works, and as a GeoNode user fails, means permissions or login.

## Is it GeoServer?

Rendering, stores, CRS and filters usually live in GeoTools; tiles in GeoWebCache. The package in the last `Caused by` tells: `org.geotools`, `org.geowebcache`, `org.geoserver`. Test on the latest patch release of the line before reporting.

## Contributing upstream

1. Search Jira (https://osgeo-org.atlassian.net/projects/GEOS, `GEOT` for GeoTools) and GitHub PRs.
2. Write the report text (template in `references/contributing.md`): title and body for the user to file. **Security problems never go to Jira or a public PR**: use the private channels in `SECURITY.md`.
3. Work on the user's fork, branch from `upstream/main`. Fixes go to `main` first and are backported later.
4. Build and test the affected module only; commands in `references/contributing.md`.
5. The project requires a test, a Jira ticket for anything users notice, commit messages `[GEOS-XXXXX] Title of the ticket`, docs for visible changes, and a contributor licence agreement except for small changes.
6. **AI policy**: GeoServer accepts AI-assisted work under https://geoserver.org/ai. Read it before drafting. Walk the user through the change until they understand it and take responsibility, and do not submit it for them without that. Leave the PR checklist unmarked: the user confirms each item.
7. Write code comments, commits and PR text in English, the repository's language.
8. Never push, open a PR or file an issue without explicit go-ahead.

When a local fix or finding could benefit upstream, list it: name, description, and impact on the source code.
