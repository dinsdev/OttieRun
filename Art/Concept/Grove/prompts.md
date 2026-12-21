# Grove concept prompts

The [Phase 2 comparison](../../../docs/reviews/phase-2.md) shows the three directions. For each still, use the built-in imagegen tool with an opaque background. Attach the two Phase 1 renders below in order. Combine the opening, one direction and the chase view with a blank line between them. New generations will vary.

| Order | Reference | SHA-256 |
| --- | --- | --- |
| 1 | [Rear view](../../Review/Ottie/Rear.png) for the coat and silhouette | `915b6d4fe674a3c4287a6defd29e19b96546e8988cc744976947f523d48b8944` |
| 2 | [Running poses](../../Review/Ottie/Run-chase.png) for the stride | `3b127f779aca4e46e9c4e9605fd611e10dc5042fe83a2126331da9f8918cbd60` |

## Opening

```text
Use case: stylized-concept
Make one full-bleed 9:16 vertical environment keyframe for Ottie Run, an original storybook 3D forest runner. A beautiful, specific world as seen IN PLAY on a phone. Environment is the hero. One continuous image.
The two source renders show only the identity and action of the tiny scale figure. Image 1 is the exact back design. Image 2 is a strip of running poses. Use ONE figure, in the first pose from that strip. Discard the plain studio background and the layout of the references.
```

## [Strawberry Glade](01-strawberry-glade.png)

```text
World direction: Strawberry Glade. Exuberant, fresh, open-air spring grassland inside a colossal forest. A playful rhythm of round shapes in a polished, softly sculpted 3D animation style. The icons are enormous strawberry-red bell-shaped toadstools with creamy raised freckles, buttery fluted gills and curving ivory stems, taller than small trees. One leans into frame from the left above a cool moss bank like an oversized parasol, two smaller ones overlap on the opposite verge well down the trail. Fat clover leaves, a few clusters of white daisies and bouncy cushions of blue-green moss. Chunky curling roots form a single very high arch in the middle distance. Lemon-lime leafy tree crowns part into a big clear patch of blue sky with a few plump white clouds. The sunny glade stretches, bright and welcoming, between them. Clean sunlit honey path. Warm late morning light from upper right, soft leaf shadows along the edges. Keep it bright, simple and delightfully oversized.
```

## [The Root Cathedral](02-root-cathedral.png)

```text
World direction: The Root Cathedral. Step into cool jade shadow beneath a living vaulted tunnel of gigantic, twisting tree roots. Make it feel secret, serene and vast, still a joyful children's adventure in daylight. The hero is the sculptural architecture of the roots themselves. Enormous buttresses sweep up from opposite moss banks, braid high overhead like the ribs of a whale and recede in three nested asymmetric arches towards a small, luminous sunlit yellow-green clearing straight ahead. All arches very high, one generous opening for the full trail. Almost no sky. Design long curling lines of carved indigo and petrol-blue bark and bold celadon moss bands picking up stray shafts of warm natural light from slits high on the left. Clusters of elegant, tall, drooping bell mushrooms with translucent periwinkle caps, pale opal rims and pleated ivory undersides rise at the far sides. Sinuous fiddlehead ferns. The walkable floor is a continuous bright ochre ribbon through deep cool shadows. Dramatic value grouping and rim light. Sculpted 3D volumes with graphic gouache brushwork along the grain, sweeping shapes and compressed rich colors, like a lavish hand-painted animated film background.
```

## [Cloudtop Crossing](03-cloudtop-crossing.png)

```text
World direction: Cloudtop Crossing. Airy, windswept and joyfully high. The earthen path runs along the broad flat top of one impossibly huge tree root high above an endless valley of treetops, soaring towards a monumental pale birch tree growing on the right way ahead. The root is a natural land bridge with low rolled banks of sage moss. Clear views down BOTH sides across layers of distant treetops poking through a soft peach sea of clouds. Big apricot sky and long horizontal ribbons of cloud. Faraway slender root arches span between trees like the curves of a skipping stone. Golden, fluted chanterelle mushrooms the size of parasols grow OUT from the edges, tilted by the wind, with scalloped edges and red-orange gills seen in profile. Red maple foliage blows all one way in big, flattened sculpted fans. Cozy late afternoon sunlight from the side. Make it a lovingly built 3D storybook miniature with tactile carved wood, curling pale birch bark, clean bevels, layered cut-paper leaf shapes and softly painted edges. Strong airy silhouette, stacked distant silhouettes in misty blue, warm persimmon against the sky. A broad, safe, solid trail. No planks or railings.
```

