# Luna concept prompts

Din asked for Codex to generate three black panther directions for [Phase 5](../../../docs/PHASES.md#phase-5), then pick one. Codex CLI 0.177.1 made each sheet with its built-in imagegen tool on 22 December 2026. The PNGs are the original outputs. New generations will vary.

Attach [Ottie's Storybook v2 sheet](../Ottie/04-storybook-v2.png) as the style reference. Join the opening, one direction and the pose instructions in that order, separated by blank lines. No photo of Din's cat was used. The crouch faces screen right in all three results, although the prompt asks for left.

## Opening

```text
Use case: stylized-concept
The attached sheet shows Ottie, the approved otter hero of a storybook 3D forest runner. Use it ONLY as a reference for render style, fur finish, eye construction, level of detail and four-panel layout. Do not draw Ottie, his glasses, his colors or his body shape. Design his playful rival, LUNA, a black panther who chases him down a honey-tan dirt trail and catches him with a friendly paw tap. She is mischievous, never scary. Make ONE square 2x2 character pose sheet with exactly four full body Blender-style beauty renders of the SAME panther. Her silhouette matters most from behind and in side profile.
```

## [Velvet](01-velvet.png)

```text
Direction: VELVET. The closest match to the otter's world, a plush storybook big cat. Medium-sized rounded head about 30% of her body length, full soft cheeks with two or three chunky fur locks, broad rounded ears, short soft muzzle. A long, low, supple body with a gentle dip in the back, strong round shoulders and haunches, sturdy legs and big soft paws. Silky blue-black fur in smoothly sculpted masses with fine soft grain, deep midnight blue where light hits and near-black in the shade. Lighter slate-blue edges on the ears. Large warm golden-amber eyes with round pupils, expressive soft brow shapes and a sly closed-mouth smile. A long, thick, plush tail with an S curve and a rounded tip. Soft key light with a cool pale blue rim along the back, on a warm pale peach studio background.
```

## [Button](02-button.png)

```text
Direction: BUTTON. An extra compact, graphic, impish cub, like a premium matte vinyl figurine made from beautifully smooth, simple solids. Super-deformed proportions. A huge wide mochi-shaped head, almost half her body length, with large rounded triangular ears set wide apart. Short bean body carried low to the ground, stubby strong legs and oversized mitten paws with dusty plum toe pads. Flat matte ink-navy coat with almost no fur texture, one crisp lighter periwinkle edge around each ear and a small periwinkle chin. Enormous bright green eyes with big dark round pupils and bright pinpoints, tiny plum nose, smug little lopsided grin with one small blunt tooth. A long tail of even thickness that curls into a bold question-mark hook. Big clean playful shapes and no tiny details. Softbox lighting on a luminous pale mint studio background.
```

## [Ribbon](03-ribbon.png)

```text
Direction: RIBBON. A long, sleek, elegant young huntress in a hand-carved storybook world. Sculpted in broad, softly beveled planes with crisp painted light and shadow shapes, deliberate geometry and no random triangles. Small wedge-shaped head only 22% of her body length, high cheekbones, tall alert ears with pale steel-blue edges, tapered muzzle. A very long, low, flexible body with pronounced shoulder blades, narrow waist, powerful haunches, long athletic legs and neat paws. Blue-black coat stepping from ink on the underside through deep indigo sides to a cooler steel-blue plane along the spine, with very faint darker rosettes just visible on the flanks. Almond-shaped copper-orange eyes, a confident raised brow and a teasing sideways smirk. An extra-long ribbon-like tail, nearly as long as her body, sweeping in one big graceful curve. Crisp warm sunlight on a pale powder blue-gray background.
```

## Pose instructions

```text
Lock Luna's identity across all four panels, with the same head, ears, eye color, coat, paws and tail. She is a FOUR-LEGGED animal and never stands upright like a person. Black fur must stay readable, with visible blue planes and a clear lighter edge, never a flat black blob. One tail, four legs, two ears. No spots of brown, no collar, clothing, jewelry, whisker clutter, bared fangs, snarling or extended claws.
Arrange four equal square quadrants with clean breathing room, consistent scale and materials, a seamless studio floor and soft contact shadows. One complete, uncropped figure per quadrant, including tail, paws and ears. No labels, type, props, scenery, borders, effects or other characters.
TOP LEFT: STANDING seen from directly BEHIND and slightly above, the main gameplay camera. All four paws on the ground, face fully hidden. Backs of both ears, shoulders, haunches and the curved tail read as separate shapes.
TOP RIGHT: FULL BOUND to screen right in strict side profile. A long, low feline gallop at full stretch, front legs reaching forward, back legs pushing out behind, body close to the ground, tail streaming back, eager happy look.
BOTTOM LEFT: PLAYFUL CROUCH facing three-quarter toward screen left. Chest and elbows down, hips raised and ready to wiggle, tail up in a curve, wide bright eyes locked on a target just out of frame.
BOTTOM RIGHT: PAW TAP, three-quarter front view facing screen right. Weight on her hind legs and one front paw, the other front paw lifted to shoulder height and reaching out softly as if to say "tag, you're it". Pads visible, claws hidden, cheeky winning grin.
```

## [Velvet with Button's ears](04-velvet-v2.png)

Din picked Velvet with Button's ears. Attach [Velvet](01-velvet.png) first and [Button](02-button.png) second. He approved the result on 22 December 2026.

```text
Use case: precise-object-edit
Edit image 1 (Velvet, the plush blue-black panther on a warm peach background) in place for a direct before/after comparison. Image 2 (Button, the smooth cub on a mint background) is a reference ONLY for the ears. Return one square, full-bleed 2x2 grid of the same four Velvet poses as image 1. Preserve image 1 exactly except for the ears.

Replace Velvet's round bear-like ears with Button's large, upright, softly pointed triangular cat ears in all four panels. Match Button's ear shape, wide-set placement and size relative to the head, scaled down only as needed to suit Velvet's smaller head. Give each ear a clean, clearly visible lighter periwinkle-blue rim along its outer edge, as on Button. Build the ears from Velvet's own short silky blue-black fur, with a soft darker inner ear, so they belong to this furry character and do not look like vinyl. In the straight back view the two pointed ears and their periwinkle rims must read clearly and symmetrically above the head, with the face still completely hidden.

Lock everything else to image 1. Same head and body proportions, crown locks, cheek tufts, amber eyes, brows, sly closed smile, paws, pads, thick plush tail, blue-black coat, lighting, warm peach studio background and Blender-style finish. Keep the exact composition, cameras, scales and action in all four cells. Top left standing from directly behind, top right full bound to the right in side profile, bottom left playful crouch, bottom right paw tap. Do not copy Button's head, green eyes, pink nose, tooth, chin patch, smooth surface or mint background. Keep every ear, paw and tail inside its quadrant. No letters, borders, labels, comparison insets or new objects.
```

## [Neutral turnaround](05-velvet-v2-turnaround.png)

Attach only [Velvet v2](04-velvet-v2.png). The Blender model is measured from this sheet, with one pixel as one drawing unit of 2 mm.

```text
Use case: identity-preserve
Create ONE square 2x2 full-body character turnaround sheet for a Blender modeler, using the supplied sheet as the exact approved character design. Show this specific young panther, Luna, as if the same 3D sculpt in a single relaxed neutral standing pose were rotated on a turntable beneath a fixed, level, orthographic camera. Replace the action shots with these four angle studies. Reproduce the shape, proportions and finish in the reference with great fidelity.

TOP LEFT: straight-on front, perfectly centered and symmetrical. Head level, both eyes fully visible looking straight ahead, both ears upright, chest and both front legs visible, back legs hidden or just visible behind them.
TOP RIGHT: strict 90 degree side profile facing screen RIGHT. The whole body length, all four legs straight down under the shoulders and hips, one eye visible, and the entire thick tail extending behind her to the left.
BOTTOM LEFT: exact 180 degree straight back. Head fully away, both pointed ears with their periwinkle rims, shoulders just visible past the round haunches, both hind legs, tail root centered on the rump.
BOTTOM RIGHT: classic front three-quarter view, rotated 45 degrees toward screen RIGHT, both eyes visible. Head, body and legs all rotated together.

Neutral stance for all four: standing square on FOUR legs, all paws flat on the floor, legs vertical and evenly spaced with clear air between them, back nearly level, head raised and level, soft friendly brows and the same small sly closed-mouth smile. Tail rooted at the midline at the top of the rump, leaving the body backward and slightly down, then curving up in a gentle S to a rounded tip, held clear of the floor and the legs. The tail stays on the body's center plane, without swinging to either side. Same pose throughout. No movement or head twist.

Preserve EXACTLY the reference's large softly pointed triangular ears with a clean periwinkle-blue rim and dark inner ear, layered swept crown locks, chunky cheek tufts, warm amber eyes with white sclera and dark lids, sculpted brows, small dark nose, slightly lighter slate muzzle, thick rounded legs with big soft four-toed paws, round haunches, deep chest, thick plush tail of even width with a rounded tip, and silky blue-black sculpted fur. Keep the head-to-body ratio of the reference's lower right view.

Production-quality crisp 3D render. Four equal square cells with the same model scale in every cell, matched ground lines and matched ear heights within each row, no perspective or camera tilt. Frame every figure completely including the tail with a little padding on every edge. Plain pale warm gray background, even neutral diffuse studio lighting that clearly shows the dark forms, faint contact shadows right under the paws. No scenery, platform, lines, text, labels, borders or watermark.
```
