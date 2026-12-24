#!/usr/bin/env python3
"""Validate registry.json: shape, unique ids, https latestUrl, reachable latest.json with download."""
import json, sys, urllib.request
data=json.load(open('registry.json'))
assert data.get('version')==1, 'version must be 1'
ids=set()
for e in data.get('plugins',[]):
    for k in ('id','name','help','author','kind','latestUrl'):
        assert e.get(k), f"missing {k}: {e}"
    assert e['id'] not in ids, f"duplicate id {e['id']}"; ids.add(e['id'])
    assert e['kind'] in ('plugin','dictionary'), e
    assert e['latestUrl'].startswith('https://'), e
    if '--online' in sys.argv:
        info=json.load(urllib.request.urlopen(e['latestUrl'],timeout=30))
        assert info.get('downloadUrl') or info.get('downloads'), f"no download in {e['latestUrl']}"
        assert info.get('sha256') or info.get('downloads'), f"no sha256 in {e['latestUrl']}"
print(f"registry ok: {len(ids)} entries")