## Chase view

```text
Chase composition: camera a little above and directly behind the runner, looking straight down a level, very broad uninterrupted honey-gold earthen trail. Vanishing point just above frame center. Show exactly THREE equally wide parallel strips of softly compacted warm earth, separated by TWO subtle darker seams of less worn earth converging in perspective, all on the same walkable surface. Trail is six meters wide, each lane two meters. Keep the next long stretch clear and calm. Frame the margins with the richly designed silhouette of the grove. No forks, fences, gaps, road markings or traffic lines.
Show ONE very small full body Ottie running upright away from us, feet at 83% down the image, in the center lane, only about 14% of image height. Match the supplied character's copper fur, big rounded head with swept tufts, little ears, tiny black glasses hinges at the sides, cream V at nape, short legs, heavy tapered otter tail sweeping out to one side above a raised sole. Grounded contact shadow, light from the environment. No clothes.
Use clear, dimensional, art-directed shapes and soft hand-painted color gradients, tactile surfaces and a crisp readable silhouette. No UI, text, borders, title, collectibles, particles, magical sparkles, motion blur, human structures, other creatures or inset views.
```

## Transition prompts

Din chose [Strawberry Glade](01-strawberry-glade.png) for clearings and [The Root Cathedral](02-root-cathedral.png) for tunnels. Use the built-in imagegen tool with an opaque background. For each new still, combine the shared setup, one moment and the framing instructions below, separated by blank lines. The moment includes any extra reference instructions.

Attach the first three images in order for every moment. For the second and third moments, also attach the previous result as image 4. This lets the same landmarks move past the camera.

| Image | Reference | SHA-256 |
| --- | --- | --- |
| 1 | [Strawberry Glade](01-strawberry-glade.png) | `cbdc94be3bd3fd3e52741bd13170345aeaf69ebaaef525dc3bb167a440b6679f` |
| 2 | [The Root Cathedral](02-root-cathedral.png) | `9f614ac9b565738d540e5133f9f94dfc74c0dedb811c1985cef444bb6bff4d13` |
| 3 | [Running poses](../../Review/Ottie/Run-chase.png) | `3b127f779aca4e46e9c4e9605fd611e10dc5042fe83a2126331da9f8918cbd60` |
| 4 for the second moment | [The approach](04-approach.png) | `fee43ea73cbf57c45109e603c17e45cbba8837f8cf44f36c64d6c4b9eadc8559` |
| 4 for the third moment | [Under the first arch](05-first-arch.png) | `bb886a6cdf1c36ca2031048b71c5f69b6c050fc0bd2baaa8838b85c9174f338d` |

### Shared setup

```text
Use case: stylized-concept
Create ONE new 9:16 portrait environment still for Ottie Run. We are moving along a single uninterrupted path from Strawberry Glade into the Root Cathedral and out the far side. Depict only the precise moment described below as a beautiful finished frame seen in play, full bleed. The transition happens in the depth of the landscape.
Image 1 is the approved sunny glade. Image 2 is the approved shaded tunnel, and governs chase camera position, perspective and size of Ottie. Use the exact art direction, colors and materials of these two game scenes. Image 3 is a pose strip of the same otter, only for the running stride. The image must contain one small runner in one forest scene. No panels, collage, split screen, or lettering.
```

### [The approach](04-approach.png)

```text
Moment 1, approach from the sunny side. Ottie runs in FULL SUN. Keep the upper third open to azure sky and soft lime-green crowns. Ahead, for the first time, the clearing flows directly into a visible COOL SHADY ROOT TUNNEL. The entrance is a memorable lopsided arch of two massive mossy roots, a thicker root sweeping from lower left over the road to upper right, a thinner one crossing over it on the right. A small sunny tuft of clover at their crossing. The arch spans the full width of the trail in the middle distance, about half the picture width. We can see two further, blue-green vaulted arches and a tiny sunlit patch through them. The trail leads into that depth. On the right verge before the entrance are two strawberry-red spotted mushrooms, a giant tilted one and a half-sized companion at its foot, with daisies. Bright clover and a cropped red cap on the left foreground edge. The first small cluster of drooping periwinkle mushroom bells and a curling fern grow on the left in the arch's shade. Moss deepens from lime to emerald as it wraps around the bend of the wood. The gold trail carries right through the patchy shade. Ottie has his right heel up and tail sweeping left as in image 2.
```

