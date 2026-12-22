# Obstacle concept prompts

Din asked for Codex to generate references for the [Phase 2E obstacles](../../../docs/PHASES.md#phase-2e). Codex CLI 0.177.1 made each image with its built-in imagegen tool on 21 December 2026. The PNGs are the original outputs. New generations will vary.

The pictures guide shape, color and material. The [starting sizes](../../../docs/reviews/phase-2.md#starting-sizes) set the model's dimensions.

## Model sheets

Attach the [2D glade](../../Review/Grove/2D/Glade.png) and the [2C asset sheet](../../Review/Grove/2C/Assets.png) in that order. Combine the shared setup and one object, separated by a blank line.

### Shared setup

```text
Use case: stylized-concept
Create ONE landscape 3:2 model reference sheet for a 3D artist, showing a single obstacle for Ottie Run, an original storybook 3D forest runner. Image 1 is a render of the actual game world and governs style, materials, color and finish. Image 2 is the existing forest asset library and governs shape language, the leaf shapes, bark and moss. Use neither image's layout, characters or text.
Show the SAME object three times at the SAME scale, side by side on one common ground line, well separated: exact front view as the player sees it, exact right side view, and a three-quarter front view from slightly above. Design, proportions and details must agree across all three views. Plain, even, muted sage-gray studio background with a small soft contact shadow. Soft neutral daylight from upper left. High-end animated film finish with chunky sculpted forms, clean bevels, softly painted gradients and restrained fine bark grain. A bold silhouette that reads instantly at thumbnail size and still reads in grayscale. The object must be buildable as solid geometry. No text, labels, numbers, arrows, rulers, grid, border, characters, mushrooms, flowers, faces, sparkles or other props.
```

### [Trunk](01-trunk.png)

```text
Object: STANDING TRUNK. The player must dodge sideways around it. It can never look jumpable or passable underneath.
A stout, snapped-off old tree trunk standing upright, 2.6 metres tall and about 1.3 metres wide at the shaft, flaring to 1.7 metres across at a few short, thick root toes that hug the ground. About twice as tall as it is wide. Nearly vertical with only a slight bend. Warm deep chocolate-brown bark in broad vertical ridges, clearly darker than a honey-tan dirt trail. The broken top is a chunky crown of four or five big blunt splinters exposing pale creamy-yellow heartwood, the brightest part of the object. A thick cap of fresh moss drapes over one shoulder, plus small moss patches on the root toes. One short, blunt knot stub on the side, well within the root width. Solid all the way through. No hollow, door, hole, branches, hanging leaves or foliage.
```

### [Log](02-log.png)

```text
Object: FALLEN LOG. The player jumps over it. It must look low, solid and heavy, with no gap underneath.
A short, straight, fat log lying on its side ACROSS the direction of travel, so the front view shows its long side. 1.8 metres long and only 0.42 metres tall overall, including moss. About four times as long as it is tall. It sits flat and slightly sunk on the ground along its whole length. Both ends are cleanly sawn, thick discs of pale creamy-yellow wood with three or four simple, bold growth rings and a dark bark rim. Angle the cut faces a little toward the front so a pale oval end is plainly visible in the front view too. Warm deep chocolate-brown bark with broad ridges running along the length, clearly darker than a honey-tan dirt trail. A low, thin strip of fresh green moss along the top, leaving most of the bark visible on the front. One tiny sawn stub flush with the front. The top line stays low and nearly level. No upright branches, leaves, ferns, hollow center or supports.
```

### [Branch](04-branch.png)

```text
Object: LOW BRANCH. The player slides underneath it. The wide, open gap beneath is the most important feature.
A freestanding low bough that spans one lane. Overall 2.0 metres wide and 2.1 metres tall. Two slim, gnarled brown stems rise from the ground at the extreme left and right edges, each about 0.15 metres thick with a tiny root foot. They bend inward and join one heavy horizontal bough across the top. A dense, layered mass of big rounded lime-green leaves fills the whole upper half from the bough upward, so nobody could jump over or through it. From the underside of the bough hangs a short, even fringe of overlapping leaves, ending in a clean, almost level line exactly 1.0 metre above the ground. Everything below that line, between the two stems, is COMPLETELY EMPTY: a clear rectangular opening about 1.65 metres wide and 1.0 metre high, showing only plain background. The opening is a little under half the total height. The lowest row of fringe leaves is lighter yellow-green, so the bottom edge reads as a bright horizontal line against the darker leaves above. In the side view the canopy is about 0.7 metres deep. No trailing vines, long strands, fruit, or ground foliage in the opening.
```

## Proportion edits

Attach the first version of the same obstacle as the edit source.

### [Slimmer log](03-log-slim.png)

```text
Edit the attached model reference sheet. Keep the same fallen log design, materials, colors, moss, pale ringed cut ends, lighting, plain sage-gray background and the same three views in the same order: exact front, exact right side, three-quarter front. Change ONLY the proportions, identically in all three views.
Make the log slimmer and lower. In the front view its total height including moss is less than one quarter of its length (length 1.8, height 0.42). The round end in the side view has that same 0.42 height, so it is small beside the long front view. Keep it seated flat on the ground, with the pale cut ends visible in the front view. Thin the moss so the top line stays low and nearly level. No text, numbers, arrows, characters or extra props.
```

### [Taller branch](05-branch-tall.png)

```text
Edit the attached model reference sheet. Keep the same obstacle design, materials, colors, leaf shapes, lighting, plain sage-gray background and the same three views in the same order: exact front, exact right side, three-quarter front. Change ONLY the proportions, identically in all three views.
Make the obstacle TALLER and the opening beneath it much higher. In the front view the overall silhouette is slightly taller than it is wide (width 2.0, height 2.1). Lengthen the two bare stems so the bright yellow-green leaf fringe ends in a level line at 48 percent of the total height. The clear opening is 1.0 high by 1.65 wide. Make the stems slimmer, about 0.15 thick, and nearly vertical at the extreme left and right edges, so the opening is a clean open rectangle. The leafy canopy fills the upper half. Nothing hangs or grows in the opening. Scale the views to fit the sheet with generous margins. No text, numbers, arrows, characters or extra props.
```

## Grove views

For [sun](06-sun.png), image 1 is the [2D glade](../../Review/Grove/2D/Glade.png). For [shade](07-shade.png), it is the [2D cathedral](../../Review/Grove/2D/Cathedral.png). Images 2 through 5 are the [trunk](01-trunk.png), [first log](02-log.png), [taller branch](05-branch-tall.png) and [first branch](04-branch.png).

```text
Edit image 1, a 9:16 render from the game Ottie Run. Keep its camera, framing, trail, two dark lane seams, scenery, lighting, colors and the small otter seen from behind EXACTLY as they are. Add only one row of three obstacles standing on the trail, all at the same distance ahead of the otter, about midway up the visible trail, with each obstacle centered in its own lane.
LEFT lane: the standing trunk from image 2. Twice the otter's real height, solid, with its pale splintered crown.
CENTER lane: the fallen log from image 3, lying across the lane. Its height is only a third of the otter's real height and it is about four times as long as it is tall. Pale cut ends visible.
RIGHT lane: the leafy low branch from image 4. A tall, clear, empty opening under its level bright leaf fringe, a little lower than the otter's standing height, with trail visible through it. Give its two slim stems the natural gnarled bends of image 5, kept at the lane's outer edges.
Each obstacle fits within its own lane without crossing a lane seam. Scale them in correct perspective for their distance. Match the scene's light direction, color and haze, and ground each with a soft contact shadow. All three must read instantly against the honey-colored trail. No other obstacles or changes. No text, UI, arrows, borders or panels.
```

The [grayscale pair](08-grayscale.png) is an ffmpeg conversion of both views.
