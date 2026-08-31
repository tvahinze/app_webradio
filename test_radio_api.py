import json
import unittest
from urllib.error import URLError

from radio_api import RadioBrowserClient, RadioBrowserError, build_search_params, discover_servers


class DummyResponse:
    def __init__(self, payload, status=200):
        self._payload = payload
        self.status = status

    def read(self):
        return self._payload

    def getcode(self):
        return self.status

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False


class RadioApiTests(unittest.TestCase):
    def test_build_search_params_country_code(self):
        params = build_search_params(name="swr", country="de", limit=20)
        self.assertEqual(params["name"], "swr")
        self.assertEqual(params["countrycode"], "DE")
        self.assertEqual(params["limit"], "20")
        self.assertNotIn("country", params)

    def test_build_search_params_country_name(self):
        params = build_search_params(country="Germany")
        self.assertEqual(params["country"], "Germany")

    def test_discover_servers_fallback(self):
        def fail(*_args, **_kwargs):
            raise OSError("dns down")

        servers = discover_servers(dns_lookup=fail)
        self.assertTrue(servers)

    def test_discover_servers_reverse_lookup(self):
        def lookup(_host, _port):
            return [(None, None, None, None, ("1.2.3.4", 443))]

        def reverse(_ip):
            return ("de1.api.radio-browser.info", [], [])

        servers = discover_servers(dns_lookup=lookup, reverse_lookup=reverse)
        self.assertEqual(servers, ["de1.api.radio-browser.info"])

    def test_search_stations_uses_first_working_server(self):
        calls = []

        def opener(request, timeout=15):
            calls.append(request.full_url)
            if "dead.example" in request.full_url:
                raise URLError("down")
            payload = json.dumps([{"name": "SWR3"}]).encode("utf-8")
            return DummyResponse(payload)

        client = RadioBrowserClient(servers=["dead.example", "de1.api.radio-browser.info"], opener=opener)
        result = client.search_stations(name="swr", limit=5)
        self.assertEqual(result[0]["name"], "SWR3")
        self.assertEqual(client.active_server, "de1.api.radio-browser.info")
        self.assertEqual(len(calls), 2)

    def test_all_servers_fail(self):
        def opener(request, timeout=15):
            raise URLError("down")

        client = RadioBrowserClient(servers=["dead.example"], opener=opener)
        with self.assertRaises(RadioBrowserError):
            client.search_stations(name="x")


if __name__ == "__main__":
    unittest.main()
