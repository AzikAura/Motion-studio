# Materials and lighting cookbook

Starting values, then tune to reference. Blender 4.x/5.x Principled BSDF
input names; guard optional inputs in code (kit does this).

## Glass (borosilicate teapot)

- Transmission Weight 1.0, IOR 1.47-1.52, Roughness 0.03-0.08 with noise
  variation, Base Color near white with slight warm tint only if reference
  shows it. Thickness: real solidified wall (2-4 mm at scale) preferred;
  Thickness input as fallback.
- Volume Absorption very light warm tint for thick base/rim depth.
- Condensation: Voronoi/noise-driven roughness + bump patches on outer wall,
  denser above liquid line. Droplets: small flattened spheres only in hero
  close-ups (cost).
- Shadow caustics on; transparent bounces >= 16 or glass goes dark.

## Liquid / puree / syrup

- Tea/juice: Transmission 0.6-1.0 or volume absorption with density tuned
  so center is darker than edges; Roughness 0.05-0.15; IOR 1.33.
- Strawberry puree: mostly opaque, Subsurface Weight 0.3-0.6, radius red,
  Roughness 0.25-0.4, slight noise bump; stream thick (8-14 mm), slow arc.
- Syrup: Transmission 0.8, amber absorption, Roughness 0.05, stream
  4-8 mm with glossy highlight streak.
- Meniscus: torus/disc lip at wall contact, slightly lighter color.

## Fruit and mint

- Orange slice: textured face (CC0 or project texture) + pith ring +
  peel with bump; Subsurface 0.2-0.4 orange radius. Discs with flat color
  fail the rubric.
- Mint: leaf-shaped plane (pointed oval, folded center vein), green with
  vein texture or noise, Translucent/SSS 0.2, Roughness 0.5-0.7, edges
  slightly curled. Spheres/ellipsoids fail.

## Metals

- Brushed steel jigger: Metallic 1, Roughness 0.25-0.4 anisotropic,
  noise-stretched roughness map, dark environment reflections via strip
  lights (metal is only as good as what it reflects).
- Gold lid: Metallic 1, Base Color warm gold, Roughness 0.15-0.3 with
  micro scratches; crystal knob: Transmission 1, IOR 1.55, flat shading
  facets.

## Counter and set

- Wood/stone counter: CC0 PBR set (diffuse, roughness, normal) at real
  texel scale; Roughness 0.35-0.6 for soft reflection of product base.
- Shelves/bottles: dark silhouettes, low saturation, out of focus; bottle
  glass gets simple transmission or glossy dark material (background cost).
- Practicals: small emissive spheres/planes warm (2700-3200K feel) for
  bokeh; keep below clipping except centers.

## Lighting rigs (kit presets)

- `cafe_window`: large warm area key camera-left (softbox 1.2x1.8 m feel),
  cool-neutral fill card right at low power, strip rim behind-right,
  practicals in set, HDRI 0.15-0.35 for reflections only.
- `studio_softbox`: two vertical strip softboxes for glass/metal edges,
  overhead soft key, black cards to carve reflections, gradient backdrop
  geometry (curved), no flat wall.
- `backlit_steam`: cafe_window + strong warm spot/area behind product
  aimed through steam zone, flag so lens flare does not wash product.

Exposure: set lights so product mid-tones sit mid-histogram in AgX;
raise key before raising world strength. World/HDRI is reflection support,
not the key light.
