#!/usr/bin/env python3
"""Small, dependency-free client for the GeoServer and GeoWebCache REST APIs.

Configuration (environment variables):
    GEOSERVER_URL       base URL with context path, e.g. http://localhost:8080/geoserver
    GEOSERVER_USER /
    GEOSERVER_PASSWORD  HTTP Basic credentials
    GEOSERVER_AUTHKEY   optional authkey (authkey extension), used only if no user is set

Read commands never change the instance. Everything else refuses to run without --yes.

Examples:
    geoserver_api.py about
    geoserver_api.py get workspaces
    geoserver_api.py get workspaces/geology/datastores/pg.json
    geoserver_api.py check --workspace geology --only-broken
    geoserver_api.py backup --out ./gs-config-copy styles security/layers.properties
    geoserver_api.py request POST workspaces body.json --yes
    geoserver_api.py upload geology faults faults.zip --yes
    geoserver_api.py style geology lithology lithology.sld --yes
    geoserver_api.py gwc-status geology:lithology
    geoserver_api.py gwc-truncate geology:lithology --yes
    geoserver_api.py reload --yes
"""
import argparse
import base64
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

WRITE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}
SECRET_KEY = re.compile(r"passw|passphrase|secret|token|authkey|api_?key|access_?key", re.I)
STYLE_TYPES = {".css": "application/vnd.geoserver.geocss+css",
               ".ysld": "application/vnd.geoserver.ysld+yaml", ".yaml": "application/vnd.geoserver.ysld+yaml",
               ".mbstyle": "application/vnd.geoserver.mbstyle+json", ".json": "application/vnd.geoserver.mbstyle+json",
               ".zip": "application/zip"}
UPLOADS = {".zip": ("datastores", "shp", "application/zip"),
           ".gpkg": ("datastores", "gpkg", "application/octet-stream"),
           ".tif": ("coveragestores", "geotiff", "image/tiff"),
           ".tiff": ("coveragestores", "geotiff", "image/tiff")}


