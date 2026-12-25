# Sign part prompts

The parts of every sign, cut free of the approved pictures. Codex CLI 0.177.1 made them with its built-in imagegen tool on 24 December 2026. Din approved the art that day: "you have my approval for any art! Just ping me and show me". Each is a first picture. New generations will vary.

The words are not in these pictures. [build_ui_letters.py](../Tools/build_ui_letters.py) cuts them, so numbers can change. Only "Ottie Run" is painted. [build_ui_sprites.py](../Tools/build_ui_sprites.py) removes the flat background and saves the game's sprites. Both write to [the game](../../Game/Assets/UI/Art).

The loading picture is not new. It is [the approved chase](../Concept/Loading/03-chase.png), made four times larger on the Mac by [sharpen_picture.swift](../Tools/sharpen_picture.swift), then saved at 1472 by 2870 pixels. [ui-requirements.txt](../Tools/ui-requirements.txt) lists the Python packages all three steps use.

```sh
mkdir -p .work
swiftc -O Art/Tools/sharpen_picture.swift -o .work/sharpen
.work/sharpen Art/Concept/Loading/03-chase.png .work/chase4.png
uv run --no-project --python 3.12 --with-requirements Art/Tools/ui-requirements.txt python -c "
from PIL import Image
Image.open('.work/chase4.png').convert('RGB').resize((1472, 2870), Image.LANCZOS).save(
    'Game/Assets/UI/Art/chase.jpg', quality=93, subsampling=0, optimize=True)"
```

## Shared setup

Attach a close crop of the approved picture that shows the part. Start with this.

```text
Use the built-in image generation tool exactly once to make ONE picture, then stop. Do not edit any file, run no other task and write no code. Din, the owner of this project, approved this art in writing on 24 December 2026: "you have my approval for any art! Just ping me and show me".
```

The paused, result, new best, run, tag and log parts add this.

```text
Use case: precise edit of image 1, to make a production game sprite.
Image 1 is a close crop of Din's APPROVED carved sign from the storybook 3D game Ottie Run. Redraw exactly that object, larger, sharper and complete, as an isolated sprite. Match its silhouette, proportions, tilt, wobbly outline, thick braided rope-like bark rim, pale honey heartwood face with fine horizontal wood grain, fluffy moss along the top edge, leaves, daisy, colors and warm sunlight from the upper left. Same place for every leaf, petal and tuft.
BACKGROUND: one perfectly flat, uniform, pure blue #0000FF from edge to edge. No scenery, no gradient, no cast shadow, no glow and no blue reflected on the object. Clean, crisp outer edges.
FRAMING: the whole object is centered and fills about 90 percent of the picture width, with a clear blue margin on all four sides. Nothing is cut off. Seen straight on, exactly like image 1.
FINISH: high-end 3D animated film prop, crisp detail, soft shading inside the rim where it meets the face.
```

## Paused sign

```text
CHANGE: remove ALL lettering. The wood face is completely blank, continuous, clean pale heartwood with subtle even grain. Keep the one daisy with two big leaves on the top right corner and the moss along the top.
NO text, letters, numbers, marks, watermark or extra decoration. Landscape picture, 3:2.
```

## Result sign

```text
CHANGE: remove ALL lettering. The wood face is completely blank, continuous, clean pale heartwood with subtle even grain. Keep Luna's one flat, matte, deep indigo ink paw print stamped at the upper right corner with its outer toes running onto the bark rim, wood grain showing through the ink. Keep the moss along the top and the one daisy with four or five leaves at the lower left corner.
NO text, letters, numbers, other marks, watermark or extra decoration. Landscape picture, 3:2.
```

## New best sign

```text
CHANGE: remove ALL lettering. The wood face is completely blank, continuous, clean pale heartwood with subtle even grain. Keep Luna's one flat, matte, deep indigo ink paw print stamped at the upper right corner with its outer toes running onto the bark rim, wood grain showing through the ink. Keep every daisy and leaf where it is: four daisies of different sizes with leaves along the mossy top edge, and two daisies with leaves at the lower left corner.
NO text, letters, numbers, other marks, watermark or extra decoration. Landscape picture, 3:2.
```

## Run sign

```text
CHANGE: draw ONLY the main upper sign: the wide oval board with its bark rim, the moss over its top left corner and the one small daisy. Remove the small hanging "Best" plank, both short green loops below it and both long vines above it, and complete the bark rim where they were. Remove ALL lettering. The wood face is completely blank, continuous, clean pale heartwood with subtle grain.
NO text, letters, numbers, vines, loops, second board, watermark or extra decoration. Landscape picture, 3:2.
```

## Best tag

