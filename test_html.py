import urllib.request
import json

# Fetch the HTML from the server
req = urllib.request.Request('http://127.0.0.1:8001/')
with urllib.request.urlopen(req) as resp:
    html = resp.read().decode('utf-8')

print(f'HTML size: {len(html)}')
print(f'Has __next_f: {"self.__next_f" in html}')
print(f'Has __VINEXT_RSC__: {"self.__VINEXT_RSC__" in html}')
print(f'Has bootstrap: {"import(\"/assets/index-" in html}')
print(f'Has __webpack_chunk_load__: {"__webpack_chunk_load__" in html}')
print(f'Has Next.js chunks: {"0dbhjjzl8qfwv" in html or "0n4vwn9nn0s5j" in html}')
print(f'Has Turbopack: {"turbopack-" in html}')

# Find the patched scripts before </body>
body_end = html.find('</body>')
if body_end > 0:
    print('\n--- Scripts before </body> ---')
    print(html[max(0, body_end - 600):body_end])

# Check for errors
if 'self.__next_f' in html:
    print('\nERROR: __next_f still present!')
if '0dbhjjzl8qfwv' in html:
    print('\nERROR: Next.js chunks still present!')
if 'turbopack-' in html:
    print('\nERROR: Turbopack still present!')
if 'self.__VINEXT_RSC__' not in html:
    print('\nERROR: __VINEXT_RSC__ missing!')
if 'import("/assets/index-' not in html:
    print('\nERROR: Bootstrap script missing!')
else:
    print('\nAll checks passed!')