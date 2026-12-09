"""Search Wikimedia Commons for free audio (PD / CC0 / CC BY / CC BY-SA). usage: commons_audio.py "query" [limit]"""
import json, sys, urllib.parse, urllib.request, urllib.error, html, re
API = 'https://commons.wikimedia.org/w/api.php'
UA = {'User-Agent': 'engineering-failures-studio-reel/1.0 (sound research)'}
q = sys.argv[1]; lim = int(sys.argv[2]) if len(sys.argv) > 2 else 20
p = dict(action='query', format='json', generator='search', gsrsearch=f'filetype:audio {q}', gsrnamespace=6, gsrlimit=lim,
         prop='imageinfo', iiprop='url|size|extmetadata|mime')
import time
for k in range(6):
    try:
        d = json.load(urllib.request.urlopen(urllib.request.Request(API + '?' + urllib.parse.urlencode(p), headers=UA))); break
    except urllib.error.HTTPError as e:
        if k == 5: raise
        time.sleep(5 * (k + 1))
for pg in (d.get('query', {}).get('pages', {}) or {}).values():
    ii = pg['imageinfo'][0]; m = ii.get('extmetadata', {})
    lic = re.sub('<[^>]+>', '', m.get('LicenseShortName', {}).get('value', '')); art = html.unescape(re.sub('<[^>]+>', '', m.get('Artist', {}).get('value', '')))[:40]
    dur = m.get('Length', {}).get('value', '') if m.get('Length') else ''
    if any(k in lic.lower() for k in ('public domain', 'cc0', 'cc by', 'cc-by', 'pd')):
        print(f"{pg['title'][5:][:70]:70s} | {lic:14s} | {art:30s} | {ii['size']//1024}k | {ii['url']}")
