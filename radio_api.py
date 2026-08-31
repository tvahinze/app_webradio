"""Client für die radio-browser.info API."""

import json
import random
import socket
import urllib.error
import urllib.parse
import urllib.request

APP_USER_AGENT = "WebRadio/1.0"
DEFAULT_SERVERS = (
    "de1.api.radio-browser.info",
    "nl1.api.radio-browser.info",
    "at1.api.radio-browser.info",
)
DNS_NAME = "all.api.radio-browser.info"


class RadioBrowserError(RuntimeError):
    pass


def discover_servers(dns_lookup=None, reverse_lookup=None):
    lookup = dns_lookup or socket.getaddrinfo
    reverse = reverse_lookup or socket.gethostbyaddr
    names = set()
    try:
        infos = lookup(DNS_NAME, 443)
    except OSError:
        infos = []
    for info in infos:
        ip = info[4][0]
        try:
            host = reverse(ip)[0].rstrip(".")
            if host:
                names.add(host)
        except OSError:
            continue
    if not names:
        return list(DEFAULT_SERVERS)
    return sorted(names)


def build_search_params(name="", country="", tag="", language="", limit=50, hidebroken=True):
    try:
        limit = int(limit)
    except (TypeError, ValueError):
        limit = 50
    limit = max(1, min(limit, 500))
    params = {
        "limit": str(limit),
        "order": "clickcount",
        "reverse": "true",
        "hidebroken": "true" if hidebroken else "false",
    }
    if name:
        params["name"] = name
    if country:
        if len(country.strip()) == 2:
            params["countrycode"] = country.strip().upper()
        else:
            params["country"] = country.strip()
    if tag:
        params["tag"] = tag
    if language:
        params["language"] = language
    return params


class RadioBrowserClient:
    def __init__(self, servers=None, opener=None, user_agent=APP_USER_AGENT):
        self.servers = list(servers or [])
        self._opener = opener
        self.user_agent = user_agent
        self.active_server = ""

    def ensure_servers(self):
        if not self.servers:
            self.servers = discover_servers()
            random.shuffle(self.servers)
        return self.servers

    def search_stations(self, **kwargs):
        params = build_search_params(**kwargs)
        return self._request_json("/json/stations/search", params)

    def click_station(self, stationuuid):
        uuid = str(stationuuid or "").strip()
        if not uuid:
            return {}
        return self._request_json(f"/json/url/{urllib.parse.quote(uuid)}")

    def _request_json(self, path, params=None):
        last_error = None
        for server in self.ensure_servers():
            url = f"https://{server}{path}"
            if params:
                url = f"{url}?{urllib.parse.urlencode(params)}"
            try:
                payload = self._http_get(url)
                self.active_server = server
                return json.loads(payload.decode("utf-8"))
            except (RadioBrowserError, urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
                last_error = exc
                continue
        raise RadioBrowserError(f"Radio-Browser nicht erreichbar: {last_error}")

    def _http_get(self, url, timeout=15):
        request = urllib.request.Request(
            url,
            headers={
                "User-Agent": self.user_agent,
                "Accept": "application/json",
            },
        )
        opener = self._opener or urllib.request.urlopen
        try:
            with opener(request, timeout=timeout) as response:
                status = getattr(response, "status", None) or response.getcode()
                if status >= 400:
                    raise RadioBrowserError(f"HTTP {status} für {url}")
                return response.read()
        except urllib.error.HTTPError as exc:
            raise RadioBrowserError(f"HTTP {exc.code} für {url}") from exc
