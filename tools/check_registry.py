#!/usr/bin/env python3
"""Validate registry.json and, with --online, every add-on's latest.json.

Checks, offline:
  * shape: id/name/help/author/kind/latestUrl present, ids unique,
    kind is plugin|dictionary-pack (dictionary alias), latestUrl is HTTPS;
  * optional boolean flags free/hidden/autoInstall: when present each
    must be true or false; absent means false. free = usable without
    Pro, hidden = not shown in the Add-ons list, autoInstall = the app
    installs it by itself;
  * minAppVersion, when present, is a plain x.y.z version. Add-on types
    the released v0.1.9 app cannot load (voice, translate, context)
    MUST carry one, and it must be newer than 0.1.9, so old app
    versions are not offered add-ons they cannot use. 0.1.10 means
    "the first release after 0.1.9" -- any later version (0.2.0, ...)
    also satisfies it.

Checks, online (each latest.json is fetched with retries, because a
transient raw.githubusercontent.com 503 previously failed this job):
  * a download: either downloadUrl + sha256, or downloads per platform
    + sha256s covering exactly the same platforms;
  * every hash is a well-formed SHA-256. A missing or malformed hash
    is rejected: LangPlayer only verifies a package when a hash is
    present, so publishing one without a hash would silently skip
    the integrity check (this was the Whisper add-on's state).
"""
import json
import re
import sys
import time
import urllib.error
import urllib.request

VERSION_RE = re.compile(r"^\d+\.\d+\.\d+$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
# Add-on type -> last released app version that cannot load it.
TYPES_NEEDING_MIN_APP_VERSION = {
    "voice": (0, 1, 9),
    "translate": (0, 1, 9),
    "context": (0, 1, 9),
    "backup": (0, 1, 12),
    "word-game": (0, 1, 12),
    "theme": (0, 1, 13),
    "subtitle-search": (0, 1, 13),
    "dictionary": (0, 1, 13),
    "ai-tutor": (0, 1, 13),
    "podcast": (0, 1, 13),
}


def version_tuple(text):
    return tuple(int(part) for part in text.split("."))


def check_entry(entry):
    errors = []
    label = entry.get("id") or "<no id>"
    for key in ("id", "name", "help", "author", "kind", "latestUrl"):
        if not entry.get(key):
            errors.append(f"{label}: missing {key}")
    if entry.get("kind") not in ("plugin", "dictionary", "dictionary-pack"):
        errors.append(f"{label}: kind must be plugin or dictionary-pack")
    if entry.get("kind") == "dictionary-pack" and "dictionary" not in (entry.get("kindAliases") or []):
        errors.append(f"{label}: dictionary-pack must keep dictionary as a kind alias")
    for key in ("capabilities", "aliases", "replaces", "hosts"):
        if key in entry and not (isinstance(entry[key], list) and all(isinstance(x, str) for x in entry[key])):
            errors.append(f"{label}: {key} must be a list of strings")
    if "setup" in entry and not isinstance(entry["setup"], bool):
        errors.append(f"{label}: setup must be true or false")
    if not str(entry.get("latestUrl", "")).startswith("https://"):
        errors.append(f"{label}: latestUrl must be https")
    if "official" in entry and not isinstance(entry["official"], bool):
        errors.append(f"{label}: official must be true or false")
    for key in ("free", "hidden", "autoInstall"):
        if key in entry and not isinstance(entry[key], bool):
            errors.append(f"{label}: {key} must be true or false")
    if "languages" in entry and not (
        isinstance(entry["languages"], list)
        and all(isinstance(lang, str) and lang for lang in entry["languages"])
    ):
        errors.append(f"{label}: languages must be a list of language codes")
    min_app = entry.get("minAppVersion")
    if min_app is not None and not VERSION_RE.match(str(min_app)):
        errors.append(f"{label}: minAppVersion must be x.y.z, got {min_app!r}")
        min_app = None
    last_without = TYPES_NEEDING_MIN_APP_VERSION.get(entry.get("type"))
    if last_without is not None:
        last_text = ".".join(str(part) for part in last_without)
        if min_app is None:
            errors.append(
                f"{label}: type {entry['type']!r} needs minAppVersion "
                f"(v{last_text} cannot load it)"
            )
        elif version_tuple(min_app) <= last_without:
            errors.append(
                f"{label}: minAppVersion {min_app} must be newer than "
                f"{last_text} for this add-on type"
            )
    return errors


def check_latest(entry, info):
    label = entry.get("id") or entry.get("latestUrl")
    errors = []
    if not VERSION_RE.match(str(info.get("version", ""))):
        errors.append(f"{label}: latest.json version must be x.y.z")
    min_app = info.get("minAppVersion")
    if min_app is not None and not VERSION_RE.match(str(min_app)):
        errors.append(f"{label}: latest.json minAppVersion must be x.y.z")
    downloads = info.get("downloads")
    if downloads:
        if not isinstance(downloads, dict) or not downloads:
            errors.append(f"{label}: downloads must be a per-platform object")
            downloads = {}
        sha256s = info.get("sha256s") or {}
        for platform, url in downloads.items():
            if not str(url).startswith("https://"):
                errors.append(f"{label}: {platform} download must be https")
            if not SHA256_RE.match(str(sha256s.get(platform, ""))):
                errors.append(f"{label}: missing/malformed sha256s.{platform}")
        if set(sha256s) != set(downloads):
            errors.append(f"{label}: sha256s platforms must match downloads")
    else:
        if not str(info.get("downloadUrl", "")).startswith("https://"):
            errors.append(f"{label}: no https downloadUrl or downloads")
        if not SHA256_RE.match(str(info.get("sha256", ""))):
            errors.append(f"{label}: missing/malformed sha256")
    return errors


def fetch_json(url, attempts=4):
    """GET JSON, retrying transient failures (429/5xx/network) with backoff."""
    last_error = None
    for attempt in range(attempts):
        try:
            request = urllib.request.Request(
                url, headers={"User-Agent": "langplayer-registry-check"})
            with urllib.request.urlopen(request, timeout=30) as response:
                return json.load(response)
        except urllib.error.HTTPError as exc:
            last_error = exc
            if exc.code != 429 and exc.code < 500:
                raise
        except (urllib.error.URLError, TimeoutError, ConnectionError) as exc:
            last_error = exc
        if attempt < attempts - 1:
            time.sleep(2 ** attempt * 2)  # 2s, 4s, 8s
    raise last_error


def main(argv):
    with open("registry.json", encoding="utf-8") as fh:
        data = json.load(fh)
    errors = []
    if data.get("version") != 1:
        errors.append("registry version must be 1")
    entries = data.get("plugins") or []
    if not entries:
        errors.append("registry has no entries")
    ids = set()
    for entry in entries:
        if entry.get("id") in ids:
            errors.append(f"duplicate id {entry.get('id')}")
        ids.add(entry.get("id"))
        errors += check_entry(entry)
    if "--online" in argv and not errors:
        for entry in entries:
            try:
                info = fetch_json(entry["latestUrl"])
            except Exception as exc:  # noqa: BLE001 - report, then fail
                errors.append(f"{entry['id']}: cannot fetch latest.json: {exc}")
                continue
            errors += check_latest(entry, info)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(f"registry ok: {len(ids)} entries")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
