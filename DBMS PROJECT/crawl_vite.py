import urllib.request
import re

headers = {'User-Agent': 'Mozilla/5.0'}

def fetch(url):
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req) as r:
        return r.read().decode('utf-8')

visited = set()
errors = []

def crawl(path):
    if path in visited:
        return
    visited.add(path)
    url = 'http://127.0.0.1:5173' + path
    try:
        content = fetch(url)
    except Exception as e:
        errors.append((path, str(e)))
        return

    # find imported modules
    for match in re.finditer(r'from\s+[\'"]([^\'"]+)[\'"]|import\([\'"]([^\'"]+)[\'"]', content):
        sub = match.group(1) or match.group(2)
        if sub and (sub.startswith('/') or sub.startswith('.')):
            # normalize
            if sub.startswith('.'):
                parts = path.split('/')[:-1]
                for p in sub.split('/'):
                    if p == '..':
                        parts.pop()
                    elif p != '.':
                        parts.append(p)
                sub = '/'.join(parts)
            crawl(sub)

crawl('/src/main.jsx')
print(f'Total modules checked: {len(visited)}')
if errors:
    print('ERRORS FOUND:')
    for p, err in errors:
        print(f'  {p} -> {err}')
else:
    print('ALL MODULES LOADED WITH 200 OK!')
