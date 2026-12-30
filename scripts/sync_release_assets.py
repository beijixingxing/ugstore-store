#!/usr/bin/env python3
"""Sync the latest catalog UPK assets to a GitHub Release.

The release at --tag contains only the latest per-app UPK files referenced by
the catalog (apps.json). Existing assets that are no longer referenced or whose
size/digest changed are removed; missing assets are downloaded from their
catalog URL, verified against declared size/SHA-256 and uploaded.

Requires GH_TOKEN with contents:write when not using --plan-only.
"""
import argparse
import hashlib
import http.client
import json
import os
import shutil
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

API_BASE = "https://api.github.com"
UPLOAD_BASE = "https://uploads.github.com"
RELEASE_NAME = "UGStore 应用资产（最新版本）"


def log(msg):
    print(msg, flush=True)


def desired_assets(catalog):
    out = []
    seen = set()
    for app in catalog.get("apps") or []:
        for i, a in enumerate(app.get("assets") or []):
            if not isinstance(a, dict) or a.get("kind") != "upk":
                continue
            url = a.get("url")
            name = a.get("file_name") or (os.path.basename(urllib.parse.urlparse(url).path) if url else "")
            if not name or not url or not a.get("sha256"):
                raise SystemExit(f"invalid upk asset in {app.get('appname')} assets[{i}]")
            if name in seen:
                raise SystemExit(f"duplicate release asset file_name: {name}")
            seen.add(name)
            out.append({
                "appname": app.get("appname"),
                "display_name": app.get("display_name") or app.get("appname"),
                "version": app.get("upk_version") or "",
                "platform": a.get("platform") or "",
                "name": name,
                "url": url,
                "size": a.get("size"),
                "sha256": a.get("sha256"),
                "label": a.get("label") or "",
            })
    return out


def release_body(catalog, assets):
    lines = [
        "已上架应用的最新版本 UPK 安装包（仅保留当前目录中每个应用的最新版本，amd64 / arm64）。",
        "",
        "| 应用 | 版本 | 平台 |",
        "|---|---|---|",
    ]
    by_app = {}
    for a in assets:
        by_app.setdefault((a["appname"], a["display_name"], a["version"]), []).append(a["platform"])
    for (_, name, ver), plats in by_app.items():
        lines.append(f"| {name} | {ver} | {' / '.join(sorted(p for p in plats if p))} |")
    lines += [
        "",
        "下载地址、文件大小与 SHA-256 以仓库根目录 `apps.json` 的 `assets[]` 为准；本 Release 由 GitHub Actions 在目录更新时自动同步，仅发布最新版本。",
    ]
    return "\n".join(lines)


def gh_request(token, method, url, payload=None, allow_404=False):
    data = None
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "ugstore-release-sync/1.0",
    }
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            body = resp.read()
            if not body:
                return resp.status, None
            try:
                return resp.status, json.loads(body.decode("utf-8"))
            except ValueError:
                return resp.status, body
    except urllib.error.HTTPError as exc:
        body = exc.read()
        if allow_404 and exc.code == 404:
            return 404, None
        raise RuntimeError(f"GitHub API {method} {url} -> HTTP {exc.code}: {body[:500]!r}")


def download_verified(asset, dest):
    url = asset["url"]
    sha = asset["sha256"]
    want_size = asset.get("size")
    last = None
    for attempt in range(1, 4):
        try:
            req = urllib.request.Request(url, headers={
                "User-Agent": "ugstore-release-sync/1.0",
                "Accept-Encoding": "identity",
            })
            h = hashlib.sha256()
            total = 0
            with urllib.request.urlopen(req, timeout=300) as resp, open(dest, "wb") as f:
                if resp.status != 200:
                    raise RuntimeError(f"HTTP {resp.status}")
                while True:
                    chunk = resp.read(1 << 20)
                    if not chunk:
                        break
                    f.write(chunk)
                    h.update(chunk)
                    total += len(chunk)
            if want_size is not None and total != want_size:
                raise RuntimeError(f"size {total} != declared {want_size}")
            if h.hexdigest() != sha:
                raise RuntimeError(f"sha256 {h.hexdigest()} != declared {sha}")
            return
        except Exception as exc:  # noqa: BLE001
            last = exc
            if os.path.exists(dest):
                os.remove(dest)
            if attempt < 3:
                log(f"retry {asset['name']} ({attempt}/3): {exc}")
                time.sleep(3 * attempt)
    raise RuntimeError(f"download failed for {asset['name']}: {last}")


def upload_asset(token, upload_url, name, path):
    size = os.path.getsize(path)
    url = upload_url + "?name=" + urllib.parse.quote(name, safe="")
    u = urllib.parse.urlparse(url)
    conn = http.client.HTTPSConnection(u.netloc, timeout=1800)
    try:
        conn.putrequest("POST", u.path + ("?" + u.query if u.query else ""))
        conn.putheader("Accept", "application/vnd.github+json")
        conn.putheader("Authorization", f"Bearer {token}")
        conn.putheader("X-GitHub-Api-Version", "2022-11-28")
        conn.putheader("User-Agent", "ugstore-release-sync/1.0")
        conn.putheader("Content-Type", "application/octet-stream")
        conn.putheader("Content-Length", str(size))
        conn.endheaders()
        with open(path, "rb") as f:
            while True:
                chunk = f.read(1 << 20)
                if not chunk:
                    break
                conn.send(chunk)
        resp = conn.getresponse()
        body = resp.read()
        if resp.status not in (200, 201):
            raise RuntimeError(f"upload {name} -> HTTP {resp.status}: {body[:500]!r}")
        return json.loads(body.decode("utf-8"))
    finally:
        conn.close()