class NoCrossHostRedirect(urllib.request.HTTPRedirectHandler):
    """Do not forward credentials to another host or downgrade to http."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        a, b = urllib.parse.urlsplit(req.full_url), urllib.parse.urlsplit(newurl)
        if (a.scheme, a.netloc) != (b.scheme, b.netloc):
            raise urllib.error.HTTPError(req.full_url, code,
                                         f"redirect to {b.scheme}://{b.netloc}; fix GEOSERVER_URL", headers, fp)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


OPENER = urllib.request.build_opener(NoCrossHostRedirect)


class Client:
    def __init__(self):
        self.base = os.environ.get("GEOSERVER_URL", "").rstrip("/")
        if not self.base:
            sys.exit("Set GEOSERVER_URL (e.g. http://localhost:8080/geoserver)")
        self.headers = {}
        self.authkey = None
        user, pwd = os.environ.get("GEOSERVER_USER"), os.environ.get("GEOSERVER_PASSWORD")
        if user and pwd is not None:
            self.headers["Authorization"] = "Basic " + base64.b64encode(f"{user}:{pwd}".encode()).decode()
        else:
            self.authkey = os.environ.get("GEOSERVER_AUTHKEY")

    def url(self, root, path, params=None):
        url = f"{self.base}/{root}/{path.lstrip('/')}" if root else f"{self.base}/{path.lstrip('/')}"
        params = list(params or [])
        if self.authkey:
            params.append(("authkey", self.authkey))
        if params:
            url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
        return url

    def call(self, method, url, body=None, ctype=None, accept=None, timeout=120):
        """Return (status, content_type, bytes)."""
        h = dict(self.headers)
        if ctype:
            h["Content-Type"] = ctype
        if accept:
            h["Accept"] = accept
        req = urllib.request.Request(url, data=body, headers=h, method=method)
        try:
            with OPENER.open(req, timeout=timeout) as r:
                return r.status, r.headers.get("Content-Type", ""), r.read()
        except urllib.error.HTTPError as e:
            raw = e.read() if e.fp else b""
            return e.code, (e.headers.get("Content-Type", "") if e.headers else ""), raw or str(e.msg).encode()
        except (urllib.error.URLError, OSError) as e:
            sys.exit(f"Could not reach {url.split('?')[0]}: {getattr(e, 'reason', e)}. Check GEOSERVER_URL and the "
                     "network between this machine and the instance, or run this where the instance is reachable.")


def redact(o):
    """Hide connection passwords and keys (also in GeoServer's {"@key": ..., "$": ...} entries)."""
    if isinstance(o, dict):
        if SECRET_KEY.search(str(o.get("@key", ""))) and "$" in o:
            return {**o, "$": "***"}
        return {k: ("***" if SECRET_KEY.search(k) and isinstance(v, (str, int)) and not isinstance(v, bool)
                    else redact(v)) for k, v in o.items()}
    if isinstance(o, list):
        return [redact(i) for i in o]
    return o


def redact_text(t):
    t = re.sub(r'(<entry key="[^"]*(?:passw|secret|token|key)[^"]*">)[^<]*', r"\1***", t, flags=re.I)
    return re.sub(r"(<(\w*(?:password|secret|token)\w*)>)[^<]*(</\2>)", r"\1***\3", t, flags=re.I)


def parse(ctype, raw):
    text = raw.decode("utf-8", "replace")
    if "json" in ctype or text[:1] in "{[":
        try:
            return redact(json.loads(text))
        except ValueError:
            pass
    return redact_text(text)


def show(status, data):
    print(json.dumps({"status": status, "data": data}, indent=2, ensure_ascii=False))
    if status >= 400:
        sys.exit(1)


def need_yes(args, what):
    if not args.yes:
        sys.exit(f"Refusing to {what} without --yes (this changes the instance).")


def q(name):
    return urllib.parse.quote(name, safe=":")


def params_of(items):
    return [tuple(i.partition("=")[::2]) for i in items or []]


def body_type(path, data):
    if path.lower().endswith(".json"):
        return "application/json"
    if path.lower().endswith(".xml"):
        return "application/xml"
    return "application/json" if data.lstrip()[:1] in (b"{", b"[") else "application/xml"


def as_list(x):
    return x if isinstance(x, list) else ([x] if x else [])


def style_type(path, data):
    ext = os.path.splitext(path)[1].lower()
    if ext == ".zip":
        return STYLE_TYPES[ext]
    # without a charset GeoServer decodes the body with the JVM default, which breaks accents
    if ext in STYLE_TYPES:
        try:
            data.decode("utf-8")
        except UnicodeDecodeError:
            sys.exit(f"{path} is not UTF-8; convert it first")
        return STYLE_TYPES[ext] + "; charset=UTF-8"
    try:
        root = ET.fromstring(data)
    except ET.ParseError as e:
        sys.exit(f"{path} is not well-formed XML: {e}")
    if not root.tag.endswith("StyledLayerDescriptor"):
        sys.exit(f"{path}: root element is not StyledLayerDescriptor")
    # SLD 1.1.0 (Symbology Encoding) needs its own media type
    enc = re.match(rb"""\s*<\?xml[^>]*encoding=["']([\w.-]+)""", data)
    return ("application/vnd.ogc.se+xml" if root.get("version") == "1.1.0" else "application/vnd.ogc.sld+xml") \
        + "; charset=" + (enc.group(1).decode() if enc else "UTF-8")


def cmd_about(c, args):
    st, ct, raw = c.call("GET", c.url("rest", "about/version.json"))
    data = parse(ct, raw)
    if st < 400 and isinstance(data, dict):
        res = as_list(data.get("about", {}).get("resource"))
        data = {"versions": {r.get("@name"): r.get("Version") for r in res}}
        st2, ct2, raw2 = c.call("GET", c.url("rest", "about/status.json"))
        mods = parse(ct2, raw2)
        if st2 < 400 and isinstance(mods, dict):
            items = as_list(mods.get("about", {}).get("status") or mods.get("statuss", {}).get("status"))
            data["modules"] = sorted({m.get("module") or m.get("@name") or m.get("name") or "?" for m in items})
    show(st, data)


def cmd_check(c, args):
    """GetMap every published layer at small size and report the ones that fail (read-only)."""
    path = f"workspaces/{q(args.workspace)}/layers.json" if args.workspace else "layers.json"
    st, ct, raw = c.call("GET", c.url("rest", path))
    data = parse(ct, raw)
    if st >= 400 or not isinstance(data, dict):
        return show(st, data)
    names = [l["name"] for l in as_list((data.get("layers") or {}).get("layer") if data.get("layers") else [])]
    if args.workspace:
        names = [n if ":" in n else f"{args.workspace}:{n}" for n in names]
    total, names = len(names), names[:args.max]
    report = []
    for n in names:
        row = {"layer": n, "ok": False}
        report.append(row)
        st, ct, raw = c.call("GET", c.url("rest", f"layers/{q(n)}.json"))
        lyr = parse(ct, raw)
        if st >= 400 or not isinstance(lyr, dict):
            row["error"] = f"layer config: HTTP {st}"
            continue
        lyr = lyr["layer"]
        row["type"] = lyr.get("type")
        href = (lyr.get("resource") or {}).get("href", "")
        if "/rest/" not in href:
            row["error"] = "no resource link in the layer"
            continue
        # hrefs follow the proxy base URL, so rebuild them on GEOSERVER_URL
        st, ct, raw = c.call("GET", c.url("rest", href.split("/rest/", 1)[1]))
        res = parse(ct, raw)
        if st >= 400 or not isinstance(res, dict):
            row["error"] = f"resource config: HTTP {st}"
            continue
        res = next(iter(res.values()))
        if res.get("enabled") is False or lyr.get("enabled") is False:
            row["error"] = "disabled"
            continue
        bb = res.get("latLonBoundingBox") or {}
        try:
            box = [float(bb[k]) for k in ("minx", "miny", "maxx", "maxy")]
        except (KeyError, TypeError, ValueError):
            row["error"] = "no lat/lon bounding box"
            continue
        if box[2] < box[0] or box[3] < box[1]:
            row["error"] = f"empty or inverted bounding box {box}"
            continue
        pad = [0.01 if box[2] == box[0] else 0, 0.01 if box[3] == box[1] else 0]
        box = [box[0] - pad[0], box[1] - pad[1], box[2] + pad[0], box[3] + pad[1]]
        st, ct, raw = c.call("GET", c.url("", "wms", [
            ("service", "WMS"), ("version", "1.1.1"), ("request", "GetMap"), ("layers", n), ("styles", ""),
            ("srs", "EPSG:4326"), ("bbox", ",".join(map(str, box))), ("width", 64), ("height", 64),
            ("format", "image/png")]))
        if st == 200 and ct.startswith("image/"):
            row["ok"] = True
        else:
            row["error"] = f"GetMap HTTP {st}: " + " ".join(re.sub(r"<[^>]+>", " ", raw.decode("utf-8", "replace")).split())[:300]
    bad = [r for r in report if not r["ok"]]
    print(json.dumps({"layers": total, "checked": len(report), "failed": len(bad),
                      "results": bad if args.only_broken else report}, indent=2, ensure_ascii=False))
    if bad:
        sys.exit(1)


def cmd_backup(c, args):
    """Download files of the data directory through /rest/resource, before a change."""
    out_root = os.path.realpath(args.out)
    saved, todo = [], [(p.strip("/"), 0) for p in args.paths]
    while todo:
        p, depth = todo.pop()
        quoted = urllib.parse.quote(p)
        st, ct, raw = c.call("GET", c.url("rest", f"resource/{quoted}", [("operation", "metadata"), ("format", "json")]))
        if st >= 400:
            sys.exit(f"{p}: HTTP {st}")
        meta = json.loads(raw).get("ResourceMetadata", {})
        if meta.get("type") == "directory":
            st, ct, raw = c.call("GET", c.url("rest", f"resource/{quoted}", [("format", "json")]))
            kids = json.loads(raw).get("ResourceDirectory", {}).get("children", {}) if st < 400 else {}
            kids = as_list(kids.get("child")) if isinstance(kids, dict) else []
            if depth < 8:
                todo += [(f"{p}/{k['name']}", depth + 1) for k in kids if k.get("name")]
            continue
        dest = os.path.realpath(os.path.join(out_root, p))
        if not dest.startswith(out_root + os.sep):
            sys.exit(f"Refusing to write outside {args.out}: {p}")
        st, ct, raw = c.call("GET", c.url("rest", f"resource/{quoted}"))
        if st >= 400:
            sys.exit(f"{p}: HTTP {st}")
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, "wb") as fh:
            fh.write(raw)
        saved.append(p)
    print(json.dumps({"saved": len(saved), "to": args.out, "files": sorted(saved)}, indent=2, ensure_ascii=False))