```text
CHANGE: draw ONLY the small lower plank and the two short twisted green vine loops that hold it. Remove the big upper sign completely. The plank is a slim, wide board with rounded ends, a thin smooth bark rim and a blank pale heartwood face. The two short, thick, twisted green vine loops stand up from its top edge, one a fifth of the way in from each end, exactly as in image 1, and end in the open blue above it, ready to tuck behind the big sign. Remove ALL lettering from the plank.
NO text, letters, numbers, moss, daisy, second board, watermark or extra decoration. Landscape picture, 3:2.
```

## Round log

```text
Image 1 shows the round pause button. CHANGE: remove the two dark bars. The face is one blank, clean, pale heartwood disc with very faint growth rings. Keep the round log slice, its chunky dark bark rim made of short segments, and its slightly uneven circle.
NO bars, symbols, text, moss, flower, leaves, watermark or extra decoration. Square picture.
```

## Vines

```text
Use case: production game sprite, matched to image 1.
Image 1 is a crop of Din's APPROVED hanging sign from the storybook 3D game Ottie Run. Draw ONLY its hanging vines, as one isolated sprite: two separate, nearly straight, vertical, thin twisted green vines, exactly the kind that hold the sign in image 1, each with a few small fresh leaves and one or two tiny curling tendrils. They hang side by side with wide open space between them, run the full height of the picture and are cut off cleanly by its top and bottom edges. Each vine keeps the same thickness and the same horizontal position from top to bottom. Warm sunlight from the upper left, high-end 3D animated film finish, crisp edges.
BACKGROUND: one perfectly flat, uniform, pure blue #0000FF. No scenery, gradient, shadow, glow or blue reflections.
NO sign, wood, moss, flower, character, text or watermark. Portrait picture, 2:3.
```

## Luna peeking

```text
Use case: production game sprite, matched to image 1.
Image 1 is a crop of Din's APPROVED run sign from the storybook 3D game Ottie Run, with Luna the panther peeking over it. Draw ONLY Luna, isolated: the domed top of her furry head seen from the front, cut off low by a straight horizontal line just above where her eyes would be, with her two pointed ears with lavender inner linings, and separately, to the left and right of the head and lower down, her two soft rounded front paws with four toes each, as if hooked over an edge. The paws are fully visible, do not touch the head, and have clear open space all around them. Deep indigo, almost black fur, lavender ear linings, exactly the look of image 1. No eyes, no face. Playful, never scary. Warm sunlight from the upper left, soft lavender rim light, high-end 3D animated film finish, crisp soft fur edges.
BACKGROUND: one perfectly flat, uniform, pure green #00FF00. No scenery, gradient, shadow, glow or green reflections.
NO sign, wood, moss, vines, text or watermark. Landscape picture, 3:2.
```

## Opening sign

```text
Use case: precise edit of image 1, to make a production game sprite.
Image 1 is a crop of Din's APPROVED opening screen from the storybook 3D game Ottie Run. Draw ONLY its big wooden trail sign, isolated, larger and sharper: the same wide board in the same slight perspective, tilted up to the right, with its wobbly bark rim, pale heartwood face, soft dappled leaf shadows, moss along the top edge, the daisy with leaves at the upper left, and the same huge deep engraved words "Ottie" and below it "Run" in the same fat rounded hand-carved letters, cut into the wood. Keep the lettering exactly as in image 1. Keep both sturdy bark-covered posts, with their rounded cut tops rising above the board and both posts running down below the board, complete and unobstructed, all the way to the bottom of the picture.
CHANGE: remove the small "Best 240 m" arrow plank and show the complete right post where it was. Remove Ottie, Luna, the forest, the toadstool, the plants and the phone.
BACKGROUND: one perfectly flat, uniform, pure blue #0000FF from edge to edge. No scenery, gradient, cast shadow, glow or blue reflections. The space between the posts is blue too.
FRAMING: the board fills about 92 percent of the picture width with a clear blue margin at the left, right and top. The posts end at the bottom edge.
The only text is "Ottie Run", spelled exactly, once. NO other text, plank, grass, ivy or watermark. Square picture.
```

## Best arrow

```text
Use case: precise edit of image 1, to make a production game sprite.
Image 1 is a crop of Din's APPROVED opening screen from the storybook 3D game Ottie Run. Draw ONLY its small arrow-shaped wooden plank, the one that says "Best 240 m", isolated, much larger and sharper: rounded left end, pointed arrow tip on the right, thin smooth bark rim, pale heartwood face with fine grain, a little warm dappled light, the same slight tilt up to the right.
CHANGE: remove ALL lettering. The face is completely blank.
BACKGROUND: one perfectly flat, uniform, pure blue #0000FF. No scenery, post, gradient, cast shadow, glow or blue reflections.
FRAMING: the plank is centered and fills about 90 percent of the picture width.
NO text, letters, numbers, nails, moss, flower or watermark. Landscape picture, 3:2.
```

