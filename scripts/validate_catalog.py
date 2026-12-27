#!/usr/bin/env python3
"""Validate UGStore catalog apps.json (schema + optional remote source checks).

Usage: python3 scripts/validate_catalog.py [apps.json] [--check-remote]
"""
import json
import re
import sys
import urllib.parse
import urllib.request

CATEGORIES = {
    "ai", "network", "utility", "media", "automation",
    "download", "content", "system", "browser", "game",
}
ARCHES = ["amd64", "arm64"]
APPNAME_RE = re.compile(r"^[a-z0-9][a-z0-9._-]*\.[a-z0-9][a-z0-9._-]*(\.[a-z0-9][a-z0-9._-]*)?$")
VERSION_RE = re.compile(r"^\d+\.\d+\.\d+\.\d{4}$")
SHA_RE = re.compile(r"^[0-9a-f]{64}$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def err(errors, where, msg):
    errors.append(f"{where}: {msg}")


def check_url(errors, where, value, required=True):
    if not isinstance(value, str) or not value.strip():
        if required:
            err(errors, where, "URL is required")
        return None
    value = value.strip()
    u = urllib.parse.urlparse(value)
    if u.scheme not in ("http", "https") or not u.netloc:
        err(errors, where, f"invalid URL: {value}")
        return None
    if u.username or u.password:
        err(errors, where, "URL must not contain credentials")
        return None
    return value


def validate_app(app, where, errors):
    if not isinstance(app, dict):
        err(errors, where, "app entry must be an object")
        return None
    name = app.get("appname")
    if not isinstance(name, str) or not APPNAME_RE.match(name):
        err(errors, where, f"invalid appname: {name!r}")
        name = None
    disp = app.get("display_name")
    if not isinstance(disp, str) or not disp.strip():
        err(errors, where, "display_name is required")
    ver = app.get("upk_version")
    if not isinstance(ver, str) or not VERSION_RE.match(ver):
        err(errors, where, f"upk_version must be x.y.z.0000, got {ver!r}")
    cat = app.get("category")
    if cat is not None and cat not in CATEGORIES:
        err(errors, where, f"invalid category {cat!r}")
    if "homepage_url" in app:
        check_url(errors, where + ".homepage_url", app.get("homepage_url"), required=False)
    if "updated_at" in app and app.get("updated_at") is not None:
        if not isinstance(app["updated_at"], str) or not DATE_RE.match(app["updated_at"]):
            err(errors, where, f"updated_at must be YYYY-MM-DD, got {app.get('updated_at')!r}")
    if "service_port" in app and app["service_port"] is not None:
        if not isinstance(app["service_port"], int) or not (0 < app["service_port"] < 65536):
            err(errors, where, f"invalid service_port {app.get('service_port')!r}")
    if "platforms" in app and app["platforms"] is not None:
        plats = app["platforms"]
        if not isinstance(plats, list) or not plats or any(p not in ARCHES for p in plats):
            err(errors, where, f"platforms must be subset of {ARCHES}")
    if "install_params" in app and app["install_params"] is not None:
        ip = app["install_params"]
        if not isinstance(ip, list):
            err(errors, where, "install_params must be an array")
        else:
            seen = set()
            for i, p in enumerate(ip):
                if not isinstance(p, dict) or not isinstance(p.get("key"), str) or not re.match(r"^[A-Za-z0-9_.-]{1,64}$", p.get("key", "")):
                    err(errors, where + f".install_params[{i}]", "invalid key")
                elif p["key"] in seen:
                    err(errors, where + f".install_params[{i}]", f"duplicate key {p['key']}")
                else:
                    seen.add(p["key"])

    assets = app.get("assets")
    upk_by_arch = {}
    if assets is not None:
        if not isinstance(assets, list):
            err(errors, where, "assets must be an array")
            assets = []
        for i, a in enumerate(assets):
            aw = where + f".assets[{i}]"
            if not isinstance(a, dict):
                err(errors, aw, "asset must be an object")
                continue
            kind = a.get("kind")
            if kind not in ("upk", "file", "link"):
                err(errors, aw, f"invalid kind {kind!r}")
                continue
            platform = a.get("platform")
            if kind == "upk":
                if platform not in ARCHES:
                    err(errors, aw, f"upk platform must be amd64/arm64, got {platform!r}")
                elif platform in upk_by_arch:
                    err(errors, aw, f"duplicate upk asset for {platform}")
                check_url(errors, aw + ".url", a.get("url"))
                sha = a.get("sha256")
                if not isinstance(sha, str) or not SHA_RE.match(sha):
                    err(errors, aw, "upk asset requires lowercase 64-hex sha256")
                size = a.get("size")
                if size is not None and (not isinstance(size, int) or size <= 0):
                    err(errors, aw, "size must be a positive integer")
                if platform in ARCHES and platform not in upk_by_arch:
                    upk_by_arch[platform] = a
            else:
                check_url(errors, aw + ".url", a.get("url"))
    urls = app.get("download_urls")
    if urls is not None:
        if not isinstance(urls, dict):
            err(errors, where, "download_urls must be an object")
        else:
            for arch, u in urls.items():
                if arch not in ARCHES:
                    err(errors, where + f".download_urls.{arch}", "unknown architecture")
                check_url(errors, where + f".download_urls.{arch}", u)
    if "download_url" in app:
        check_url(errors, where + ".download_url", app.get("download_url"), required=False)

    plats = app.get("platforms")
    if not isinstance(plats, list) or not plats:
        plats = list(upk_by_arch.keys()) or list((urls or {}).keys()) or ARCHES
    for arch in plats:
        if arch not in upk_by_arch:
            err(errors, where, f"no upk asset with sha256 for platform {arch}")
    return name


def load_json_url(url, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": "ugstore-catalog-validator/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        if resp.status != 200:
            raise ValueError(f"HTTP {resp.status}")
        return json.loads(resp.read().decode("utf-8"))


def validate_catalog(data, errors, check_remote=False):
    if not isinstance(data, dict):
        err(errors, "root", "must be an object")
        return
    apps = data.get("apps")
    if not isinstance(apps, list) or not apps:
        err(errors, "root", "apps must be a non-empty array")
        return
    seen = set()
    inline = set()
    for i, app in enumerate(apps):
        name = validate_app(app, f"apps[{i}]", errors)
        if name:
            if name in seen:
                err(errors, f"apps[{i}]", f"duplicate appname {name}")
            seen.add(name)
            inline.add(name)

    sources = data.get("sources", [])
    if sources is None:
        sources = []
    if not isinstance(sources, list):
        err(errors, "root.sources", "must be an array")
        return
    source_urls = set()
    registered_names = set()
    for i, src in enumerate(sources):
        sw = f"sources[{i}]"
        if not isinstance(src, dict):
            err(errors, sw, "must be an object")
            continue
        url = check_url(errors, sw + ".url", src.get("url"))
        if url:
            if url in source_urls:
                err(errors, sw, "duplicate source URL")
            source_urls.add(url)
        names = src.get("appnames")
        if not isinstance(names, list) or not names:
            err(errors, sw, "appnames must be a non-empty array")
            names = []
        clean_names = []
        for n in names:
            if not isinstance(n, str) or not APPNAME_RE.match(n):
                err(errors, sw, f"invalid appname {n!r}")
                continue
            if n in clean_names:
                err(errors, sw, f"duplicate appname {n}")
                continue
            if n in inline:
                err(errors, sw, f"appname {n} is already an inline app")
            if n in registered_names:
                err(errors, sw, f"appname {n} is registered by another source")
            clean_names.append(n)
            registered_names.add(n)
        if check_remote and url:
            try:
                remote = load_json_url(url)
                if not isinstance(remote, dict) or not isinstance(remote.get("apps"), list):
                    err(errors, sw, "remote source must contain an apps array")
                    continue
                remote_names = {}
                for j, rapp in enumerate(remote["apps"]):
                    if isinstance(rapp, dict) and isinstance(rapp.get("appname"), str):
                        remote_names[rapp["appname"]] = rapp
                for n in clean_names:
                    if n not in remote_names:
                        err(errors, sw, f"remote source does not contain appname {n}")
                    else:
                        sub = []
                        validate_app(remote_names[n], f"{sw}({n})", sub)
                        for e in sub:
                            err(errors, sw, e.split(": ", 1)[-1])
            except Exception as exc:  # noqa: BLE001
                err(errors, sw, f"fetch failed: {exc}")


def main():
    args = sys.argv[1:]
    check_remote = "--check-remote" in args
    args = [a for a in args if a != "--check-remote"]
    path = args[0] if args else "apps.json"
    errors = []
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except Exception as exc:  # noqa: BLE001
        print(f"{path}: invalid JSON: {exc}", file=sys.stderr)
        return 1
    validate_catalog(data, errors, check_remote=check_remote)
    if errors:
        for e in errors:
            print("ERROR:", e, file=sys.stderr)
        return 1
    print(f"OK: {len(data.get('apps', []))} apps, {len(data.get('sources', []) or [])} sources validated")
    return 0


if __name__ == "__main__":
    sys.exit(main())
