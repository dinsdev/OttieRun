# Grove swatches

Din asked for Codex to generate any textures for the [revised ground](../../../docs/reviews/phase-2.md#phase-2b--ground-and-landscape). Codex CLI 0.177.1 made both with its built-in imagegen tool on 21 December 2026. Each used [Strawberry Glade](../../Concept/Grove/01-strawberry-glade.png) as a style and color reference. The files are the original 1254 x 1254 images.

Generated edges are not relied on to tile. The [paint script](../../Tools/grove_paint.py) blends the edges, removes broad patches and balances each picture around middle gray before packing it in the scene. Ruts, pebbles and the ragged border are painted in code.

## Soil

[Soil.png](Soil.png)

```text
Use the attached image only for the style and color of the sunlit dirt. Generate one seamless square albedo texture filling the entire frame, viewed perfectly straight down in orthographic projection. Show 2 metres by 2 metres of dry, compacted sandy trail earth in a high-end animated film. Warm pale golden honey-tan, clearly sandier and less orange than terracotta. Rich believable fine detail everywhere with packed fine sand grain, tiny grit, small soil crumbs, faint shallow scuffs and soft lighter dusty patches. Distribute detail evenly with no focal point. Completely flat, even, shadowless ambient light. No cast shadows, shading gradients, vignette, stones larger than 1 cm, cracks, grass, leaves, footprints, lines, tracks, characters, scenery, text or border. Match opposite edges seamlessly in both axes so the texture repeats continuously on all four sides.
```

## Moss

[Moss.png](Moss.png)

```text
The attached image is a style and color reference only. A seamless, tileable square texture swatch, viewed perfectly straight down (orthographic, no perspective), of plush velvety forest moss in a high-end animated film, matching the mossy cushions in the reference: 1 metre by 1 metre. Dense short soft pile made of thousands of tiny star-shaped moss tips and fine short fronds, clumping into small soft rounded tufts 4 to 10 cm wide, with slightly deeper green between the tufts and fresh lighter tips. Medium natural green, moderate contrast, evenly distributed with no focal point. Completely flat, even, shadowless ambient light. No flowers, no leaves, no clover, no long grass, no soil, no stones, no text, no border. Edges must tile on all four sides.
```
