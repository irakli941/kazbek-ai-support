# Open map data for the mountain

Checked: 21 Dec 2026

The data the demo site's Mount Kazbek is made from. The tiles are downloaded once by `site/tools/fetch_tiles.py`, the route by `site/tools/bake_route.py`; the page itself never calls them.

| Fact | Source |
|---|---|
| Terrain Tiles are open elevation data on AWS, with no key and no account, put together from many national and global sets | [registry](https://registry.opendata.aws/terrain-tiles/), [data sources](https://github.com/tilezen/joerd/blob/master/docs/data-sources.md) |
| Each tile says which sets it was made from, in the reply's `x-amz-meta-x-imagery-sources` line. The tiles around Kazbek name two: EU-DEM and SRTM | asked for three of our tiles, 21 Dec 2026 |
| The credit asked for: "Mapzen", for EU-DEM "produced using Copernicus data and information funded by the European Union - EU-DEM layers", and for SRTM "courtesy of the U.S. Geological Survey" | [attribution](https://github.com/tilezen/joerd/blob/master/docs/attribution.md) |
| Sentinel-2 cloudless 2016 is under CC BY 4.0. Its credit: "Sentinel-2 cloudless - https://s2maps.eu by EOX IT Services GmbH (Contains modified Copernicus Sentinel data 2016 & 2017)" | [s2maps.eu](https://s2maps.eu) |
| The mosaics of 2018 and later are CC BY-NC-SA 4.0: non-commercial, and what is made from them must carry the same licence | same |
| The highest point in the tiles is 5,015 m. The page says 5,054 m, the height from a GPS survey in 2019; older maps say 5,047 m and 5,033 m | our baked `terrain.json`; [Wikipedia](https://en.wikipedia.org/wiki/Mount_Kazbek) |
| OpenStreetMap's data is under the ODbL. It asks for the credit "© OpenStreetMap contributors", linked to its copyright page | [openstreetmap.org/copyright](https://www.openstreetmap.org/copyright) |

## Rules that bind us
- The credit lines stay on the page, linked, and in `site/README.md`. They are written into `terrain.json` and `route.json` by the scripts, and a test fails when one goes missing. The route's shows with the route, at `?ask`.
- CC BY 4.0 also asks to say that the picture was changed. The credit says "contains modified" for EOX's own change; the README says the shader takes only snow, rock and grass from it.
- Don't switch to a later year of the satellite picture. A portfolio piece is hard to call non-commercial.
- The scripts download about 600 small tiles once and keep them in `site/.cache/`. Don't put the download into a check or a test.
