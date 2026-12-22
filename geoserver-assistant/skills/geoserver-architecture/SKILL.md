---
name: geoserver-architecture
description: "This skill should be used when the user asks to \"map the GeoServer architecture\", \"explore the GeoServer source code\", \"where is X implemented in GeoServer\", \"which modules does GeoServer have\", \"list GeoServer extension points\", \"write a GeoServer extension\", \"compare GeoServer versions\", \"check if the GeoServer docs match the code\" or \"find undocumented properties\", for GeoServer 2.27, 2.28 and 3.x. Also triggers on equivalent requests in Portuguese, such as \"mapear a arquitetura do GeoServer\", \"explorar o código-fonte do GeoServer\", \"onde está implementado X no GeoServer\", \"criar uma extensão do GeoServer\", \"a documentação do GeoServer bate com o código?\", or in Spanish, such as \"mapear la arquitectura de GeoServer\", \"crear una extensión de GeoServer\"."
metadata:
  version: "0.1.0"
---

# Mapping GeoServer architecture from source and documentation

Respond in the language the user writes in (e.g. Portuguese, Spanish, English); keep code, commands, property names and file names unchanged.

Produce an evidence-based map of GeoServer: modules, request flow, REST controllers, extension points and application properties. Every claim points to a file and line at a known commit, or to a documentation page at a known version.

## 1. Scope and sources

1. Settle the goal: full map, one subsystem, a "where is X" question, a new extension, or a diff between versions.
2. Fix the version. Use the branch or tag of the running instance (`geoserver-rest-api` skill, `about`), not `main`, unless the goal is an upstream change. Record branch and commit in the output.
3. Get the code: an existing clone the user points to, or
   `git clone --depth 1 -b <branch-or-tag> https://github.com/geoserver/geoserver.git`.
   Code, user docs and REST descriptions live in the same repository (`src/`, `doc/en/user`, `doc/en/api/1.0.0`). Related repositories are in `references/repositories.md`.

## 2. Automatic inventory

```bash
python3 -I ${CLAUDE_PLUGIN_ROOT}/skills/geoserver-architecture/scripts/inventory.py <repo> --section modules
python3 -I ${CLAUDE_PLUGIN_ROOT}/skills/geoserver-architecture/scripts/inventory.py <repo> --module restconfig --section rest
python3 -I ${CLAUDE_PLUGIN_ROOT}/skills/geoserver-architecture/scripts/inventory.py <repo> --format json > inventory-<commit>.json
```

Sections: `modules` (core / extension / community, with `gs-*` dependencies), `rest` (Spring mappings), `extension-points` (types looked up with `GeoServerExtensions`), `properties` (application properties read in code), `docs-gaps` (code compared with `doc/en`).

It is read-only and text based. It misses beans injected by constructor and properties owned by GeoTools or GeoWebCache, and it prints paths built from constants as `<expression>`. Use it to choose what to read, not as the answer.

Use `git grep` for symbols, and `git log -S <symbol>` when history explains a design (needs a full clone).

## 3. Guided reading

Read `references/exploration-guide.md` for the subsystem table and the request flow. For each subsystem in scope, follow the chain from the entry point (servlet dispatcher, REST controller, Wicket page) to the catalog and the GeoTools store, and note: responsibility, main classes, configuration that changes behaviour, extension points.

To compare versions, run the inventory on both commits, diff the JSON, then read only what changed. Cross-check `doc/en/user/installation/upgrade2.md` and `upgrade3.md`.

### Delegating to subagents

The plugin ships a read-only subagent, `geoserver-assistant:geoserver-code-explorer`, that explores one slice and returns a compact report with file:line citations.

- Use it for a full map, several subsystems, more than one repository (GeoServer, GeoTools, GeoWebCache) or a version comparison: one agent per slice, launched in the same turn, at most five.
- Skip it for one narrow question that a couple of `git grep` calls answer.
- Give each agent the slice, checkout paths with branch and commit, the inventory path and the version.
- Merge the reports yourself: resolve contradictions by opening the cited files, and spot-check a few citations per report.
- If subagents are not available, do the same reading in sequence.

## 4. Designing an extension

1. Check that no core, extension or community module already does it (`modules` section, `src/community/README.md`).
2. Pick the narrowest extension point (table in the exploration guide) instead of patching core.
3. A module is a Maven module with an `applicationContext.xml` that declares the beans; the `src/community/hello` module is a minimal example. For REST, extend the existing base controllers in `gs-rest`.
4. GeoServer 3 uses Jakarta namespaces (`jakarta.servlet`), so an extension built for 2.x does not load on 3.x unchanged. State which line the module targets.
5. A new module upstream starts as a community module (`geoserver-debug-contrib` skill).

## 5. Deliverable

For a full map: overview diagram (Mermaid), module table, request sequence for one or two key flows, extension points, configuration cheat sheet, documentation gaps, and what was not verified. For a "where is X" question: the file, line and a two-sentence explanation. Head every deliverable with branch and commit.

## Rules

- Never modify the checkout being explored and never run its build as part of the exploration.
- When documentation and code disagree, report the code and flag the gap as a candidate for a docs PR. Confirm each gap with `git grep` first.
