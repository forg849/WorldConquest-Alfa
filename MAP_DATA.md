# Map data

`world_countries.geojson` and `world_countries_50m.geojson` contain Natural Earth
country boundaries at 110m and 50m scales. `world_admin1_regions.json.gz` contains
the first-level administrative boundaries (states, provinces, and comparable
regions) from Natural Earth 10m Admin-1, simplified for the game's map projection.
The source is Natural Earth 5.1.1:
https://www.naturalearthdata.com/downloads/10m-cultural-vectors/10m-admin-1-states-provinces/
Natural Earth data is public domain: https://www.naturalearthdata.com/

The map uses the original geographic outlines and region borders, with game
colors and interface styling. No game artwork is included. Regions without
Admin-1 coverage remain selectable as whole country territories.
The 1936 scenario uses a filtered and ownership-mapped extract of CShapes 2.0
for country borders. The First World War scenario uses a separate CShapes 2.0
extract representing borders on July 28, 1914; its campaign begins on August 4,
1914. The first-level combat provinces remain Natural Earth Admin-1 regions
and are assigned to each historical map's owner by their center point.

CShapes 2.0 is by Schvitz, Rüegger, Girardin, Cederman, Weidmann, and Gleditsch
(2022), “Mapping The International System, 1886–2017: The CShapes 2.0 Dataset,”
Journal of Conflict Resolution 66(1): 144–161.
Source: https://icr.ethz.ch/data/cshapes/
License: CC BY-NC-SA 4.0, https://creativecommons.org/licenses/by-nc-sa/4.0/

The 1936 and 1914 extracts are derivatives of CShapes data and are distributed
under the same license. Colonial and dependent territories are assigned to
their administering empires for gameplay. These scenario maps are
date-specific historical representations; country ownership and disputed
territories may differ from other historical interpretations.

Country flag images are rendered from the flag-icons project:
https://github.com/lipis/flag-icons
They are distributed under the MIT license; see `flags/LICENSE.txt`.
