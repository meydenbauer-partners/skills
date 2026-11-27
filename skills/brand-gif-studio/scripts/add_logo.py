#!/usr/bin/env python3
"""Add a tool logo to a kit so it can be used as <span data-mark="KEY" data-size="18"></span>.

Usage: python3 add_logo.py <kitDir> <key> <domain-or-image-path>
Example: python3 add_logo.py work/kit hubspot hubspot.com

Fetches a 128px site icon for a domain (or uses a local image), stores it in kit/logos/,
and embeds it in kit/icons.js. Check the result visually: some sites only serve 16-32px icons;
if it looks soft, pass a local high-res image instead.
"""
import base64, json, os, re, subprocess, sys

if len(sys.argv) != 4:
    sys.exit(__doc__)
kit, key, src = sys.argv[1:]
key = re.sub(r'[^a-z0-9]', '', key.lower())
os.makedirs(os.path.join(kit, 'logos'), exist_ok=True)
dst = os.path.join(kit, 'logos', f'{key}.png')
if os.path.exists(src):
    data = open(src, 'rb').read()
else:
    url = f'https://www.google.com/s2/favicons?domain={src}&sz=128'
    data = subprocess.run(['curl', '-sL', url], check=True, capture_output=True).stdout
if len(data) < 100:
    sys.exit('logo download failed or empty')
open(dst, 'wb').write(data)
mt = 'image/jpeg' if data[:3] == b'\xff\xd8\xff' else ('image/svg+xml' if data.lstrip()[:4] in (b'<svg', b'<?xm') else 'image/png')
js_path = os.path.join(kit, 'icons.js')
s = open(js_path).read()
m = re.search(r'window\.LOGOS=(\{.*?\});\n', s, re.S)
logos = json.loads(m.group(1))
logos[key] = f'data:{mt};base64,' + base64.b64encode(data).decode()
open(js_path, 'w').write(s[:m.start(1)] + json.dumps(logos) + s[m.end(1):])
print(f'added logo "{key}" ({len(data)} bytes) -> {dst}')
