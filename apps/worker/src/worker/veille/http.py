"""HTTP plumbing for the collectors: one polite client, browser-like headers, no credentials."""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import httpx

BROWSER_UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)

HEADERS = {
    "User-Agent": BROWSER_UA,
    "Accept": "text/html,application/xhtml+xml,application/json;q=0.9,*/*;q=0.8",
    "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.5",
}


async def client(timeout: float = 20.0) -> "httpx.AsyncClient":
    import httpx

    return httpx.AsyncClient(headers=HEADERS, timeout=timeout, follow_redirects=True)


async def get_json(url: str, *, params: dict | None = None, headers: dict | None = None) -> dict:
    async with await client() as http:
        response = await http.get(url, params=params, headers=headers)
        response.raise_for_status()
        return response.json()


async def get_text(
    url: str, *, params: dict | None = None, headers: dict | None = None
) -> str:
    async with await client() as http:
        response = await http.get(url, params=params, headers=headers)
        response.raise_for_status()
        return response.text


async def get_text_lenient(url: str, *, params: dict | None = None) -> str:
    """GET and decode with a latin-1 fallback: some agency sites lie about their charset."""
    async with await client() as http:
        response = await http.get(url, params=params)
        response.raise_for_status()
        try:
            return response.content.decode("utf-8")
        except UnicodeDecodeError:
            return response.content.decode("latin-1")


async def get_gzip_text(url: str) -> str:
    """Download a gzipped file and return its decompressed text, whatever the transfer encoding."""
    import gzip

    async with await client(timeout=120.0) as http:
        response = await http.get(url)
        response.raise_for_status()
        return gzip.decompress(response.content).decode("utf-8", errors="replace")


async def post_json(url: str, payload: dict) -> dict:
    async with await client() as http:
        response = await http.post(url, json=payload)
        response.raise_for_status()
        return response.json()
