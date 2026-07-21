import urllib.request

resp = urllib.request.urlopen("http://127.0.0.1:8099/")
html = resp.read().decode("utf-8")

# Check for polyfill
has_polyfill = "__webpack_chunk_load__" in html
print("Polyfill present:", has_polyfill)

# Check where it is
idx = html.find("__webpack_chunk_load__")
if idx >= 0:
    print(f"Polyfill at offset {idx}")
    print("Context:", html[max(0,idx-20):idx+200])

# Check for __webpack_require__
has_require = "__webpack_require__" in html
print("__webpack_require__ present:", has_require)

# Check for the Turbopack scripts
has_turbopack = "turbopack" in html
print("Turbopack scripts present:", has_turbopack)