#!/usr/bin/env python3
"""Validate UGStore catalog apps.json (schema + optional remote/asset checks).

Usage:
  python3 scripts/validate_catalog.py [apps.json] [--check-remote] [--check-assets] [--app APPNAME]

--check-remote  fetch registered sources declared in top-level "sources" and
                validate their allowlisted app entries.
--check-assets  stream every UPK asset referenced by the catalog (and validated
                remote entries), checking declared size and SHA-256. Slow for
                large packages; combine with --app to limit to one appname.
"""
import argparse
import hashlib
import ipaddress
import json
import re
import socket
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
DISPLAY_VERSION_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._+~-]{0,31}$")
SHA_RE = re.compile(r"^[0-9a-f]{64}$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
PARAM_KEY_RE = re.compile(r"^[A-Za-z0-9_.-]{1,64}$")
MAX_SOURCES = 100
MAX_NAMES_PER_SOURCE = 200
MAX_ASSETS = 50
MAX_INSTALL_PARAMS = 20
MAX_ASSET_BYTES = 2 << 30
ROOT_KEYS = {"apps", "sources"}
APP_KEYS = {
    "appname", "display_name", "subtitle", "description", "homepage_url",
    "updated_at", "version", "upk_version", "service_port", "icon_url",
    "download_count", "app_type", "category", "platforms", "post_install_note",
    "release_notes", "build_source", "install_params", "download_urls",
    "download_url", "assets", "gateway_probe",
}
ASSET_KEYS = {"kind", "platform", "url", "file_name", "label", "size", "sha256", "extract_code"}
SOURCE_KEYS = {"url", "appnames"}
GATEWAY_PROBE_KEYS = {"path", "match"}
INSTALL_PARAM_KEYS = {"key", "name", "description"}


def err(errors, where, msg):
    errors.append(f"{where}: {msg}")


def check_keys(obj, allowed, errors, where):
    for k in obj:
        if k not in allowed:
            err(errors, where, f"unknown field {k!r}")


def is_forbidden_ip(ip):
    return (ip.is_private or ip.is_loopback or ip.is_link_local or
            ip.is_multicast or ip.is_reserved or ip.is_unspecified or not ip.is_global)


def assert_public_url(url, allow_private=False):
    if allow_private:
        return
    u = urllib.parse.urlparse(url)
    host = (u.hostname or "").lower()
    if not host:
        raise ValueError("URL has no host")
    if host == "localhost" or host.endswith(".localhost"):
        raise ValueError(f"non-public host {host}")
    try:
        infos = socket.getaddrinfo(host, None)
    except OSError as exc:
        raise ValueError(f"DNS resolution failed for {host}: {exc}")
    for info in infos:
        addr = info[4][0].split("%", 1)[0]
        try:
            ip = ipaddress.ip_address(addr)
        except ValueError:
            continue
        if is_forbidden_ip(ip):
            raise ValueError(f"host {host} resolves to non-public address {addr}")


class SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    def __init__(self, allow_private=False):
        super().__init__()
        self.allow_private = allow_private

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        assert_public_url(newurl, allow_private=self.allow_private)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def open_url(url, headers, timeout=15, allow_private=False):
    assert_public_url(url, allow_private=allow_private)
    opener = urllib.request.build_opener(SafeRedirectHandler(allow_private=allow_private))
    req = urllib.request.Request(url, headers=headers)
    return opener.open(req, timeout=timeout)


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


def check_text(app, errors, where, field, limit, required=False):
    if field not in app or app.get(field) is None:
        if required:
            err(errors, where, f"{field} is required")
        return
    val = app.get(field)
    if not isinstance(val, str):
        err(errors, where, f"{field} must be a string")
        return
    if required and not val.strip():
        err(errors, where, f"{field} must not be empty")
    if len(val) > limit:
        err(errors, where, f"{field} too long ({len(val)} > {limit})")


def validate_app(app, where, errors):
    if not isinstance(app, dict):
        err(errors, where, "app entry must be an object")
        return None
    check_keys(app, APP_KEYS, errors, where)
    name = app.get("appname")
    if not isinstance(name, str) or not APPNAME_RE.match(name):
        err(errors, where, f"invalid appname: {name!r}")
        name = None
    check_text(app, errors, where, "display_name", 120, required=True)
    check_text(app, errors, where, "subtitle", 120)
    check_text(app, errors, where, "description", 4000)
    check_text(app, errors, where, "post_install_note", 4000)
    check_text(app, errors, where, "release_notes", 4000)

    ver = app.get("upk_version")
    if not isinstance(ver, str) or not VERSION_RE.match(ver):
        err(errors, where, f"upk_version must be x.y.z.0000, got {ver!r}")
    if "version" in app and app.get("version") is not None:
        if not isinstance(app["version"], str) or not DISPLAY_VERSION_RE.match(app["version"]):
            err(errors, where, f"invalid version {app.get('version')!r}")
    cat = app.get("category")
    if cat is not None and cat not in CATEGORIES:
        err(errors, where, f"invalid category {cat!r}")
    if "app_type" in app and app.get("app_type") is not None and app.get("app_type") not in ("native", "docker"):
        err(errors, where, f"invalid app_type {app.get('app_type')!r}")
    if "build_source" in app and app.get("build_source") is not None and app.get("build_source") not in ("ci", "manual"):
        err(errors, where, f"invalid build_source {app.get('build_source')!r}")
    if "download_count" in app and app.get("download_count") is not None:
        dc = app.get("download_count")
        if not isinstance(dc, int) or isinstance(dc, bool) or dc < 0 or dc > 1_000_000_000:
            err(errors, where, f"invalid download_count {dc!r}")
    for field in ("homepage_url", "icon_url"):
        if field in app:
            check_url(errors, where + "." + field, app.get(field), required=False)
    if "updated_at" in app and app.get("updated_at") is not None:
        if not isinstance(app["updated_at"], str) or not DATE_RE.match(app["updated_at"]):
            err(errors, where, f"updated_at must be YYYY-MM-DD, got {app.get('updated_at')!r}")
    if "service_port" in app and app["service_port"] is not None:
        if not isinstance(app["service_port"], int) or isinstance(app["service_port"], bool) or not (0 < app["service_port"] < 65536):
            err(errors, where, f"invalid service_port {app.get('service_port')!r}")

    if "gateway_probe" in app:
        gp = app.get("gateway_probe")
        if not isinstance(gp, dict):
            err(errors, where, "gateway_probe must be an object")
        else:
            check_keys(gp, GATEWAY_PROBE_KEYS, errors, where + ".gateway_probe")
            path = gp.get("path")
            match = gp.get("match")
            if not isinstance(path, str) or not path.startswith("/") or len(path) > 300:
                err(errors, where, "gateway_probe.path must start with / and be <=300 chars")
            if not isinstance(match, str) or not match.strip() or len(match) > 300:
                err(errors, where, "gateway_probe.match must be a non-empty string <=300 chars")

    if "install_params" in app and app["install_params"] is not None:
        ip = app["install_params"]
        if not isinstance(ip, list):
            err(errors, where, "install_params must be an array")
        elif len(ip) > MAX_INSTALL_PARAMS:
            err(errors, where, f"install_params has too many items ({len(ip)} > {MAX_INSTALL_PARAMS})")
        else:
            seen = set()
            for i, p in enumerate(ip):
                pw = where + f".install_params[{i}]"
                if not isinstance(p, dict):
                    err(errors, pw, "invalid install parameter")
                    continue
                check_keys(p, INSTALL_PARAM_KEYS, errors, pw)
                key = p.get("key")
                if not isinstance(key, str) or not PARAM_KEY_RE.match(key):
                    err(errors, pw, "invalid key")
                elif key in seen:
                    err(errors, pw, f"duplicate key {key}")
                else:
                    seen.add(key)
                pname = p.get("name")
                if not isinstance(pname, str) or not pname.strip() or len(pname) > 80:
                    err(errors, pw, "name is required (<=80 chars)")
                pdesc = p.get("description")
                if pdesc is not None and (not isinstance(pdesc, str) or len(pdesc) > 300):
                    err(errors, pw, "description must be a string <=300 chars")

    assets = app.get("assets")
    upk_by_arch = {}
    if assets is None:
        err(errors, where, "assets is required")
        assets = []
    elif not isinstance(assets, list):
        err(errors, where, "assets must be an array")
        assets = []
    elif len(assets) > MAX_ASSETS:
        err(errors, where, f"too many assets ({len(assets)} > {MAX_ASSETS})")
    if isinstance(assets, list):
        for i, a in enumerate(assets):
            aw = where + f".assets[{i}]"
            if not isinstance(a, dict):
                err(errors, aw, "asset must be an object")
                continue
            check_keys(a, ASSET_KEYS, errors, aw)
            kind = a.get("kind")
            if kind not in ("upk", "file", "link"):
                err(errors, aw, f"invalid kind {kind!r}")
                continue
            platform = a.get("platform")
            if platform is not None and platform not in ARCHES:
                err(errors, aw, f"invalid platform {platform!r}")
            check_url(errors, aw + ".url", a.get("url"))
            if "label" in a and (not isinstance(a["label"], str) or len(a["label"]) > 120):
                err(errors, aw, "label must be a string <=120 chars")
            if kind == "upk":
                if platform not in ARCHES:
                    err(errors, aw, f"upk platform must be amd64/arm64, got {platform!r}")
                elif platform in upk_by_arch:
                    err(errors, aw, f"duplicate upk asset for {platform}")
                sha = a.get("sha256")
                if not isinstance(sha, str) or not SHA_RE.match(sha):
                    err(errors, aw, "upk asset requires lowercase 64-hex sha256")
                size = a.get("size")
                if size is not None and (not isinstance(size, int) or isinstance(size, bool) or size <= 0):
                    err(errors, aw, "size must be a positive integer")
                fn = a.get("file_name")
                if fn is not None:
                    if not isinstance(fn, str) or not fn or "/" in fn or "\\" in fn or ".." in fn or not fn.lower().endswith(".upk"):
                        err(errors, aw, "file_name must be a plain .upk filename")
                if platform in ARCHES and platform not in upk_by_arch:
                    upk_by_arch[platform] = a

    urls = app.get("download_urls")
    if urls is not None:
        if not isinstance(urls, dict):
            err(errors, where, "download_urls must be an object")
        else:
            for arch, u in urls.items():
                if arch not in ARCHES:
                    err(errors, where + f".download_urls.{arch}", "unknown architecture")
                clean_u = check_url(errors, where + f".download_urls.{arch}", u)
                if clean_u and arch in upk_by_arch:
                    asset_u = upk_by_arch[arch].get("url")
                    if isinstance(asset_u, str) and asset_u.strip() != clean_u:
                        err(errors, where + f".download_urls.{arch}", "must match assets upk URL for this architecture")
    if "download_url" in app:
        check_url(errors, where + ".download_url", app.get("download_url"), required=False)

    plats = app.get("platforms")
    if "platforms" in app and app.get("platforms") is not None:
        if not isinstance(plats, list) or not plats or any(p not in ARCHES for p in plats) or len(set(plats)) != len(plats):
            err(errors, where, f"platforms must be a non-empty unique subset of {ARCHES}")
    if not isinstance(plats, list) or not plats:
        plats = list(upk_by_arch.keys()) or list((urls or {}).keys()) or ARCHES
    for arch in plats:
        if arch not in upk_by_arch:
            err(errors, where, f"no upk asset with sha256 for platform {arch}")
    for arch in upk_by_arch:
        if isinstance(plats, list) and arch not in plats:
            err(errors, where, f"upk asset platform {arch} is not listed in platforms")
    return name


def load_json_url(url, timeout=15, allow_private=False):
    headers = {"User-Agent": "ugstore-catalog-validator/1.0", "Accept-Encoding": "identity"}
    with open_url(url, headers, timeout=timeout, allow_private=allow_private) as resp:
        if resp.status != 200:
            raise ValueError(f"HTTP {resp.status}")
        raw = resp.read((5 << 20) + 1)
        if len(raw) > 5 << 20:
            raise ValueError("response too large")
        return json.loads(raw.decode("utf-8"))


def verify_asset_download(asset, where, errors, timeout=120, allow_private=False):
    url = asset.get("url")
    want_sha = asset.get("sha256")
    want_size = asset.get("size")
    if not isinstance(url, str) or not url.startswith(("http://", "https://")):
        return
    if not isinstance(want_sha, str) or not SHA_RE.match(want_sha):
        return
    if want_size is not None and (not isinstance(want_size, int) or isinstance(want_size, bool) or want_size <= 0):
        return
    headers = {"User-Agent": "ugstore-catalog-validator/1.0", "Accept-Encoding": "identity"}
    try:
        with open_url(url, headers, timeout=timeout, allow_private=allow_private) as resp:
            if resp.status != 200:
                raise ValueError(f"HTTP {resp.status}")
            clen = resp.headers.get("Content-Length")
            if clen is not None:
                try:
                    clen_i = int(clen)
                except ValueError:
                    clen_i = None
                if clen_i is not None and want_size is not None and clen_i != want_size:
                    err(errors, where, f"Content-Length {clen} != declared size {want_size}")
                if clen_i is not None and clen_i > MAX_ASSET_BYTES:
                    raise ValueError(f"asset too large ({clen_i} > {MAX_ASSET_BYTES})")
            h = hashlib.sha256()
            total = 0
            while True:
                chunk = resp.read(1 << 20)
                if not chunk:
                    break
                total += len(chunk)
                if total > MAX_ASSET_BYTES:
                    raise ValueError(f"asset too large (> {MAX_ASSET_BYTES} bytes)")
                h.update(chunk)
        if want_size is not None and total != want_size:
            err(errors, where, f"downloaded size {total} != declared size {want_size}")
        if h.hexdigest() != want_sha:
            err(errors, where, f"sha256 mismatch: downloaded {h.hexdigest()} != declared {want_sha}")
    except Exception as exc:  # noqa: BLE001
        err(errors, where, f"download failed: {exc}")


def upk_assets(app):
    out = []
    for i, a in enumerate(app.get("assets") or []):
        if isinstance(a, dict) and a.get("kind") == "upk":
            out.append((f"assets[{i}]", a))
    return out


def validate_catalog(data, errors, check_remote=False, check_assets=False, only_app=None, allow_private=False):
    if not isinstance(data, dict):
        err(errors, "root", "must be an object")
        return
    check_keys(data, ROOT_KEYS, errors, "root")
    apps = data.get("apps")
    if not isinstance(apps, list) or not apps:
        err(errors, "root", "apps must be a non-empty array")
        return
    seen = set()
    inline = set()
    asset_jobs = []
    matched_only = False
    for i, app in enumerate(apps):
        name = validate_app(app, f"apps[{i}]", errors)
        if name:
            if name in seen:
                err(errors, f"apps[{i}]", f"duplicate appname {name}")
            seen.add(name)
            inline.add(name)
        if name and only_app == name:
            matched_only = True
        if check_assets and isinstance(app, dict) and (only_app is None or name == only_app):
            for aw, asset in upk_assets(app):
                asset_jobs.append((f"apps[{i}].{aw}", asset))

    sources = data.get("sources", [])
    if sources is None:
        sources = []
    if not isinstance(sources, list):
        err(errors, "root.sources", "must be an array")
        return
    if len(sources) > MAX_SOURCES:
        err(errors, "root.sources", f"too many sources ({len(sources)} > {MAX_SOURCES})")
    source_urls = set()
    registered_names = set()
    for i, src in enumerate(sources):
        sw = f"sources[{i}]"
        if not isinstance(src, dict):
            err(errors, sw, "must be an object")
            continue
        check_keys(src, SOURCE_KEYS, errors, sw)
        url = check_url(errors, sw + ".url", src.get("url"))
        if url:
            if url in source_urls:
                err(errors, sw, "duplicate source URL")
            source_urls.add(url)
        names = src.get("appnames")
        if not isinstance(names, list) or not names:
            err(errors, sw, "appnames must be a non-empty array")
            names = []
        if len(names) > MAX_NAMES_PER_SOURCE:
            err(errors, sw, f"too many appnames ({len(names)} > {MAX_NAMES_PER_SOURCE})")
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
            if n == only_app:
                matched_only = True
        if check_remote and url:
            try:
                remote = load_json_url(url, allow_private=allow_private)
                if not isinstance(remote, dict) or not isinstance(remote.get("apps"), list):
                    err(errors, sw, "remote source must contain an apps array")
                    continue
                remote_names = {}
                for rapp in remote["apps"]:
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
                        if check_assets and (only_app is None or n == only_app):
                            for aw, asset in upk_assets(remote_names[n]):
                                asset_jobs.append((f"{sw}({n}).{aw}", asset))
            except Exception as exc:  # noqa: BLE001
                err(errors, sw, f"fetch failed: {exc}")
    if only_app and not matched_only:
        err(errors, "root", f"app {only_app} not found")
    if check_assets:
        verified = set()
        for where, asset in asset_jobs:
            url = asset.get("url")
            if isinstance(url, str) and url in verified:
                continue
            if isinstance(url, str):
                verified.add(url)
            verify_asset_download(asset, where, errors, allow_private=allow_private)


def main():
    parser = argparse.ArgumentParser(description="Validate UGStore catalog apps.json")
    parser.add_argument("path", nargs="?", default="apps.json")
    parser.add_argument("--check-remote", action="store_true", help="validate registered sources")
    parser.add_argument("--check-assets", action="store_true", help="download UPK assets and verify size/sha256")
    parser.add_argument("--app", metavar="APPNAME", help="limit --check-assets to one appname")
    parser.add_argument("--allow-private", action="store_true", help="allow loopback/private URLs (local testing only)")
    args = parser.parse_args()
    errors = []
    try:
        with open(args.path, encoding="utf-8") as f:
            data = json.load(f)
    except Exception as exc:  # noqa: BLE001
        print(f"{args.path}: invalid JSON: {exc}", file=sys.stderr)
        return 1
    validate_catalog(data, errors, check_remote=args.check_remote, check_assets=args.check_assets, only_app=args.app, allow_private=args.allow_private)
    if errors:
        for e in errors:
            print("ERROR:", e, file=sys.stderr)
        return 1
    print(f"OK: {len(data.get('apps', []))} apps, {len(data.get('sources', []) or [])} sources validated")
    return 0


if __name__ == "__main__":
    sys.exit(main())
