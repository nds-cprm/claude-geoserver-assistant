# Contributing to GeoServer

Checked in `CONTRIBUTING.md`, `AGENTS.md`, the PR template and `doc/en/developer` on `main`, December 2026. Read them again on the branch in use.

## Build

Needs Git, Maven, JDK 17 and access to repo.osgeo.org. Run from `src/`.

```bash
mvn install -DskipTests -T 2C                       # first full build of core
mvn install -DskipTests -P css,ysld                 # with extensions
cd <module> && mvn -o test -Dtest=ClassNameTest     # one test
cd web/app && mvn jetty:run                         # http://localhost:8080/geoserver
mvn jetty:run -DGEOSERVER_DATA_DIR=/path/to/copy    # with a COPY of a data directory
```

GeoServer depends on GeoTools and GeoWebCache snapshots. To test a GeoTools fix, build it locally first (`mvn install -DskipTests`) and use `-o` so the snapshot is not replaced.

## Quality checks

```bash
mvn spotless:apply                                  # palantir-java-format, 120 columns
mvn verify -Dqa -Dspotless.action=check             # PMD, Error Prone and formatting, in the module
```
The commands CI really runs are in `.github/workflows/linux.yml` and `qa.yml`.

New Java files start with:
```java
/* (c) <year> Open Source Geospatial Foundation - all rights reserved
 * This code is licensed under the GPL 2.0 license, available at the root
 * application directory.
 */
```

## Where things go

| Change | Place |
|---|---|
| bug fix | `main`, then backports to `3.0.x`, `2.28.x` as maintainers agree |
| new feature, small | `main`, Jira ticket |
| new module | community module first (`doc/en/developer/policies/community-modules.md`) |
| large change | GSIP proposal (`doc/en/developer/policies/gsip.md`) discussed with developers |
| docs | `doc/en/user`, same PR as the code |
| REST | also `doc/en/api/1.0.0/*.yaml` |

## Issue text

```markdown
Title: <component>: <what goes wrong>, <when>

GeoServer version: <x.y.z> (also tested on: <latest patch>)
Java / Tomcat / OS or image:
Extensions:

## Steps to reproduce
1. Minimal data and configuration (attach a small sample, no real data)
2. Request:

## Expected
## Actual
<message and last "Caused by", redacted>

## Analysis
<file:line at commit, if known>
```

## PR text

Use `.github/PULL_REQUEST_TEMPLATE.md` from the repository. Fill in the summary and leave every checkbox empty for the user. Title and commit: `[GEOS-12345] Title of the Jira ticket`. One commit per objective.
