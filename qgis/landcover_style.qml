<!DOCTYPE qgis PUBLIC 'http://mrcc.com/qgis.dtd' 'SYSTEM'>
<qgis version="3.28" styleCategories="AllStyleCategories">
  <pipe>
    <rasterrenderer type="paletted" band="1" opacity="1" alphaBand="-1">
      <colorPalette>
        <paletteEntry value="1" color="#1b6b34" label="Trees / woodland" alpha="255"/>
        <paletteEntry value="2" color="#a8d26d" label="Grassland / pasture" alpha="255"/>
        <paletteEntry value="3" color="#e0c368" label="Cropland" alpha="255"/>
        <paletteEntry value="4" color="#c2453b" label="Built-up" alpha="255"/>
        <paletteEntry value="5" color="#b9a08c" label="Bare soil" alpha="255"/>
        <paletteEntry value="6" color="#3a7bd5" label="Water" alpha="255"/>
        <paletteEntry value="0" color="#000000" label="No data" alpha="0"/>
      </colorPalette>
    </rasterrenderer>
    <brightnesscontrast brightness="0" contrast="0"/>
    <rasterresampler maxOversampling="2"/>
  </pipe>
  <blendMode>0</blendMode>
</qgis>
