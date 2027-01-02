# LangPlayer add-ons registry

This list is what LangPlayer shows in Settings → Add-ons. It is not built into the app.

## Add your add-on (community)

1. Publish your plugin in your own repo with a `latest.json` — see plugin authoring docs in the LangPlayer repo. It must contain either `downloadUrl` + `sha256`, or `downloads` per platform + `sha256s` with a hash for every platform. LangPlayer only verifies a package when a hash is present, so an add-on without hashes is rejected by the checks here.
2. Open a pull request adding one entry to `registry.json`: id, name, help (one plain sentence), author, kind (`plugin` or `dictionary`), official: false, latestUrl.
3. If your add-on needs a newer LangPlayer than some users have, add `minAppVersion` (for example `"0.1.10"`). Older app versions then do not offer it. Voice, translation and Context AI add-ons must set it: LangPlayer 0.1.9 cannot load those types, so their minimum is `0.1.10`. Backup add-ons must set `0.1.13`: LangPlayer 0.1.12 cannot load the backup contract.
4. Checks must pass: valid shape, unique id, https latestUrl, a valid `minAppVersion` where required, and a reachable latest.json with a download and checksum for every platform.
5. A maintainer reviews and merges. Users then see it in the app and install with one tap.

Only install add-ons you trust — plugins are programs that run on your computer. LangPlayer shows Official vs Community for every entry.

## Free, hidden and auto-install flags

Any entry may carry three optional boolean flags. Leaving a flag out
means `false`, so existing entries need no change:

- `free`: usable without Pro.
- `hidden`: not shown in the Settings → Add-ons list.
- `autoInstall`: LangPlayer installs it by itself, without the user
  tapping Install.

Each flag, when present, must be `true` or `false`; the checks reject
anything else. These registry flags are hints for the app list only:
whether an add-on is really free is decided by the server's signed
catalog, so editing this file alone can never make a Pro add-on free. Currently only the online dictionary
(`org.langplayer.dictionary.online`) sets all three, so word lookup
works for everyone with nothing to install. Offline dictionary packs
set none of them: they stay visible add-ons like the rest.

## Pluggable add-on fields

Official entries declare `category`, `capabilities`, `languages`,
`hosts`, `setup`, `authCapability`, `aliases`/`replaces` and manifest /
settings schema version 2, matching each add-on's `plugin.json`.
Offline dictionary packs keep kind `dictionary` for now: released
LangPlayer versions (including v0.1.16) check that exact kind and do
not read `kindAliases`, so publishing `dictionary-pack` before a
desktop release that dual-reads both kinds would break pack install
and grouping for current users. The `dictionary` entry stays in
`kindAliases`, and `category`/`capabilities` stay declared, so the
kind can flip to `dictionary-pack` once a dual-reading desktop is
the released version. Example/template entries are unchanged.
