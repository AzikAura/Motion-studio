# Photoreal hero-frame QA rubric

Score each 0 (fail), 1 (close), 2 (photograph-level). Pass = total >= 16/20
AND no zero in items 1, 3, 5, 7. Blind review: score the image before
reading the prompt or scene notes. List top 3 flaws, fix, re-render same
camera. Keep every iteration file; never overwrite.

1. **Framing/composition** — product 75-85% of frame height, no poster
   text, no flat backdrop/hard horizon, background depth reads as cafe/studio.
2. **Geometry** — real proportions, wall thickness, bevels, lid/handle/spout
   joined plausibly, nothing floating, tilted without cause, or intersecting.
3. **Glass** — transmission with IOR, thickness visible at rim/base, edge
   highlights, condensation or micro variation, contents visible through it.
4. **Liquid** — color/absorption depth, meniscus, surface ripple, viscosity
   matches type (puree/syrup thick, water thin), level plausible.
5. **Flow** — stream starts at source lip, continuous, correct thickness and
   arc, splash/droplets at impact, nothing outside the vessel.
6. **Organic detail** — fruit segments/pith/vesicles or texture, mint leaf
   shape/vein/translucency, no colored discs or spheres as food.
7. **Light** — soft key with direction, strip/rim on glass+metal, bounce
   fill, warm practicals/bokeh, contact shadow, caustic hint, exposure
   balanced (no clipped product whites, no crushed blacks).
8. **Materials** — metal brushed/anisotropic feel, wood/stone PBR grain,
   roughness variation; no uniform plastic anywhere in focus.
9. **Steam/atmosphere** — volumetric or layered, backlit, soft edges,
   density falls off; no white cone, no hard sprite cards.
10. **Photograph test** — beside Aura's reference, could this pass as a
    cafe product photo at phone size? Noise/fireflies controlled, DOF
    plausible, color grade warm and filmic (AgX), no CGI saturation.

## Automatic fails (any one = reject regardless of score)

- Giant typography or measurement text not requested by Aura.
- Flat single-color background or visible backdrop horizon behind product.
- Ingredients/stream outside vessel, floating lid, text intersecting object.
- Stream detached from jigger/kettle lip or hair-thin for puree/syrup.
- Product under 60% of frame height in a hero shot.
- Fake transparent+glossy glass presented as final photoreal material.