def asset_matches(existing, wanted):
    if existing.get("name") != wanted["name"]:
        return False
    if wanted.get("size") is not None and existing.get("size") != wanted["size"]:
        return False
    digest = existing.get("digest") or ""
    if digest and digest != f"sha256:{wanted['sha256']}":
        return False
    return True


def sync(args):
    with open(args.catalog, encoding="utf-8") as f:
        catalog = json.load(f)
    wanted = desired_assets(catalog)
    body = release_body(catalog, wanted)
    if args.plan_only:
        log(f"release: {args.tag} / {RELEASE_NAME}")
        log(f"desired assets: {len(wanted)}, total {sum(a.get('size') or 0 for a in wanted)} bytes")
        for a in wanted:
            log(f"  {a['name']} {a.get('size')} {a['appname']} {a['version']}")
        log("--- release body ---")
        log(body)
        return

    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        raise SystemExit("GH_TOKEN is required")
    repo = args.repo
    status, rel = gh_request(token, "GET", f"{API_BASE}/repos/{repo}/releases/tags/{args.tag}", allow_404=True)
    release_payload = {
        "tag_name": args.tag,
        "name": RELEASE_NAME,
        "body": body,
        "draft": False,
        "prerelease": False,
    }
    if status == 404:
        log(f"creating release {args.tag}")
        _, rel = gh_request(token, "POST", f"{API_BASE}/repos/{repo}/releases", {
            **release_payload,
            "target_commitish": args.target_commitish,
        })
    else:
        log(f"updating existing release {args.tag} (id={rel['id']})")
        _, rel = gh_request(token, "PATCH", f"{API_BASE}/repos/{repo}/releases/{rel['id']}", release_payload)
    release_id = rel["id"]
    existing = {a["name"]: a for a in (rel.get("assets") or [])}
    wanted_by_name = {a["name"]: a for a in wanted}

    keep = set()
    delete_existing = []
    to_upload = []
    for name, ex in existing.items():
        w = wanted_by_name.get(name)
        if w and asset_matches(ex, w):
            keep.add(name)
        else:
            delete_existing.append(ex)
    for name, w in wanted_by_name.items():
        if name not in keep:
            to_upload.append(w)

    if not to_upload and not delete_existing:
        log("release assets already up to date")
    else:
        log(f"assets to add: {len(to_upload)}, to remove: {len(delete_existing)}")
        tmpdir = tempfile.mkdtemp(prefix="ugstore-release-")
        try:
            downloaded = {}
            for a in to_upload:
                dest = os.path.join(tmpdir, a["name"])
                log(f"downloading {a['name']} ({a.get('size')} bytes)")
                download_verified(a, dest)
                downloaded[a["name"]] = dest
            for ex in delete_existing:
                log(f"deleting old asset {ex['name']}")
                gh_request(token, "DELETE", f"{API_BASE}/repos/{repo}/releases/assets/{ex['id']}", allow_404=True)
            upload_url = f"{UPLOAD_BASE}/repos/{repo}/releases/{release_id}/assets"
            for a in to_upload:
                dest = downloaded[a["name"]]
                log(f"uploading {a['name']} ({os.path.getsize(dest)} bytes)")
                up = upload_asset(token, upload_url, a["name"], dest)
                if up.get("size") != os.path.getsize(dest):
                    raise RuntimeError(f"uploaded size mismatch for {a['name']}")
                os.remove(dest)
        finally:
            shutil.rmtree(tmpdir, ignore_errors=True)

    if args.cleanup_old:
        _, releases = gh_request(token, "GET", f"{API_BASE}/repos/{repo}/releases?per_page=100")
        for r in releases or []:
            tag = r.get("tag_name") or ""
            if r.get("id") == release_id or not tag.startswith("store-assets-"):
                continue
            log(f"removing old release {tag} (id={r['id']})")
            gh_request(token, "DELETE", f"{API_BASE}/repos/{repo}/releases/{r['id']}", allow_404=True)
            try:
                gh_request(token, "DELETE", f"{API_BASE}/repos/{repo}/git/refs/tags/{urllib.parse.quote(tag, safe='')}", allow_404=True)
            except Exception as exc:  # noqa: BLE001
                log(f"warning: could not delete tag {tag}: {exc}")
    log("release sync complete")


def main():
    parser = argparse.ArgumentParser(description="Sync latest catalog UPK assets to a GitHub Release")
    parser.add_argument("--repo", default="beijixingxing/ugstore-store")
    parser.add_argument("--catalog", default="apps.json")
    parser.add_argument("--tag", default="store-assets-latest")
    parser.add_argument("--target-commitish", default="main")
    parser.add_argument("--cleanup-old", action="store_true", help="delete other store-assets-* releases/tags")
    parser.add_argument("--plan-only", action="store_true")
    args = parser.parse_args()
    sync(args)


if __name__ == "__main__":
    main()