def cmd_upload(c, args):
    need_yes(args, "upload data")
    ext = os.path.splitext(args.file)[1].lower()
    if ext not in UPLOADS:
        sys.exit("Supported here: .zip (shapefile), .gpkg, .tif/.tiff. Use 'request' or the importer for the rest.")
    kind, fmt, ctype = UPLOADS[ext]
    # PUT on an existing store may append to or replace its data: make that explicit
    st, _, _ = c.call("GET", c.url("rest", f"workspaces/{q(args.workspace)}/{kind}/{q(args.store)}.json",
                                   [("quietOnNotFound", "true")]))
    if st == 200 and not args.overwrite:
        sys.exit(f"Store {args.workspace}:{args.store} already exists; pass --overwrite only if replacing it is intended.")
    if st not in (200, 404):
        sys.exit(f"Could not check the store first: HTTP {st}")
    params = [("configure", args.configure)]
    if kind == "datastores":
        if args.overwrite:
            params.append(("update", "overwrite"))
        if args.charset:
            params.append(("charset", args.charset))
    with open(args.file, "rb") as fh:
        data = fh.read()
    st, ct, raw = c.call("PUT", c.url("rest", f"workspaces/{q(args.workspace)}/{kind}/{q(args.store)}/file.{fmt}", params),
                         data, ctype, timeout=900)
    show(st, parse(ct, raw))


