# Boulder concept prompts

Codex CLI 0.177.1 made each picture with its built-in imagegen tool on 24 December 2026, from Din's approval in the [Phase 8 chat](../../../docs/reviews/phase-8.md). Each is a first picture. New generations will vary.

[All four in the game](00-side-by-side.png) compares them, in sun above and in shade below.

The guide frames were rendered in Unity with the game's own camera, scenery, obstacles and Ottie, plus plain blocks at the true sizes. The script that drew the blocks was temporary and is not kept.

## Model sheets

Attach the [2D glade](../../Review/Grove/2D/Glade.png) and the [trunk sheet](../Obstacles/01-trunk.png) in that order. Combine the shared setup and one boulder, separated by a blank line. The [blue fossil](04-blue-fossil.png) also needs the [first fossil](03-fossil.png) as image 3.

### Shared setup

```text
Use case: stylized-concept
Create ONE landscape 3:2 model reference sheet for a 3D artist, showing a single moving obstacle for Ottie Run, an original storybook 3D forest runner. Image 1 is a render of the actual game world and governs style, materials, color and finish. Image 2 is the existing sheet for a tree trunk obstacle and governs the presentation, shape language, moss and level of detail. Do not copy their layout, characters or objects.
Show the SAME boulder three times at the SAME scale, side by side on one common ground line, well separated: exact front view as the player sees it, the same front view after the boulder has rolled a quarter turn forward, and a three-quarter view from slightly above. Design, proportions and markings must agree across all three. Plain, even, muted sage-gray studio background with a small soft contact shadow. Soft neutral daylight from upper left. High-end animated film finish with chunky sculpted forms, clean bevels, softly painted gradients and restrained fine stone grain.
The boulder is 1.6 metres across, taller than the 1.2 metre otter who must dodge it, and close enough to a ball that it could really roll straight down a trail. Its stone is PALE, clearly lighter than a honey-tan dirt trail in shade and nothing like the dark brown wood of the other obstacles. The silhouette reads instantly as round at thumbnail size and in grayscale. Bold, large markings make the rolling obvious from far away. The object must be buildable as solid geometry. No text, labels, numbers, arrows, grid, border, characters, faces, eyes, motion lines, dust, flowers, mushrooms, cracks with glow, or other props.
```

### [Mossy fieldstone](01-fieldstone.png)

```text
Boulder: MOSSY FIELDSTONE. A rounded pale warm-gray granite boulder with a few broad, soft, worn facets and rounded edges. Three separate chunky patches of the grove's fresh green leafy moss, of clearly different sizes, cling to it at uneven spots around the ball, covering about a quarter of the stone. The stone between them stays clean and pale.
```

### [Banded river stone](02-river.png)

```text
Boulder: BANDED RIVER STONE. A smooth, water-worn, very slightly egg-shaped boulder of pale cool blue-gray stone. Two thick, creamy white quartz bands wrap right around it and cross each other off-center, like ribbon on a parcel but natural, wavy and uneven in width. One small tuft of fresh green moss sits where the bands cross. The rest is calm and smooth.
```

### [Fossil stone](03-fossil.png)

```text
Boulder: FOSSIL STONE. A rounded pale sandy-cream limestone boulder, softly pitted, with one huge raised spiral ammonite fossil set into its front, almost as wide as the stone, in a slightly deeper gray-lilac tone with chunky ridges. A second, smaller spiral sits on the opposite upper side. Two small patches of fresh green moss grow at the edge. When it rolls, the big spiral tumbles over and over.
```

### [Blue fossil stone](04-blue-fossil.png)

```text
Boulder: BLUE FOSSIL STONE. Image 3 is an earlier version. Keep its idea, shape and raised ammonite spirals, and change the colors and the balance. The boulder is a rough, softly pitted, rounded pale cool blue-gray stone with a few broad worn facets, clearly natural rock and never a smooth toy ball. One huge raised spiral ammonite fossil with chunky ridges is set into its front, almost as wide as the stone, in creamy off-white, the brightest part of the object. A second, smaller creamy spiral sits on the opposite upper side, so a spiral shows from most angles as it rolls. One small patch of fresh green leafy moss grows at the edge.
```

## [The chosen boulder, redrawn](05-fieldstone-v2.png)

Din chose the mossy fieldstone. This edit makes it stand out from the trail. Attach the [first sheet](01-fieldstone.png), then the [2D glade](../../Review/Grove/2D/Glade.png). [Before and after](06-before-and-after.png) compares both in the game.

```text
Use case: precise edit of image 1, a model reference sheet of a mossy boulder that the art director has chosen.
Keep the sheet's layout, the three views in the same order, the plain sage-gray background, soft light, scale, round rollable shape, broad worn facets, and the same chunky, leafy, fresh green moss. Image 2 is the game world it must stand out in, on a honey-tan trail.
Change ONLY these things, the same way in all three views:
1. STONE COLOR. Replace the warm beige with a clean, very pale, cool silver-gray granite with a faint blue tint in its shaded facets. No beige, tan, cream or yellow anywhere in the stone. The lit facets are nearly white.
2. FACETS. Make the broad facets a little crisper and more visible, with a few soft chips and shallow cracks between them, so it reads as heavy natural rock and not as a smooth ball. The outline stays round.
3. MOSS. The patches must not look like continents on a globe. Moss grows out of the cracks between the facets: one thick, ragged moss cap over the top left, and two narrower, uneven tufted strips that follow cracks. All together it covers about one fifth of the stone, leaving large calm pale areas.
No text, numbers, arrows, characters, faces, dust or other props.
```

In every sheet the middle view is not a true quarter turn. The moss stays where it was. Model the markings from the front view.

## In the game

Attach the [sun](00-guide-sun.png) or [shade](00-guide-shade.png) guide, then one model sheet. This is the sun prompt.

```text
Use case: precise edit of image 1, a real 9:16 frame from the game Ottie Run.
Image 1 contains one flat, plain gray disc standing on the trail. It is a placeholder that marks the exact position and size of a rolling boulder. Image 2 is the model sheet of that boulder.
Replace ONLY the gray disc with the boulder from image 2, at exactly the same position, width and height, fully three-dimensional, rolling straight toward the camera along its own lane. It is lit by warm morning sun from the upper left. Keep its colors and markings true to the sheet while matching the scene's light and haze. Ground it with a soft contact shadow that follows the direction of the other shadows. A little low dust kicks up right where it touches the trail, and a faint, shallow, darker rolling mark runs behind it, away from the camera, in the middle of its lane. It must stand out at a glance as round, heavy and dangerous.
Keep EVERYTHING else exactly as it is, pixel for pixel where possible: camera, framing, portrait 9:16 shape, trail, lane seams, plants, mushrooms, arches, sky, the otter seen from behind with his pose and size, and every trunk, log and leafy branch in its place. Add no other object, character, text, interface, arrow, motion line, glow or border.
```

For shade, replace the sentence about light with this one.

```text
It stands in the cool shade under the roots, with a little warm light on its upper left edge.
```
