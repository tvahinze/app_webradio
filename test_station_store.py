import unittest

from station_store import (
    TYPE_FOLDER,
    TYPE_STATION,
    default_tree,
    new_folder,
    new_station,
    normalize_tree,
    station_from_api,
    stream_url,
)


class StationStoreTests(unittest.TestCase):
    def test_new_folder_has_children(self):
        folder = new_folder("Favoriten")
        self.assertEqual(folder["type"], TYPE_FOLDER)
        self.assertEqual(folder["children"], [])

    def test_station_from_api(self):
        station = station_from_api(
            {
                "name": " SWR3 ",
                "stationuuid": "abc",
                "url": "http://example/stream",
                "url_resolved": "http://example/resolved",
                "bitrate": "128",
                "countrycode": "DE",
            }
        )
        self.assertEqual(station["type"], TYPE_STATION)
        self.assertEqual(station["name"], "SWR3")
        self.assertEqual(station["bitrate"], 128)
        self.assertEqual(stream_url(station), "http://example/resolved")

    def test_stream_url_falls_back_to_url(self):
        station = new_station("X", url="http://a", url_resolved="")
        self.assertEqual(stream_url(station), "http://a")

    def test_normalize_nested_tree(self):
        tree = normalize_tree(
            [
                {
                    "name": "DE",
                    "type": "folder",
                    "children": [{"name": "Hitradio", "type": "station", "url": "http://x"}],
                }
            ]
        )
        self.assertEqual(tree[0]["type"], TYPE_FOLDER)
        self.assertEqual(tree[0]["children"][0]["url"], "http://x")

    def test_default_tree_has_folders(self):
        tree = default_tree()
        self.assertTrue(all(node["type"] == TYPE_FOLDER for node in tree))


if __name__ == "__main__":
    unittest.main()