def cmd_style(c, args):
    need_yes(args, "create or replace a style")
    with open(args.file, "rb") as fh:
        data = fh.read()
    ctype = style_type(args.file, data)
    base = f"workspaces/{q(args.workspace)}/styles" if args.workspace != "-" else "styles"
    st, _, _ = c.call("GET", c.url("rest", f"{base}/{q(args.name)}.json", [("quietOnNotFound", "true")]))
    if st == 200:
        st, ct, raw = c.call("PUT", c.url("rest", f"{base}/{q(args.name)}", [("raw", "true")] if args.raw else None), data, ctype)
        action = "replaced"
    elif st == 404:
        p = [("name", args.name)] + ([("raw", "true")] if args.raw else [])
        st, ct, raw = c.call("POST", c.url("rest", base, p), data, ctype)
        action = "created"
    else:
        sys.exit(f"Could not check the style first: HTTP {st}")
    show(st, {"action": action if st < 400 else "failed", "content_type": ctype, "response": parse(ct, raw)})


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("about", help="GeoServer/GeoTools/GWC versions and modules")
    g = sub.add_parser("get", help="GET a path under /rest/ (or /gwc/rest/ with --gwc)")
    g.add_argument("path")
    g.add_argument("--gwc", action="store_true")
    g.add_argument("--param", action="append", help="k=v, repeatable")
    k = sub.add_parser("check", help="render every layer once and list the broken ones (read-only)")
    k.add_argument("--workspace")
    k.add_argument("--max", type=int, default=500)
    k.add_argument("--only-broken", action="store_true")
    b = sub.add_parser("backup", help="copy data-directory files locally via /rest/resource (read-only)")
    b.add_argument("paths", nargs="+")
    b.add_argument("--out", required=True)
    r = sub.add_parser("request", help="any method; write methods need --yes")
    r.add_argument("method")
    r.add_argument("path")
    r.add_argument("body", nargs="?", help="body file")
    r.add_argument("--gwc", action="store_true")
    r.add_argument("--param", action="append")
    r.add_argument("--content-type")
    u = sub.add_parser("upload", help="create a store from a shapefile .zip, .gpkg or GeoTIFF")
    u.add_argument("workspace")
    u.add_argument("store")
    u.add_argument("file")
    u.add_argument("--configure", choices=["first", "none", "all"], default="first")
    u.add_argument("--overwrite", action="store_true")
    u.add_argument("--charset")
    s = sub.add_parser("style", help="create or replace a style ('-' as workspace for a global style)")
    s.add_argument("workspace")
    s.add_argument("name")
    s.add_argument("file")
    s.add_argument("--raw", action="store_true", help="store the file exactly as written")
    w = sub.add_parser("gwc-status", help="running/pending tile tasks")
    w.add_argument("layer", nargs="?")
    e = sub.add_parser("gwc-seed", help="start a seed/reseed/truncate task")
    e.add_argument("layer")
    e.add_argument("--gridset", required=True)
    e.add_argument("--zoom", required=True, metavar="START-STOP")
    e.add_argument("--format", default="image/png")
    e.add_argument("--type", choices=["seed", "reseed", "truncate"], default="seed")
    e.add_argument("--threads", type=int, default=1)
    e.add_argument("--bbox", help="minx,miny,maxx,maxy in the gridset CRS")
    t = sub.add_parser("gwc-truncate", help="drop all cached tiles of a layer")
    t.add_argument("layer")
    rl = sub.add_parser("reload", help="re-read catalog and configuration from disk")
    rs = sub.add_parser("reset", help="drop store, schema and authentication caches")
    for p in (r, u, s, e, t, rl, rs):
        p.add_argument("--yes", action="store_true", help="confirm the write")

    args = ap.parse_args()
    c = Client()

    if args.cmd in ("about", "check", "backup", "upload", "style"):
        return globals()[f"cmd_{args.cmd}"](c, args)
    if args.cmd == "get":
        accept = None if re.search(r"\.\w+$", args.path) else "application/json"
        st, ct, raw = c.call("GET", c.url("gwc/rest" if args.gwc else "rest", args.path, params_of(args.param)), accept=accept)
        return show(st, parse(ct, raw))
    if args.cmd == "request":
        m = args.method.upper()
        if m in WRITE_METHODS:
            need_yes(args, f"send {m}")
        body, ctype = None, None
        if args.body:
            with open(args.body, "rb") as fh:
                body = fh.read()
            ctype = args.content_type or body_type(args.body, body)
        st, ct, raw = c.call(m, c.url("gwc/rest" if args.gwc else "rest", args.path, params_of(args.param)), body, ctype)
        return show(st, parse(ct, raw))
    if args.cmd == "gwc-status":
        st, ct, raw = c.call("GET", c.url("gwc/rest", f"seed/{q(args.layer)}.json" if args.layer else "seed.json"))
        data = parse(ct, raw)
        if st < 400 and isinstance(data, dict):
            keys = ("tiles_done", "tiles_total", "seconds_left", "task_id", "status")
            names = {-1: "aborted", 0: "pending", 1: "running", 2: "done"}
            data = [dict(zip(keys, row)) for row in data.get("long-array-array", [])]
            for d in data:
                d["status"] = names.get(d.get("status"), d.get("status"))
        return show(st, data)
    if args.cmd == "gwc-seed":
        need_yes(args, f"start a {args.type} task")
        m = re.fullmatch(r"(\d+)-(\d+)", args.zoom)
        if not m or int(m[1]) > int(m[2]):
            sys.exit("--zoom must be START-STOP, e.g. 0-8")
        root = ET.Element("seedRequest")
        ET.SubElement(root, "name").text = args.layer
        if args.bbox:
            coords = ET.SubElement(ET.SubElement(root, "bounds"), "coords")
            vals = [float(v) for v in args.bbox.split(",")]
            if len(vals) != 4:
                sys.exit("--bbox needs four numbers")
            for v in vals:
                ET.SubElement(coords, "double").text = str(v)
        for tag, val in (("gridSetId", args.gridset), ("zoomStart", m[1]), ("zoomStop", m[2]),
                         ("format", args.format), ("type", args.type), ("threadCount", str(args.threads))):
            ET.SubElement(root, tag).text = val
        st, ct, raw = c.call("POST", c.url("gwc/rest", f"seed/{q(args.layer)}.xml"), ET.tostring(root), "text/xml")
        return show(st, parse(ct, raw))
    if args.cmd == "gwc-truncate":
        need_yes(args, "drop cached tiles")
        root = ET.Element("truncateLayer")
        ET.SubElement(root, "layerName").text = args.layer
        st, ct, raw = c.call("POST", c.url("gwc/rest", "masstruncate"), ET.tostring(root), "text/xml")
        return show(st, parse(ct, raw))
    need_yes(args, args.cmd)
    st, ct, raw = c.call("POST", c.url("rest", args.cmd), b"")
    return show(st, parse(ct, raw))


if __name__ == "__main__":
    main()
