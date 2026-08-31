# WebRadio (Windows)

Webradio-Player mit Visual-Studio-Code Dark+ Look-and-Feel. Die Ablage der Sender erfolgt als Baum (Ordner / Sender), analog zu `app_mqtt_client`.

## Funktionen

- GUI: PyQt5, VS-Code Dark+ (Activity Bar, Explorer, Editor, Suche, Statusleiste)
- API: [radio-browser.info](https://api.radio-browser.info/)
- Senderbaum: beliebig tief verschachtelbar, Speicherung in `stations.json`
- Suche nach Name, Land, Tag, Sprache
- Suchergebnisse per Doppelklick abspielen oder mit **Zum Baum** ablegen
- Wiedergabe über VLC (`python-vlc`)
- Build: `build.bat` erzeugt `dist\WebRadio.exe`

## Voraussetzungen

- Python 3.10+
- [VLC Media Player](https://www.videolan.org/vlc/) (64-bit, gleiche Architektur wie Python)

## Schnellstart

```powershell
cd c:\Development\git_ahinze\app_webradio
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

Tests:

```powershell
python -m unittest discover -s . -p "test_*.py"
```

Build:

```powershell
.\build.bat
```

## Bedienung

1. Rechtsklick im Explorer → **Ordner hinzufügen** / **Sender hinzufügen**.
2. Senderdaten ausfüllen, **Node speichern**.
3. Rechts Suche: Name/Land/Tag, **Suchen**.
4. Treffer auswählen → **Zum Baum** oder Doppelklick für Play.
5. **Play** / **Stop** in der Toolbar (F5).

Die Senderstruktur liegt in `stations.json` im Programmordner.
