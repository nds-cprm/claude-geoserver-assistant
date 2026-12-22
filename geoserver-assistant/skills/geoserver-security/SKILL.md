---
name: geoserver-security
description: "This skill should be used when the user asks to \"secure GeoServer\", \"harden GeoServer\", \"restrict a layer or workspace\", \"configure layers.properties\", \"configure GeoFence\", \"GeoServer ACL\", \"read-only WFS\", \"limit the REST API to admins\", \"create GeoServer users and roles\", \"workspace administrator\" or asks why a user cannot see or edit a layer in GeoServer, for GeoServer 2.27, 2.28 and 3.x. Also triggers on equivalent requests in Portuguese, such as \"proteger o GeoServer\", \"restringir acesso à camada no GeoServer\", \"configurar o GeoFence\", \"por que o usuário não vê a camada no GeoServer\", \"WFS somente leitura\", \"checklist de segurança do GeoServer\", or in Spanish, such as \"asegurar GeoServer\", \"permisos de capas en GeoServer\"."
metadata:
  version: "0.1.0"
---

# Securing GeoServer

Respond in the language the user writes in (e.g. Portuguese, Spanish, English); keep code, commands, property names and file names unchanged.

This skill covers defending instances the user runs. Do not produce exploit code or probe third-party servers.

## 1. Which engine decides

Only one data-authorization engine is active. Identify it before changing anything (`about` lists modules):

| Engine | Rules live in | Use when |
|---|---|---|
| Built-in | `security/layers.properties`, `services.properties`, `rest.properties` | rules per workspace, layer and role |
| GeoFence (`geofence` or `geofence-server` extension) | its database | rules by user, role, IP, service, area, attribute or CQL filter |
| GeoServer ACL (community module `acl` plus a service) | the ACL service | same needs, shared by several instances |

If GeoNode manages this GeoServer, permissions belong to GeoNode: change them there and resync. Rules added by hand get lost.

## 2. Built-in rules

`workspace.layer.permission=role[,role]`, permission `r`, `w` or `a` (admin, for whole workspaces). The most specific rule wins; with several roles, the least restrictive one applies.

```properties
*.*.r=*
*.*.w=ROLE_EDITOR
internal.*.r=ROLE_INTERNAL
internal.*.w=ROLE_INTERNAL
mode=HIDE
```

- **By default anyone can read every layer.** Without a global write rule, writing falls back to open as well: always define `*.*.w`.
- `mode`: `HIDE` (layer does not appear), `CHALLENGE` (asks for login), `MIXED`.
- Service rules (`wfs.Transaction=ROLE_EDITOR`) apply to the whole service. Built-in layer and service security **cannot be combined** into "this layer only through WMS"; that takes GeoFence or ACL.
- Restricting a layer group in a tree mode also restricts its layers; `Single` mode does not protect its content.
- A role with no users locks out everyone except root.

REST: `GET security/acl/layers.json`; `POST` adds new rules, `PUT` changes existing ones, `DELETE security/acl/layers/{rule}`. Body is a flat map: `{"internal.*.r": "ROLE_INTERNAL"}`. Same for `services` and `rest`.

Read `references/geofence-acl.md` for GeoFence and ACL.

## 3. Tiles bypass

GeoWebCache does not apply data security unless **Enable Data Security** is on in Caching Defaults (off by default). A layer protected in WMS may still be served from `/gwc/service/*`. Whenever a protected layer is cached, turn that on, or disable caching for the layer, and test the WMTS/TMS endpoint as an anonymous user.

## 4. "Why can't this user see the layer?"

1. Reproduce with the user's credentials (set by them) and as anonymous, on GetCapabilities and GetMap.
2. Find the user's effective roles: `GET /rest/security/roles/user/{user}`.
3. List rules from most to least specific and find the first that matches; in GeoFence, by priority.
4. Check catalog mode, `enabled`/`advertised` on the layer, workspace isolation, containing groups.
5. Check that the login reaches GeoServer (proxy dropping `Authorization`, filter chain order).
6. Explain which rule decided, then propose the smallest change and test both the allowed and the denied case.

## 5. Hardening review

Go through `references/hardening.md` for a review. Report findings as: what is exposed, how it was checked, the fix, and what the fix may break. Check version and published advisories first: an outdated version outweighs any setting.

## Safety

- Before changing rules: `backup --out ./before security/layers.properties security/services.properties security/rest.properties`. Copy only those files: the rest of `security/` holds password digests and keys.
- Keep a second admin session open while changing authentication or filter chains, and state the way back. A wrong chain locks everybody out.
- Loosening access (anonymous write, disabled checks, open REST) needs the user's explicit confirmation of what becomes public.
- Never show the keystore password (`security/masterpw`), user passwords or store passwords.
