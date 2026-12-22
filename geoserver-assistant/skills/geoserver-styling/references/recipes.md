# Style recipes

Fragments go inside `<FeatureTypeStyle>`; prefixes: default `http://www.opengis.net/sld`, `ogc`. Colours are placeholders: take the official ones from the project's own table (for geological maps, the institution's or CGMW chart), never from memory.

## Skeleton (SLD 1.0)

```xml
<?xml version="1.0" encoding="UTF-8"?>
<StyledLayerDescriptor version="1.0.0" xmlns="http://www.opengis.net/sld"
    xmlns:ogc="http://www.opengis.net/ogc" xmlns:xlink="http://www.w3.org/1999/xlink">
  <NamedLayer><Name>lithology</Name><UserStyle><FeatureTypeStyle>
    <!-- rules -->
  </FeatureTypeStyle></UserStyle></NamedLayer>
</StyledLayerDescriptor>
```

## Unit fill, one rule per code

```xml
<Rule><Name>unit_a</Name><Title>Unit A: gneiss</Title>
  <ogc:Filter><ogc:PropertyIsEqualTo>
    <ogc:PropertyName>unit_code</ogc:PropertyName><ogc:Literal>A</ogc:Literal>
  </ogc:PropertyIsEqualTo></ogc:Filter>
  <PolygonSymbolizer>
    <Fill><CssParameter name="fill">#E8A5B7</CssParameter></Fill>
    <Stroke><CssParameter name="stroke">#555555</CssParameter><CssParameter name="stroke-width">0.3</CssParameter></Stroke>
  </PolygonSymbolizer></Rule>
<Rule><Title>Unmapped code</Title><ElseFilter/>
  <PolygonSymbolizer><Fill><CssParameter name="fill">#FF00FF</CssParameter></Fill></PolygonSymbolizer></Rule>
```

If the table already has a colour column (`#RRGGBB`), one rule is enough: `<CssParameter name="fill"><ogc:PropertyName>colour</ogc:PropertyName></CssParameter>`. The legend then has no classes.

## Hatch over a fill

Add a second symbolizer to the rule:
```xml
<PolygonSymbolizer><Fill><GraphicFill><Graphic>
  <Mark><WellKnownName>shape://slash</WellKnownName>
    <Stroke><CssParameter name="stroke">#333333</CssParameter><CssParameter name="stroke-width">0.5</CssParameter></Stroke></Mark>
  <Size>8</Size></Graphic></GraphicFill></Fill></PolygonSymbolizer>
```
Built-in marks: `shape://slash`, `backslash`, `times`, `plus`, `dot`, `horline`, `vertline`, `oarrow`, `carrow`.

## Inferred contact (dashed) and fault with ticks

```xml
<LineSymbolizer><Stroke>
  <CssParameter name="stroke">#000000</CssParameter><CssParameter name="stroke-width">1</CssParameter>
  <CssParameter name="stroke-dasharray">6 4</CssParameter></Stroke></LineSymbolizer>
```
```xml
<LineSymbolizer><Stroke><GraphicStroke><Graphic>
  <Mark><WellKnownName>triangle</WellKnownName><Fill><CssParameter name="fill">#000000</CssParameter></Fill></Mark>
  <Size>6</Size></Graphic></GraphicStroke>
  <CssParameter name="stroke-dasharray">6 24</CssParameter></Stroke></LineSymbolizer>
```
Symbols on one side depend on the digitizing direction and on `PerpendicularOffset`. Check a known thrust before publishing: a flipped line inverts the geology.

## Rotated structural symbol

```xml
<PointSymbolizer><Graphic>
  <ExternalGraphic><OnlineResource xlink:type="simple" xlink:href="bedding.svg"/><Format>image/svg+xml</Format></ExternalGraphic>
  <Size>18</Size><Rotation><ogc:PropertyName>strike</ogc:PropertyName></Rotation></Graphic></PointSymbolizer>
```
Rotation is clockwise in degrees. Confirm whether the field holds strike or dip direction, and how the SVG is drawn at 0 degrees; the difference is 90 degrees.

## Labels

```xml
<TextSymbolizer>
  <Label><ogc:PropertyName>unit_code</ogc:PropertyName></Label>
  <Font><CssParameter name="font-family">DejaVu Sans</CssParameter><CssParameter name="font-size">10</CssParameter></Font>
  <Halo><Radius>1.5</Radius><Fill><CssParameter name="fill">#FFFFFF</CssParameter></Fill></Halo>
  <VendorOption name="autoWrap">80</VendorOption>
  <VendorOption name="maxDisplacement">40</VendorOption>
  <VendorOption name="spaceAround">5</VendorOption>
</TextSymbolizer>
```
Lines: add `followLine`, `repeat`, `maxAngleDelta`. `group` labels features with the same text once.

## Raster

```xml
<RasterSymbolizer><ColorMap type="ramp">
  <ColorMapEntry color="#000000" quantity="-9999" opacity="0" label="no data"/>
  <ColorMapEntry color="#2B83BA" quantity="0" label="0"/>
  <ColorMapEntry color="#D7191C" quantity="1000" label="1000"/>
</ColorMap></RasterSymbolizer>
```
`ramp` interpolates, so a transparent no-data entry blends into the first class. Declare no-data in the file instead, or repeat the first colour with `opacity="0"`. Use `intervals` for classes and `values` for coded rasters.

## Automatic classification

With the `sldservice` extension: `GET /rest/sldservice/{layer}/classify.xml?attribute=<field>&method=quantile&intervals=5&ramp=blue&fullSLD=true`. It scans the data: use `bbox` on large tables. Review the breaks before publishing.

## CSS equivalent

```css
[unit_code = 'A'] { fill: #E8A5B7; stroke: #555555; stroke-width: 0.3; }
[@sd < 100k] { label: [unit_code]; font-family: "DejaVu Sans"; font-size: 10; }
```
