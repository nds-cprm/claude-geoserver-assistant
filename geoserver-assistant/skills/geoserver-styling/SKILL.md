---
name: geoserver-styling
description: "This skill should be used when the user asks to \"write an SLD\", \"style a layer in GeoServer\", \"create a CSS or YSLD style\", \"convert a QGIS style to SLD\", \"classify a raster or vector layer\", \"fix labels in GeoServer\", \"style by scale\", \"make a geological map style\" or \"why does my SLD not render\", for GeoServer 2.27, 2.28 and 3.x. Also triggers on equivalent requests in Portuguese, such as \"criar um SLD\", \"estilizar camada no GeoServer\", \"converter estilo do QGIS para SLD\", \"simbologia geológica no GeoServer\", \"arrumar os rótulos da camada\", \"legenda do GeoServer\", or in Spanish, such as \"crear un estilo SLD\", \"simbología en GeoServer\"."
metadata:
  version: "0.1.0"
---

# Styling layers in GeoServer

Respond in the language the user writes in (e.g. Portuguese, Spanish, English); keep code, commands, property names and file names unchanged.

## 1. Before writing

1. Get the facts from the layer, not from memory: geometry type, attribute names with exact case, data type and distinct values of the class field, usage scales, target background. `DescribeFeatureType`, `GetFeature&count=5`, or SQL on the table.
2. Pick the language:

| Language | When |
|---|---|
| SLD 1.0 | default; no extension; portable; what GeoNode and most tools expect |
| CSS | many classes or combined attribute and scale rules; needs the `css` extension |
| YSLD | hand-edited files with reuse through variables; needs the `ysld` extension |
| MBStyle | sharing a style with MapLibre/Mapbox clients; needs the `mbstyle` extension |

3. Check that the extension is installed (`about`), otherwise write SLD.

## 2. Writing

- Generate styles with many classes from a table (code, label, colour) with a script. Hand-written 200-rule files hide mistakes. Keep the table next to the style.
- Give every rule a `Title`: it is the legend text.
- One `Rule` per class with `ogc:PropertyIsEqualTo`, plus an `ElseFilter` in a visible colour so unmapped codes show up instead of vanishing. For very large class lists use the `Recode` function in one rule, knowing that the legend then shows one entry.
- Declare UTF-8 and escape `&`, `<` in filters and titles.
- Set `MinScaleDenominator`/`MaxScaleDenominator` on dense layers and on labels. This is the cheapest performance gain.
- Each `FeatureTypeStyle` adds a memory buffer and a pass over the data. Use several only for real drawing order (road casings, contacts over units); otherwise put symbolizers in one.
- External graphics go in the data directory (`styles/`) with relative paths. Remote icons are subject to URL checks.

Snippets for class fills, contacts and faults, structural symbols, hatches, labels and rasters are in `references/recipes.md`.

## 3. Converting from QGIS

QGIS exports SLD 1.1. Upload it with the SE media type and review: size units, SVG markers (paths of the author's machine), rule-based labels, blending modes, geometry generators and expressions often do not survive. Say which symbols were approximated and compare both renderings at the same scale.

## 4. Validating and publishing

1. Check that the XML is well formed, then upload to a **test style name** first:
   `geoserver_api.py style <ws> lithology_test lithology.sld --yes`
2. Render without changing the layer: GetMap with `styles=lithology_test`, at the smallest and largest scale of use, and `GetLegendGraphic` for the legend. Look at the images.
3. Compare the distinct codes in the data with the codes in the style and list the ones missing on either side.
4. Only then replace the production style, after `backup --out ./before styles`, and truncate its tiles: cached tiles keep the old look.

A style shared by several layers changes all of them. Check which layers use it before replacing.

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| nothing drawn | scale limits, attribute case, filter type mismatch (text against number), wrong geometry symbolizer |
| everything grey or default | layer still uses the old default style, or tiles are cached |
| labels missing | conflict resolution and collisions: `spaceAround`, `maxDisplacement`, `partials`, priority |
| labels cut at tile edges | use metatiling or a larger `buffer`; avoid labels in tiled layers when possible |
| wrong font | font not installed on the server; list it with `GET /rest/fonts` |
| icon missing | path outside the data directory, or blocked by URL checks |
| slow map | too many `FeatureTypeStyle`s, no scale limits, unindexed filter field |