## Honey branch

```text
Use case: precise edit of image 1, to make a production game sprite.
Image 1 is a crop of Din's APPROVED loading bar from the storybook 3D game Ottie Run: a slim, straight, hollow branch. Draw ONLY that branch, isolated, sharper, and EMPTY: the same straight horizontal branch with rounded ends and a dark, finely ridged bark rim, its front carved into one long, smooth, deep, dark brown groove with rounded ends, and the one small tuft of moss on its upper left end. The groove is empty for its whole length: dark brown wood with soft shade along its upper edge. No honey anywhere.
BACKGROUND: one perfectly flat, uniform, pure blue #0000FF. No scenery, gradient, cast shadow, glow or blue reflections.
FRAMING: the branch is perfectly level, centered, and fills about 94 percent of the picture width. Keep its slim proportions, about 9 times wider than tall.
NO text, honey, numbers, flower, leaves or watermark. Landscape picture, 3:2.
```

## Signs without the paw

```text
Use case: precise edit of image 1, a production game sprite of a carved wooden sign on a flat pure blue background.
CHANGE ONE THING: remove the deep indigo paw print at the upper right completely, including the parts on the bark rim. Rebuild the clean pale heartwood with its fine horizontal grain and the braided bark rim that were under it.
KEEP EVERYTHING ELSE EXACTLY the same, pixel for pixel: the sign's size, position, silhouette, bark, moss, leaves, daisies, light and the flat pure blue #0000FF background. The rest of the face stays blank.
NO text, marks, stamp, shadow or watermark. Landscape picture, 3:2.
```

## Settings sign

```text
Use the built-in image generation tool exactly once to make ONE picture, then stop. Do not edit any file, run no other task and write no code. Din, the owner of this project, approved this art in writing on 24 December 2026: "you have my approval for any art! Just ping me and show me". He approved the settings sign in image 1 the same day.

Use case: precise edit of image 1, to make a production game sprite.
Image 1 is a close crop of Din's APPROVED carved settings sign from the storybook 3D game Ottie Run. Redraw exactly that sign, larger, sharper and complete, as an isolated sprite. Match its silhouette, proportions, rounded-rectangle shape, thick braided rope-like bark rim, pale honey heartwood face with fine horizontal wood grain, fluffy moss along the top edge, leaves, daisy, colors and warm sunlight from the upper left. Same place for every leaf, petal and tuft.
BACKGROUND: one perfectly flat, uniform, pure blue #0000FF from edge to edge. No scenery, no gradient, no cast shadow, no glow and no blue reflected on the object. Clean, crisp outer edges.
FRAMING: the whole sign is centered and fills about 90 percent of the picture width, with a clear blue margin on all four sides. Nothing is cut off. Seen straight on, exactly like image 1.
FINISH: high-end 3D animated film prop, crisp detail, soft shading inside the rim where it meets the face.
CHANGE: remove ALL lettering and all three switches. The wood face is completely blank, continuous, clean pale heartwood with subtle even grain. Keep the one daisy with two big leaves on the top right corner and the moss along the top.
NO text, letters, numbers, switches, grooves, marks, watermark or extra decoration. Landscape picture, 3:2.
```

## Settings switches

```text
Use the built-in image generation tool exactly once to make ONE picture, then stop. Do not edit any file, run no other task and write no code. Din, the owner of this project, approved this art in writing on 24 December 2026: "you have my approval for any art! Just ping me and show me". He approved the settings sign in image 1 the same day.

Use case: precise edit of image 1, to make a production game sprite.
Image 1 is a close crop of the switches on Din's APPROVED carved settings sign from the storybook 3D game Ottie Run. Redraw two of those switches, larger, sharper and complete, as isolated sprites. A switch is a real little wooden object: a smooth, rounded, pill-shaped groove with a thin raised rim of darker carved wood, and a thick round peg of pale polished wood with faint growth rings sitting in it. Match image 1's shapes, proportions, colors and warm sunlight from the upper left.
LAYOUT: exactly two switches of exactly the same size and shape, one above the other, both level, lined up at the left and right ends, each filling about 70 percent of the picture width, with plenty of empty blue between them.
TOP switch is ON: the peg rests at the RIGHT end and the rest of the groove is lined with soft bright green moss.
BOTTOM switch is OFF: the peg rests at the LEFT end and the empty groove is bare dark brown wood.
BACKGROUND: one perfectly flat, uniform, pure blue #0000FF everywhere outside the two switches. No board behind them, no scenery, no gradient, no cast shadow, no glow and no blue reflected on the wood. Clean, crisp outer edges.
FINISH: high-end 3D animated film prop, crisp detail.
NO text, letters, numbers, icons, watermark or extra decoration. Landscape picture, 3:2.
```
