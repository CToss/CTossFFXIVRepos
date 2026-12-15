#!/usr/bin/env python3
"""Refresh repo.json from each plugin's published zip.

For every entry in repo.json this downloads the zip named in
DownloadLinkInstall, reads the plugin manifest inside it
(<InternalName>.json, written by DalamudPackager at build time) and copies
the version and descriptive fields into the entry. Fields the manifest does
not hold (download links, RepoUrl, IsHide, ...) are left alone.

An entry is changed only when the zip is a valid archive, its manifest has
the same InternalName and a well-formed AssemblyVersion. If anything about a
plugin looks wrong that plugin is skipped and the run fails, so a bad push
never breaks the list. Standard library only.

Usage: sync_repo.py [--repo-json PATH] [--dry-run]
Exit codes: 0 ok (changed or not), 1 at least one plugin could not be checked.
"""
import argparse
import calendar
import io
import json
import os
import re
import sys
import time
import urllib.request
import zipfile

# Fields copied from the zip's manifest into repo.json when present there.
SYNCED_FIELDS = [
    "Author", "Name", "Punchline", "Description", "Changelog", "Tags",
    "CategoryTags", "IconUrl", "ImageUrls", "ApplicableVersion",
    "DalamudApiLevel", "LoadRequiredState", "LoadSync", "CanUnloadAsync",
    "LoadPriority", "AcceptsFeedback", "FeedbackMessage", "RepoUrl",
]
VERSION_RE = re.compile(r"^\d+(\.\d+){1,3}$")
RAW_RE = re.compile(
    r"^https://raw\.githubusercontent\.com/([^/]+)/([^/]+)/([^/]+)/(.+)$")
USER_AGENT = "CTossFFXIVRepos-sync"
MIN_ZIP_AGE = 6 * 60  # seconds; raw.githubusercontent.com caches for 300


def fetch(url, accept=None):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    if accept:
        req.add_header("Accept", accept)
    token = os.environ.get("GITHUB_TOKEN")
    if token and url.startswith("https://api.github.com/"):
        req.add_header("Authorization", "Bearer " + token)
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read()


def version_key(v):
    parts = [int(p) for p in v.split(".")]
    return parts + [0] * (4 - len(parts))


def normalize_version(v):
    return ".".join(str(p) for p in version_key(v))


def latest_zip_commit(url):
    """(sha, unix time) of the newest commit that touched the zip.

    The zip is then read at that exact commit, because the branch URL on
    raw.githubusercontent.com is cached for up to 5 minutes and can serve an
    old build.
    """
    m = RAW_RE.match(url)
    if not m:
        raise ValueError(f"{url} is not a raw.githubusercontent.com link")
    owner, repo, ref, path = m.groups()
    api = (f"https://api.github.com/repos/{owner}/{repo}/commits"
           f"?sha={ref}&path={path}&per_page=1")
    commits = json.loads(fetch(api, "application/vnd.github+json"))
    if not commits:
        raise ValueError(f"no commit on {ref} touches {path}")
    stamp = commits[0]["commit"]["committer"]["date"]
    when = calendar.timegm(time.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ"))
    pinned = f"https://raw.githubusercontent.com/{owner}/{repo}/{commits[0]['sha']}/{path}"
    return pinned, when


def read_manifest(zip_bytes, internal_name):
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
        bad = zf.testzip()
        if bad:
            raise ValueError(f"zip member {bad} is corrupt")
        names = zf.namelist()
        if f"{internal_name}.dll" not in names:
            raise ValueError(f"zip has no {internal_name}.dll")
        if f"{internal_name}.json" not in names:
            raise ValueError(f"zip has no {internal_name}.json")
        return json.loads(zf.read(f"{internal_name}.json").decode("utf-8-sig"))


def sync_entry(entry):
    """Return (changes, error). changes is a list of field names updated."""
    name = entry.get("InternalName")
    url = entry.get("DownloadLinkInstall")
    if not name or not url:
        return [], "entry has no InternalName or DownloadLinkInstall"
    try:
        pinned, committed = latest_zip_commit(url)
        manifest = read_manifest(fetch(pinned), name)
    except Exception as exc:
        return [], f"could not read {url}: {exc}"

    if manifest.get("InternalName", name) != name:
        return [], (f"zip manifest InternalName {manifest.get('InternalName')!r}"
                    f" does not match {name!r}")
    new_ver = str(manifest.get("AssemblyVersion", ""))
    if not VERSION_RE.match(new_ver):
        return [], f"zip manifest AssemblyVersion {new_ver!r} is not a version"
    new_ver = normalize_version(new_ver)
    old_ver = str(entry.get("AssemblyVersion", "0.0.0.0"))

    changes = []
    if VERSION_RE.match(old_ver) and version_key(new_ver) < version_key(old_ver):
        # Never roll back on our own; a real rollback needs a hand edit.
        print(f"  note: zip says {new_ver}, lower than listed {old_ver}; left as is")
        return [], None
    if not VERSION_RE.match(old_ver) or version_key(new_ver) != version_key(old_ver):
        age = time.time() - committed
        if age < MIN_ZIP_AGE:
            # Let the raw.githubusercontent.com cache of the branch link (what
            # Dalamud downloads) catch up before announcing the new version.
            print(f"  note: {new_ver} was pushed {int(age)}s ago; will list it next run")
            return [], None
        entry["AssemblyVersion"] = new_ver
        entry["LastUpdate"] = committed
        changes += [f"AssemblyVersion {old_ver} -> {new_ver}", "LastUpdate"]

    for field in SYNCED_FIELDS:
        if field in manifest and entry.get(field) != manifest[field]:
            entry[field] = manifest[field]
            changes.append(field)
    return changes, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-json", default="repo.json")
    ap.add_argument("--dry-run", action="store_true",
                    help="report what would change, write nothing")
    args = ap.parse_args()

    with open(args.repo_json, encoding="utf-8") as f:
        entries = json.load(f)
    if not isinstance(entries, list):
        sys.exit("repo.json is not a JSON array")

    failed = False
    summary = []
    for entry in entries:
        label = entry.get("InternalName", "?")
        print(f"{label}: listed {entry.get('AssemblyVersion')}")
        # Work on a copy so a failure halfway leaves the entry untouched.
        work = json.loads(json.dumps(entry))
        changes, error = sync_entry(work)
        if error:
            failed = True
            print(f"  ERROR: {error} (entry left unchanged)")
            continue
        if changes:
            entry.clear()
            entry.update(work)
            print("  updated: " + ", ".join(changes))
            summary.append(f"{entry.get('Name', label)} {entry['AssemblyVersion']}")
        else:
            print("  up to date")

    text = json.dumps(entries, indent=2, ensure_ascii=False) + "\n"
    json.loads(text)  # never write something that does not parse
    if summary and not args.dry_run:
        with open(args.repo_json, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    if summary:
        print("SUMMARY: " + "; ".join(summary))
        out = os.environ.get("GITHUB_OUTPUT")
        if out:
            with open(out, "a", encoding="utf-8") as f:
                f.write("changed=true\n")
                f.write("summary=" + "; ".join(summary) + "\n")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
