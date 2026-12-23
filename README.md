# Convoy maps
Map files for offline use, one per state or country, in the [PMTiles](https://github.com/protomaps/PMTiles) format. The files are under **Releases → maps**.

Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), available under the Open Database License (ODbL).
Map tiles © [OpenMapTiles](https://www.openmaptiles.org/), made by [OpenFreeMap](https://openfreemap.org) and cut from its planet file with `pmtiles extract`.
Letters: Noto Sans (SIL Open Font License). Styles and icons: OpenFreeMap.

## Updates
`update.py` runs every day on GitHub (Actions → Update maps). When OpenFreeMap has a newer planet file, it cuts the maps in `maps.json` again (Indian states every time, other countries once a month), uploads them, and then replaces `catalog.json`, the list the app reads. Nothing happens on days without a new map. If a map fails, its old file stays and GitHub emails the owner.

- Run it now: Actions → Update maps → Run workflow, or `gh workflow run "Update maps" -R pksv/convoy-maps`.
- Add a map: add a line to `maps.json` with `"search"`, e.g. `{"id": "th", "name": "Thailand", "group": "Asia", "search": "country=Thailand"}`. Each file must stay under 2 GiB.
