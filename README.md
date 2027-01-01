# LangPlayer add-ons registry

This list is what LangPlayer shows in Settings → Add-ons. It is not built into the app.

## Add your add-on (community)

1. Publish your plugin in your own repo with a `latest.json` — see plugin authoring docs in the LangPlayer repo. It must contain either `downloadUrl` + `sha256`, or `downloads` per platform + `sha256s` with a hash for every platform. LangPlayer only verifies a package when a hash is present, so an add-on without hashes is rejected by the checks here.
2. Open a pull request adding one entry to `registry.json`: id, name, help (one plain sentence), author, kind (`plugin` or `dictionary`), official: false, latestUrl.
3. If your add-on needs a newer LangPlayer than some users have, add `minAppVersion` (for example `"0.1.10"`). Older app versions then do not offer it. Voice, translation and Context AI add-ons must set it: LangPlayer 0.1.9 cannot load those types, so their minimum is `0.1.10`. Backup add-ons must set `0.1.13`: LangPlayer 0.1.12 cannot load the backup contract.
4. Checks must pass: valid shape, unique id, https latestUrl, a valid `minAppVersion` where required, and a reachable latest.json with a download and checksum for every platform.
5. A maintainer reviews and merges. Users then see it in the app and install with one tap.

Only install add-ons you trust — plugins are programs that run on your computer. LangPlayer shows Official vs Community for every entry.

## Pluggable add-on fields

Official entries declare `category`, `capabilities`, `languages`,
`hosts`, `setup`, `authCapability`, `aliases`/`replaces` and manifest /
settings schema version 2, matching each add-on's `plugin.json`.
Offline dictionary packs use kind `dictionary-pack` and keep the older
`dictionary` kind in `kindAliases` so older LangPlayer versions can
still recognise them. Example/template entries are unchanged.