### [Under the first arch](05-first-arch.png)

```text
Image 4 is the previous moment on this very path. Move the camera and Ottie forward together about twelve meters from image 4 at fixed focal length, keeping Ottie the same size. The scenery should pass around us.

Moment 2, stepping inside the first arch. Our camera is now directly UNDER the enormous mossy blue-green root ceiling. The sunlit outside of the arch is BEHIND and entirely out of view. Zero visible blue sky. Show the gorgeous close underside, deep turquoise and indigo striations sweeping in a great diagonal right across the entire upper edge. The first arch extends far beyond the frame. The last red mushroom of image 4 is already slipping past us, just a cropped sliver of red spotted cap and cream gills cut off by the extreme right edge. Left edge has the cluster of two blue bell mushrooms and tall curled fiddlehead we passed from image 4, now much larger and cropped close. Ahead are mossy banks, delicate periwinkle bell caps and two more massive, overlapping asymmetrical arches receding into delicious cool leafy shade. The tiny, distant, bright patch of clearing is our goal. Emphasize the change to jade shade around us, with one beautiful broad oblique shaft of sunlight from a gap high on the left catching a ribbon of moss, then spilling onto the warm path in front of Ottie. Bounce cool color onto Ottie's silhouette, keep him distinct with golden light on his ears. Reverse the phase of the stride relative to the preceding frame: use pose FOUR of image 3 with the LEFT sole up, right foot landing, tail swinging out to the RIGHT.
```

### [Back into daylight](06-daylight.png)

```text
Image 4 is the previous moment under the first arch. Advance along the exact same trail with the same camera and character size until you reach its far exit, several arches further on.

Moment 3, the sunlit reveal. We are just INSIDE the very LAST root arch, about to burst back OUT into Strawberry Glade. A fresh composition: the last great curving root curls above us, its blue-green shadowed underside and banks forming a thick, continuous, dark natural frame only around the TOP AND SIDES of the picture. The huge open center is a joyous, brightly lit, expansive, sun-drenched view of the glade from image 1. All tunnel arches are now BEHIND us. No more arches across the path ahead. Make the exit unmistakable. The saturated clear blue sky, soft white clouds, high rounded chartreuse crowns, enormous tilted red cap with creamy raised spots and fluted ivory stem on the LEFT in the sunshine, smaller spotted caps, white daisies, bright clover and rolling moss extend deep into the distance. Shaded cool ferns and a few graceful periwinkle bells cling to the shadowed right edge of the exit close to camera. A few clover leaves catching the light among the ferns on the left connect the two spaces.
Ottie is still in soft shade with a fine golden rim from the clearing on his crown and ears, tail lifted to the left, right heel up as in image 2. A long soft tongue of sunshine comes down the trail almost to his feet, leaving some cool shadows on the foreground edges. Let the trail get lighter as it flows into the glade. Preserve rich detail and warm ground color in bright areas, no whiteout, bloom or glare.
```

### Framing

```text
Preserve the centered, slightly elevated rear chase camera of image 2, camera level, horizon about 42 percent down, and the EXACT same warm honey-colored earthen trail from edge to edge in the foreground. Three wide equal lanes on one flat continuous six meter wide surface, exactly two faint darker worn seams running smoothly through sun and shade right to the vanishing point. Clear empty ground ahead. Keep a soft pool of light under the character, a small contact shadow, simple broad patches of light and shadow. Richest forms at the verges, clean readable center. Beautifully rounded sculpted 3D storybook world with painted gradients, gently textured surface detail, warm sunlight filtering from upper left, cool soft sky fill, one consistent time of day.
Match Ottie's model and size from image 2 at lower center in the middle lane, running on two legs away from us, feet about 86 percent down the picture. Copper fur, swept tufts, little round ears, tiny black glasses hinges, light V nape, short dark feet, thick tapered otter tail. Preserve his silhouette against the ground. No other characters, text, UI, collectibles, sparkles, signs, manmade structures, obstacles, forks, crosswise threshold lines or harsh edges of light across the path.
```
