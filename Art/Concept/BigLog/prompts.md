# Big log concept prompts

Codex CLI 0.177.1 made each picture with its built-in imagegen tool on 24 December 2026, from Din's approval in the [Phase 8 chat](../../../docs/reviews/phase-8.md). Each is a first picture. New generations will vary.

[All three in the game](00-side-by-side.png) shows them together.

The guide frames were rendered in Unity with the game's own camera, scenery, obstacles and Ottie, plus plain blocks at the true sizes. The script that drew the blocks was temporary and is not kept.

## [Model sheet](01-big-log.png)

Attach the [2D glade](../../Review/Grove/2D/Glade.png), the [small log](../Obstacles/03-log-slim.png) and the [sun guide](00-guide-sun.png) in that order.

```text
Use case: stylized-concept
Create ONE landscape 3:2 model reference sheet for a 3D artist, showing one big fallen tree for Ottie Run, an original storybook 3D forest runner. A small otter runs along its top. Image 1 is a render of the actual game world and governs style, materials, color and finish. Image 2 is the existing sheet for the small log the otter jumps over: match its bark, pale ringed cut wood, moss and level of detail. Image 3 is a rough block model in the game that fixes the proportions of both versions: the LEFT block has a ramp, the RIGHT block has a flat upright end.
Object: THE BIG LOG. A huge, long, straight fallen trunk lying ALONG the direction of travel, sunk into the ground so only its upper part shows. 1.7 metres wide, 1.0 metre from ground to walkway and about 16 metres long. Its top is a broad, gently flattened, continuous carpet of short, calm, fresh green moss, clearly a path to run on, with no lumps, stubs, plants or branches on it. The sides are warm deep chocolate-brown bark in broad ridges running along the length, clearly darker than a honey-tan trail.
It comes with two different near ends that must never be confused:
RAMP END, the way up. The near end is broken off at a long, gentle slope about 3 metres long, starting flush with the ground and rising smoothly to the walkway. The slope is smooth, worn, pale honey split wood with long grain, and the green moss carpet runs down its middle like a tongue, all the way to the ground. It says "run up here".
BLUNT END, a wall. The near end is cut straight across: an upright, flat, pale creamy-yellow face with four bold, dark growth rings inside a thick dark bark rim, filling the full width and height. It says "stop".
Layout: four views, two by two, well separated. Top left: RAMP END, exact front view as the player sees it. Top right: BLUNT END, exact front view. Bottom left: RAMP END in three-quarter view from above, showing the slope and a long stretch of log behind it. Bottom right: BLUNT END in the same three-quarter view. Same log, same scale and details in all four.
Plain, even, muted sage-gray studio background with a small soft contact shadow. Soft neutral daylight from upper left. High-end animated film finish with chunky sculpted forms, clean bevels, softly painted gradients and restrained fine bark grain. Buildable as solid geometry. No hollow, tunnel, steps, text, labels, numbers, arrows, grid, border, characters, mushrooms, flowers or other props.
```

## [Both ends in the sun](02-sun.png)

Attach the [sun guide](00-guide-sun.png), then the model sheet.

```text
Use case: precise edit of image 1, a real 9:16 frame from the game Ottie Run.
Image 1 contains two long, flat-colored block shapes lying along the trail, one in the left lane and one in the right lane. They are placeholders that mark the exact position, width, height and length of two big fallen logs. Image 2 is the model sheet of that log with its two ends.
Replace ONLY the two block shapes with the finished log from image 2, in exactly the same place, size and perspective. The block with a light green slope becomes the log with the RAMP END: its slope starts flush with the trail exactly where the block's slope starts, and the moss carpet runs down it to the ground. The block with an upright cream face becomes the log with the BLUNT END: a flat upright cut face with bold growth rings and a thick bark rim. Both are fully three-dimensional, straight and parallel to the lane seams, with flat, runnable moss on top and brown bark sides, and each stays inside its own lane. They are lit by warm morning sun from the upper left. Ground both with soft contact shadows that follow the other shadows. The way up and the wall must be told apart at a glance.
Keep EVERYTHING else exactly as it is, pixel for pixel where possible: camera, framing, portrait 9:16 shape, trail, lane seams, plants, mushrooms, arches, sky, the otter seen from behind with his pose, size and place, and every trunk, small log and leafy branch. Add no other object, character, text, interface, arrow, motion line, glow or border.
```

## [Both ends in the shade](03-shade.png)

Attach the [shade guide](00-guide-shade.png), then the model sheet. Replace the sentence about light with this one.

```text
They lie in the cool shade under the roots with a little warm light on the moss.
```

## [On top](04-on-top.png)

Attach the [guide](00-guide-on-top.png), the model sheet and the [mossy fieldstone](../Boulder/01-fieldstone.png) in that order.

```text
Use case: precise edit of image 1, a real 9:16 frame from the game Ottie Run.
Image 1 contains two placeholders. One is a long flat green and brown block along the left lane, with the otter running on top of it. The other is a plain gray disc on the trail in the middle lane. Image 2 is the model sheet of a big fallen log. Image 3 is the model sheet of a rolling boulder.
Replace ONLY the placeholders. The block becomes the finished log from image 2, seen from above and behind as he runs along its top: a flat, calm, fresh green moss carpet, with brown ridged bark on the side that faces the middle lane, in exactly the same place, size and perspective, running straight ahead and ending where the block ends. The gray disc becomes the boulder from image 3, at exactly the same position and size, rolling toward the camera down the middle lane on the ground, so it will thunder past beside and below the otter. A little low dust where it touches the trail. Lit by warm morning sun from the upper left. The otter's feet touch the moss, with his soft shadow falling on it. Ground both objects with soft contact shadows.
Keep EVERYTHING else exactly as it is, pixel for pixel where possible: camera, framing, portrait 9:16 shape, trail, lane seams, plants, mushrooms, arches, sky, the otter seen from behind with his pose, size and place, and every trunk, small log and leafy branch. Add no other object, character, text, interface, arrow, motion line, glow or border.
```
