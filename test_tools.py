"""Run this to check both tools work before connecting them to the model."""
from tools import is_safe_url, read_page, search_web

print("Safety checks (all four should print False):")
for bad in ["http://localhost:8000", "http://127.0.0.1", "file:///etc/passwd", "http://192.168.1.1"]:
    print(" ", bad, is_safe_url(bad))

print("\nSearching...")
results = search_web("what is pgvector")
for r in results:
    print("-", r.get("title"), r.get("url") or r.get("error"))

if results and "url" in results[0]:
    print("\nReading the first result...")
    page = read_page(results[0]["url"])
    print(page.get("text", page.get("error", ""))[:500])
