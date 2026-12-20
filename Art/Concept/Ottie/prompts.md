# Ottie pose sheet prompts

The [Phase 1 review](../../../docs/reviews/phase-1.md) includes the [neutral turnaround](#neutral-turnaround), the three original directions and a Storybook revision. Each original direction used the built-in imagegen tool with an opaque background and one [original portrait](../../../docs/RESEARCH.md#source-portrait) as the identity reference. The portrait stays outside this repository.

- Path from the repository root `../image-assets/ottie/IMG_2310.JPG`
- SHA-256 `16f1b50e2f9582dd2677e7d0626a8771325a270ddc7770cc1acde79d44685d16`

To repeat a direction, attach the portrait and concatenate the opening, one direction and the pose instructions in that order, separated by blank lines. New generations will vary.

## Opening

```text
Use case: stylized-concept
Use the supplied portrait as Ottie's identity reference. Design a simplified 3D game model of this little otter for a portrait iPhone runner in a sunlit storybook grove. Make ONE square 2x2 character pose sheet with exactly four full body Blender-style beauty renders of the SAME character. The silhouette matters most from behind.
```

## [Storybook](01-storybook.png)

```text
Direction: A gentle, tactile storybook sculpture, closest to the reference. Keep his broad softly flattened head about 45% of his height, low little cupped ears, full sweeping cheeks and pear-shaped warm walnut body, soft oat-colored belly and coffee paws. Eyes have luminous amber irises, white sclera and deep curved brows. A sweet, curious, slightly bookish little athlete. Transform the fur into silky matte, smoothly sculpted masses with a few chunky overlapping locks sweeping out of the cheeks and a short windswept crown tuft. Subtle hand-painted color gradients from dark spine to warm sides and a softly lighter nape. The muscular tail sweeps low in one generous relaxed curve. Rich animation feature maquette, soft golden rim light and diffuse studio key on a warm pale limestone background.
```

## [Button](02-button.png)

```text
Direction: Extra compact, graphic, mischievous little designer toy, like a premium matte vinyl figurine sculpted from beautifully smooth, absolutely simple solids. Super-deformed proportions. Head is a huge wide mochi shape, a little over half his height. Tiny round ear buttons set wide, ONE small curl on his crown, tiny bean body, little paddle feet with exaggerated dark soles. A graphic buttercream double-lobed cheek patch wraps around to form two pale commas below his ears visible from behind. Dark cocoa brown coat, honey belly, espresso mitts. Very bold thick, shiny black circular spectacles with chunky hinges. Dark glossy wide eyes with warm brown rims and bright pinpoints. A fat tapered otter tail making an upward hook off to one side. Big clean playful silhouettes and absolutely no tiny details. Softbox lighting, luminous pale mint studio background, tactile matte surfaces with only eyes, nose and glasses glossy.
```

## [Skipper](03-skipper.png)

```text
Direction: A fleet, rakish young trail runner in a hand-carved storybook world. Stylized low-poly Blender art direction with beautifully designed broad bevels and visible chiseled planes in the anatomy, hand-painted blocks of color, crisp warm sunlight. Distinctive wedge cheeks with two sharp tufts each, a swept-back three-point forelock and cocked dark eyebrows. A rangy upright otter, broad head only 37% of total height, sleek torso, muscular haunches and longer expressive legs, paddle feet and athletic arms. Bright cinnamon chestnut coat with a dark umber tapered mantle down the spine into a long thick flowing rudder tail. Ivory cheek flashes, chocolate paws and soles. Rich hazel eyes with white sclera. Precise polished circular frames stand out against the faceted forms. Pale powder blue gray background. Charming, bold and sculptural. Deliberate geometry, no noisy random triangles.
```

## Pose instructions

```text
Lock Ottie's identity across all four panels. Keep his small rounded ears, warm brown coat, cream cheeks and belly, dark paws, wide dark nose, TWO small adjacent upper front teeth in his grin, large black ROUND eyeglasses with clear lenses. The black temple arms go to the ears and peek out from behind. One solid heavy tapered otter tail attached low, visibly clear of the feet. No individual hairs or whisker strands, no clothing or accessories except spectacles.
Arrange four equal square quadrants with clean breathing room. Consistent scale and materials, seamless studio floor with soft contact shadows. One complete, uncropped figure per quadrant, including tail, feet, ears and glasses. No labels, type, props, scenery, borders, FX, or other characters.
TOP LEFT: IDLE from directly BEHIND and very slightly above. Standing relaxed on two feet, back square to the viewer, face fully hidden. Separate ears, arms, feet and tail in silhouette.
TOP RIGHT: RUNNING to screen right in side three-quarter view. Upright springy sprint, pumping bent arms, one knee high and opposite foot kicking back, happy determined grin, tail streaming behind.
BOTTOM LEFT: TRIPPING to the right. His toe has caught the ground. He's pitching face-first almost horizontally DOWN, nose just above the floor, both arms flung forward to catch himself, hips high, one leg flailing up behind. Wide startled eyes and little open O mouth. Playful split second before impact, glasses still on.
BOTTOM RIGHT: LOOKING BACK, a cheeky glance right at us over his shoulder. Feet and hips facing away, visible back and tail, shoulders turned partway, head turned back to reveal both round lenses, eye contact and his big open two-toothed smile. Natural twist.
```

## [Storybook revision](04-storybook-v2.png)

For this separate edit, supply [Storybook](01-storybook.png) first and [Button](02-button.png) second to the built-in imagegen tool. Use an opaque background and only the following prompt.

```text
Use case: precise-object-edit
Edit image 1 (warm golden Storybook otter) in place for a direct before/after comparison. Image 2 (mint background Button) is a reference ONLY for the black spectacles. Return one square, full-bleed 2x2 grid of the same four Storybook poses as image 1. Preserve image 1 exactly except for two local changes.

1. Fit this same furry otter with Button's noticeably thicker glossy black circular frames, chunky black hinges and wide black temple arms in every pose. Increase rim thickness about 65 percent relative to image 1. Keep the clear lens openings, amber eyes and expression of image 1. In the straight back view the two bold black temple pieces should peek out visibly and symmetrically by the ears, with the face still completely hidden.
2. Lift the original heavy tapered otter tail slightly off the floor. Especially in TOP LEFT rear idle and BOTTOM RIGHT look back, keep the tail sweeping out toward screen LEFT, with the underside held about one paw height above the ground in a low, soft, nearly horizontal curve. Show BOTH feet fully standing on the floor below the tail, with clear space under the tip. Preserve its size, fur, weight, low attachment and taper. In the running and tripping poses keep the existing airborne tail action with a subtle lift to the tip. Avoid a high curl.

Lock everything else to image 1. Same head and body proportions, same layered crown tufts, cheek fur, warm walnut coat, paws, lighting, warm peach studio background, and Blender-style finish. Keep the exact original composition, cameras, scales and action in all four cells. Top left relaxed upright from directly behind, top right happy springy stride to the right, bottom left startled forward trip with both paws out, bottom right grinning back over his shoulder showing both teeth. Keep the entire figure and tail inside each quadrant. No letters, borders, labels, comparison insets or new objects.
```

## Neutral turnaround

Din chose [Storybook v2](04-storybook-v2.png) and approved the glasses. Use that sheet as the sole input to the built-in imagegen tool with an opaque background.

```text
Use case: identity-preserve
Create ONE square 2x2 full-body character turnaround sheet for a Blender modeler using the supplied Storybook v2 image as the exact approved character design. Show this specific little otter, Ottie, as if the same 3D sculpt in a single relaxed neutral pose were rotated on a turntable beneath a fixed level orthographic camera. Replace the action shots with these four angle studies. Reproduce the shape, proportions and finish in the reference with great fidelity.

TOP LEFT: straight-on front, perfectly centered and symmetrical shoulders, both full round lenses visible, feet evenly planted.
TOP RIGHT: strict 90 degree side profile facing screen RIGHT, one eye visible, read the projection of the muzzle, the depth of the glasses and their black arm to the ear, and the entire thick tail extending behind him to the left.
BOTTOM LEFT: exact 180 degree straight back, like the reference's upper left, head fully away, two little rounded ears with the black temple arms peeking beside them. Low tail sweeping toward screen left, raised enough to see both heels.
BOTTOM RIGHT: classic front three-quarter view, rotated 45 degrees toward screen LEFT, both eyes visible, chest and belly in view. Head, body and feet all rotated together.

Neutral stance for all four: upright, level head, gaze straight ahead relative to the face, soft relaxed eyebrows and a tiny friendly closed smile with the two familiar small upper incisors peeking out. Arms relaxed down and slightly out from the sides in a very low A pose, with a little visible air between each paw and the belly. Small dark paws relaxed. Both feet flat, hip width apart, equal weight. Tail rooted at midline low on the rump, heavy soft taper, curves gently to the animal's own left, lifted just clear of the ground. Same pose throughout. No movement or head twist.

Preserve EXACTLY the reference's chunky shiny black circular spectacles with thick rims, substantial hinges and clear lenses, warm amber eyes with white sclera, dark nose, broad fluffy cream cheek tufts, small rounded ears, layered swept crown, cream throat and belly, warm walnut sculpted fur, deep brown paws, round haunches and short legs. Keep the appealing head-to-body ratio of the reference's standing view.

Production-quality crisp 3D render. Four equal square cells with identical figure heights from tuft to sole, matched eye lines and ground lines within each row, no perspective or camera tilt. Frame every figure completely including the tail with a little padding on every edge. Plain pale warm gray background, even neutral diffuse studio lighting for material and form, faint contact shadows right under the feet. No scenery, platform, lines, text, labels, borders or watermark.
```

The first pass drew the front and back tails toward the same edge of the page. The [saved turnaround](05-storybook-v2-turnaround.png) uses this correction with the first pass as its sole input. The three-quarter view faces screen right in the result.

```text
Use case: precise-object-edit
Make a single surgical correction to this exact square 2x2 otter turnaround sheet for a 3D modeler. In the TOP LEFT FRONT VIEW ONLY, mirror the character in place around his vertical body center, so that his thick brown tail sticks out into the blank space on the viewer's RIGHT of his hip. The free tail tip in that cell must point RIGHT toward the middle of the page. The empty area to the viewer's LEFT of his hip must be plain studio background. Keep the front character's head and feet centered at their existing position. The front view's crown sweep should also reverse to be consistent with the back view. Keep the height, width, feet, glasses, smile, colors, studio light and framing identical.
Keep the other THREE cells EXACTLY UNCHANGED. In particular the rear view at bottom left still has its tail extending LEFT, so the front and back tails point in opposite screen directions as they should in a physical turnaround. Leave the side and three-quarter views on the right untouched. No text, dividers, or new details. Output the full square sheet with all four complete figures just as supplied.
```

## Coat grain

Din asked for more of the reference's fine fur. The built-in imagegen tool used [Storybook v2](04-storybook-v2.png) as a reference for a single grayscale [swatch](../../Textures/Ottie/Coat-grain.png). The coat builder samples this original file to paint the UVs and derive tangent-space normals. The actual model, groom and review renders are made in Blender.

```text
Use case: stylized-concept
Asset type: single seamless grayscale diffuse fur texture swatch for UV mapping on a stylized 3D game character. Use the supplied sheet only as a reference for how fine, silky and subtly grouped the fur of this little otter looks. We are isolating just the strand pattern, creating a repeating material.
Make a square, edge-to-edge, orthographic, tiling close-up of one uninterrupted patch of his soft combed body fur seen straight on. Pure achromatic grayscale mid-gray overall. All hairs grow from the TOP to the BOTTOM of the image, nearly parallel with gentle, natural waviness and a little randomness. Many, many very fine individual tapered hair strokes, in overlapping softly pointed little bundles with a subtle undulating rhythm. A dense short plush pelt. Each fine tuft about a twentieth to a tenth of the full image height, thin and wispy at the tips. Thousands of distinct interleaved fine hairs are visible with quiet darker slivers underneath. Restrain contrast, even density and value all over, elegant feature animation brushwork. Flat diffuse albedo, soft gray-on-gray value variations, uniform from edge to edge to repeat seamlessly in both directions. No cast shadows, no specular highlights, no folds, waves, waves of light or dark, fur parting, stripes or patterns, no change of direction. Only fur fills 100% of the image. No animals or characters, no props, no face, no panels, no text, no background.
```
