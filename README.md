# LangPlayer add-ons registry

This list is what LangPlayer shows in Settings → Add-ons. It is not built into the app.

## Add your add-on (community)

1. Publish your plugin in your own repo with a `latest.json` (version, downloadUrl or downloads per platform, sha256) — see plugin authoring docs in the LangPlayer repo.
2. Open a pull request adding one entry to `registry.json`: id, name, help (one plain sentence), author, kind (`plugin` or `dictionary`), official: false, latestUrl.
3. Checks must pass: valid shape, unique id, https latestUrl, reachable latest.json with a download and checksum.
4. A maintainer reviews and merges. Users then see it in the app and install with one tap.

Only install add-ons you trust — plugins are programs that run on your computer. LangPlayer shows Official vs Community for every entry.
