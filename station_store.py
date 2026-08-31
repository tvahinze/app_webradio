"""Baumstruktur für gespeicherte Radiosender (Ordner / Sender)."""

TYPE_FOLDER = "folder"
TYPE_STATION = "station"

STATION_FIELDS = (
    "stationuuid",
    "url",
    "url_resolved",
    "homepage",
    "favicon",
    "country",
    "countrycode",
    "state",
    "language",
    "tags",
    "codec",
    "bitrate",
)


def new_folder(name):
    return {"name": name, "type": TYPE_FOLDER, "children": []}


def new_station(name="Neuer Sender", **fields):
    station = {
        "name": name or "Neuer Sender",
        "type": TYPE_STATION,
    }
    for key in STATION_FIELDS:
        value = fields.get(key, "" if key != "bitrate" else 0)
        station[key] = value
    return station


def station_from_api(record):
    if not isinstance(record, dict):
        raise TypeError("API-Datensatz muss ein dict sein")
    bitrate = record.get("bitrate") or 0
    try:
        bitrate = int(bitrate)
    except (TypeError, ValueError):
        bitrate = 0
    return new_station(
        name=str(record.get("name") or "Unbenannt").strip() or "Unbenannt",
        stationuuid=str(record.get("stationuuid") or ""),
        url=str(record.get("url") or ""),
        url_resolved=str(record.get("url_resolved") or ""),
        homepage=str(record.get("homepage") or ""),
        favicon=str(record.get("favicon") or ""),
        country=str(record.get("country") or ""),
        countrycode=str(record.get("countrycode") or ""),
        state=str(record.get("state") or ""),
        language=str(record.get("language") or ""),
        tags=str(record.get("tags") or ""),
        codec=str(record.get("codec") or ""),
        bitrate=bitrate,
    )


def stream_url(station):
    if not isinstance(station, dict):
        return ""
    return str(station.get("url_resolved") or station.get("url") or "").strip()


def normalize_tree(nodes):
    if not nodes:
        return []
    if not isinstance(nodes, list):
        raise ValueError("Senderbaum muss eine Liste sein")
    return [_normalize_node(node) for node in nodes]


def _normalize_node(node):
    if not isinstance(node, dict):
        raise ValueError("Knoten muss ein Objekt sein")
    name = str(node.get("name") or "unnamed")
    node_type = node.get("type") or TYPE_FOLDER
    if node_type == TYPE_STATION:
        fields = {key: node.get(key) for key in STATION_FIELDS if key in node}
        return new_station(name, **fields)
    children = node.get("children") or []
    if not isinstance(children, list):
        children = []
    return {
        "name": name,
        "type": TYPE_FOLDER,
        "children": [_normalize_node(child) for child in children],
    }


def default_tree():
    return [
        new_folder("Favoriten"),
        {
            "name": "Deutschland",
            "type": TYPE_FOLDER,
            "children": [new_folder("Pop"), new_folder("Nachrichten")],
        },
    ]
