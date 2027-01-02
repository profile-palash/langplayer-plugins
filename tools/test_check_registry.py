#!/usr/bin/env python3
"""Offline tests for check_registry. No network."""
import copy
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_registry as check

ROOT = Path(__file__).resolve().parent.parent


def entry(**overrides):
    base = {"id": "demo", "name": "Demo", "help": "Does a thing.",
            "author": "Palash", "kind": "plugin", "official": True,
            "latestUrl": "https://example.invalid/latest.json"}
    base.update(overrides)
    return base


class EntryTest(unittest.TestCase):
    def test_committed_registry_is_valid(self):
        data = json.loads((ROOT / "registry.json").read_text())
        self.assertEqual(data["version"], 1)
        for item in data["plugins"]:
            self.assertEqual(check.check_entry(item), [], item["id"])

    def test_new_types_need_min_app_version(self):
        for type_ in ("voice", "translate", "context"):
            self.assertTrue(check.check_entry(entry(type=type_)), type_)
            self.assertEqual(
                check.check_entry(entry(type=type_, minAppVersion="0.1.10")), [])
            # 0.1.9 itself cannot load these types.
            self.assertTrue(
                check.check_entry(entry(type=type_, minAppVersion="0.1.9")))

    def test_backup_and_game_types_need_newer_than_0_1_12(self):
        for type_ in ("backup", "word-game"):
            self.assertTrue(check.check_entry(entry(type=type_)), type_)
            self.assertTrue(
                check.check_entry(entry(type=type_, minAppVersion="0.1.12")))
            self.assertEqual(
                check.check_entry(entry(type=type_, minAppVersion="0.1.13")), [])

    def test_theme_type_needs_newer_than_0_1_13(self):
        self.assertTrue(check.check_entry(entry(type="theme")))
        self.assertTrue(
            check.check_entry(entry(type="theme", minAppVersion="0.1.13")))
        self.assertEqual(
            check.check_entry(entry(type="theme", minAppVersion="0.1.14")), [])

    def test_bad_min_app_version_rejected(self):
        self.assertTrue(check.check_entry(entry(minAppVersion="0.2")))
        self.assertTrue(check.check_entry(entry(minAppVersion="v0.2.0")))

    def test_free_hidden_auto_install_flags(self):
        # Absent means false; explicit true/false are both allowed,
        # on any entry kind.
        self.assertEqual(check.check_entry(entry()), [])
        for kind in ("plugin", "dictionary"):
            self.assertEqual(check.check_entry(entry(
                kind=kind, free=True, hidden=True, autoInstall=True)), [])
            self.assertEqual(check.check_entry(entry(
                kind=kind, free=False, hidden=False, autoInstall=False)), [])
        for key in ("free", "hidden", "autoInstall"):
            for bad in ("true", 1, None):
                self.assertTrue(
                    check.check_entry(entry(**{key: bad})), (key, bad))

    def test_only_online_dictionary_is_free_hidden_auto_install(self):
        data = json.loads((ROOT / "registry.json").read_text())
        flagged = [item["id"] for item in data["plugins"]
                   if any(item.get(key) for key in
                          ("free", "hidden", "autoInstall"))]
        self.assertEqual(flagged, ["org.langplayer.dictionary.online"])
        online = next(item for item in data["plugins"]
                      if item["id"] == "org.langplayer.dictionary.online")
        self.assertIs(online["free"], True)
        self.assertIs(online["hidden"], True)
        self.assertIs(online["autoInstall"], True)
        # Offline dictionary packs carry none of the flags.
        for item in data["plugins"]:
            if item["kind"] in ("dictionary", "dictionary-pack"):
                for key in ("free", "hidden", "autoInstall"):
                    self.assertNotIn(key, item, item["id"])

    def test_old_types_need_no_minimum(self):
        self.assertEqual(check.check_entry(entry()), [])
        self.assertEqual(check.check_entry(entry(kind="dictionary")), [])
        self.assertEqual(check.check_entry(entry(kind="dictionary-pack", kindAliases=["dictionary"])), [])
        self.assertTrue(check.check_entry(entry(kind="dictionary-pack")))


class LatestTest(unittest.TestCase):
    def test_single_package_with_hash(self):
        info = {"version": "1.0.0",
                "downloadUrl": "https://example.invalid/x.zip",
                "sha256": "a" * 64}
        self.assertEqual(check.check_latest(entry(), info), [])

    def test_missing_hash_rejected(self):
        info = {"version": "1.0.0",
                "downloadUrl": "https://example.invalid/x.zip"}
        self.assertTrue(check.check_latest(entry(), info))

    def test_per_platform_hashes_must_cover_every_download(self):
        info = {"version": "1.0.1",
                "downloads": {"linux": "https://example.invalid/l.zip",
                              "windows": "https://example.invalid/w.zip"},
                "sha256s": {"linux": "a" * 64}}
        self.assertTrue(check.check_latest(entry(), info))
        info["sha256s"]["windows"] = "b" * 64
        self.assertEqual(check.check_latest(entry(), info), [])

    def test_malformed_hash_rejected(self):
        info = {"version": "1.0.0",
                "downloadUrl": "https://example.invalid/x.zip",
                "sha256": "not-a-hash"}
        self.assertTrue(check.check_latest(entry(), info))


if __name__ == "__main__":
    unittest.main()
