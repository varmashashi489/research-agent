"""Stage 2: the two tools the agent will be allowed to use."""
import ipaddress
import os
import socket
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv

load_dotenv()

MAX_PAGE_CHARS = 6000   # how much page text we hand to the model
MAX_DOWNLOAD = 1_000_000  # stop reading a page after about 1 MB
HEADERS = {"User-Agent": "research-agent/0.1 (student project)"}


def search_web(query: str) -> list[dict]:
    """Search the web and return up to 5 results (title, url, snippet)."""
    key = os.getenv("TAVILY_API_KEY")
    if not key:
        return [{"error": "TAVILY_API_KEY is missing from .env"}]
    try:
        res = requests.post(
            "https://api.tavily.com/search",
            headers={"Authorization": f"Bearer {key}"},
            json={"query": query, "max_results": 5},
            timeout=20,
        )
        res.raise_for_status()
    except requests.RequestException as err:
        return [{"error": f"Search failed: {err}"}]
    return [
        {"title": r.get("title", ""), "url": r.get("url", ""), "snippet": r.get("content", "")}
        for r in res.json().get("results", [])
    ]


def is_safe_url(url: str) -> bool:
    """Allow only public http(s) addresses, so the agent can't be tricked
    into reading your own computer or private network."""
    parts = urlparse(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        return False
    try:
        addresses = {info[4][0] for info in socket.getaddrinfo(parts.hostname, None)}
    except socket.gaierror:
        return False
    return all(ipaddress.ip_address(a).is_global for a in addresses)


def read_page(url: str) -> dict:
    """Download a web page and return its readable text (shortened)."""
    try:
        for _ in range(4):  # follow at most 3 redirects, checking each one
            if not is_safe_url(url):
                return {"error": "That address is not allowed."}
            res = requests.get(url, headers=HEADERS, timeout=10, stream=True, allow_redirects=False)
            if res.is_redirect:
                url = urljoin(url, res.headers.get("Location", ""))
                continue
            break
        else:
            return {"error": "Too many redirects."}
        res.raise_for_status()
        if "text/html" not in res.headers.get("Content-Type", "") and "text/plain" not in res.headers.get("Content-Type", ""):
            return {"error": "Not a text page."}
        raw = res.raw.read(MAX_DOWNLOAD, decode_content=True)
    except requests.RequestException as err:
        return {"error": f"Could not read the page: {err}"}
    soup = BeautifulSoup(raw, "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "header", "form"]):
        tag.decompose()
    text = " ".join(soup.get_text(" ").split())
    return {"url": url, "text": text[:MAX_PAGE_CHARS]}
