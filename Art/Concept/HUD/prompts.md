# HUD concept prompts

Din asked for Codex to generate three directions for the in-game HUD in [Phase 7](../../../docs/PHASES.md#phase-7). Codex CLI 0.177.1 made them with its built-in imagegen tool on 24 December 2026. New generations will vary.

These are pictures for choosing a direction, not finished art. Codex repainted the forest slightly. The distances and the 240 m best are sample numbers.

## Source frames

[00-frames.png](00-frames.png) holds two frames from the [Phase 6 film](../../Review/Final/Game.mp4), at 18.55 and 10.55 seconds. The old HUD is patched over with nearby leaves and bark. The black shapes mark the Dynamic Island.

## Shared setup

Attach the source frames. Combine this with one direction, separated by a blank line.

```text
Use case: ui-mockup, as an edit of the attached image.
The attached square board shows two real iPhone gameplay frames from Ottie Run, a storybook 3D endless runner. LEFT is a calm moment in full sun. RIGHT is a tense moment under dark roots, with Luna the panther closing in at the bottom. The game's old interface has been removed. Design a finished, App Store quality in-game HUD on top of these exact frames.

KEEP UNCHANGED: the square board, its plain background, the two rounded phone screens with their size and position, and the black Dynamic Island in each. Keep the game world, the camera, the lighting, Ottie the otter, Luna, every obstacle, and every pose, exactly as they are. Quietly repair any smudged leaves or bark in the top corners.

ADD ONLY THIS HUD. Spell everything exactly. No other words, numbers or icons anywhere.
LEFT: the live distance "107 m", a small "Best 240 m", and one pause button with two bars at the top right.
RIGHT: the live distance "43 m", a small "Best 240 m", and the same pause button in the same place. The HUD also reacts to Luna, as described in the direction.

LAYOUT RULES: all HUD elements sit in the top quarter of each screen and entirely BELOW the Dynamic Island, with a clear gap under it and clear margins from the screen edges. The lower three quarters stay completely empty of interface. The distance is the largest element and reads in a split second. Its numerals are bold and hold strong contrast against bright sky, busy leaves and dark roots. The pause button is comfortably thumb sized, about one eighth of the screen width. Both screens use one identical design system and layout.

QUALITY: the polish of a top-charting mobile game made by a studio with a superb art director. Crisp edges, precise spacing and one confident idea. It must be buildable as flat game sprites plus a font.
AVOID: coins, gems, lives, hearts, stars, levels, score multipliers, power-ups, extra buttons, badges, emoji, watermark, captions, labels outside the phones, neon glow, purple gradients, generic glossy stock UI, thin text.
```

## [Carved from the grove](01-carved-grove.png)

```text
DESIGN DIRECTION: CARVED FROM THE GROVE.
The HUD is made of the forest itself, as chunky, hand-sculpted 3D props lit by the same warm sun and matching the obstacles in the frames: dark ridged bark, pale creamy heartwood and fresh moss.
At the upper left, a compact trail sign hangs on two short vines that run up out of the top of the screen, clear of the Dynamic Island. It has a smooth pale heartwood face, a chunky dark bark rim and a small tuft of moss with one tiny white daisy on one corner. The distance is carved into it in fat, rounded, dark burnt-brown letters with a soft bevel. A much smaller wooden tag hangs from its lower edge on two tiny vine loops, carved with "Best 240 m".
The pause button is a round cut log slice with a bark rim, faint growth rings and two dark carved bars.
LUNA'S REACTION, RIGHT SCREEN ONLY: two dark indigo panther ears with lavender linings and the top of her furry head peek up from behind the top edge of the hanging sign, with two dark paws hooked over it. The sign tilts a few degrees under her weight. She covers none of the text.
Restraint: smooth, clean reading surfaces. Not a cluttered fantasy wood kit.
```

This is the first picture, unedited. It has two flaws to fix if Din picks it. The tag hangs to about a third of the way down the screen, below the top quarter the setup asks for. In the sunny frame the right vine runs up behind the Dynamic Island. One edit moved the sign up but also shrank the pause button and moved it beside the sign, so it was not kept.

### [Smaller sign](04-carved-grove-small.png)

Din picked the carved sign and asked for it smaller, especially the pause button. Attach the [first sign](01-carved-grove.png). A second version with a larger pause button was not kept.

```text
Edit the attached board of two iPhone game screens. Change ONLY the wooden HUD pieces. The hanging sign and especially the pause button are far too big: shrink the whole sign group by about one third and the pause button by almost half.
RESULT IN BOTH SCREENS, identical layout:
- SIGN, upper left: the main sign is about 38 percent of the screen width. Its left edge has a small clear margin from the left screen edge. Its top edge sits just below the level of the Dynamic Island's lower edge. The distance is still the largest and boldest thing in the HUD. The small "Best 240 m" tag hangs close beneath it. The lowest point of the tag ends above 22 percent of the screen height.
- VINES: two thin vines run from the top edge of the screen down to the sign, both in the space to the LEFT of the Dynamic Island. Neither touches or passes behind the Dynamic Island.
- PAUSE BUTTON, upper right corner: a small, quiet, secondary control. A plain round cut log slice only 12 percent of the screen width across, much smaller than the sign. It sits at the far RIGHT, with the same margin from the right screen edge as the sign has from the left. Its center is level with the center of the main sign. Thin bark rim, smooth pale face, two dark bars, no moss, no flower. A wide empty stretch of scenery separates it from the sign.
- Right screen only: Luna's dark ears, head top and two paws peek over the top of the sign, scaled down with it, entirely below and clear of the Dynamic Island. The sign tilts slightly under her weight. The pause button stays level.
Keep the same carved design, moss, daisy and lettering, and the exact words: left screen "107 m" and "Best 240 m", right screen "43 m" and "Best 240 m". No other words or icons. Keep both phones, the board, the Dynamic Islands, forest, characters and obstacles exactly as they are. Repaint any uncovered background as natural sky, leaves and roots.
```

## [Big toy letters](02-toy-letters.png)

```text
DESIGN DIRECTION: BIG TOY LETTERS.
Pure arcade joy. There is NO panel, card, pill or sign behind any text. The lettering itself is the HUD: huge, bouncy, custom, chunky display numerals like molded vinyl toys, with a thick deep-navy outline, a solid extruded lower edge and one simple hard highlight. The numerals overlap a little, sit on a slightly uneven baseline and tilt upward. Flat, solid colors with crisp cel-like shading. No wood, moss, vines or texture.
At the upper left, directly on the scene, the number is very large, about a third of the screen width, in clean white with the navy outline, with a smaller sunflower-yellow "m" tucked tight beside it. "Best 240 m" sits small just below it in white with the same navy outline.
The pause button is a chunky sunflower-yellow rounded-square toy key with a thick darker amber lower edge and two navy bars.
LUNA'S REACTION, RIGHT SCREEN ONLY: the big number turns from white to strawberry red with a white inner outline, and leans further. A dark indigo cartoon panther paw with lavender toe beans reaches in from the left screen edge and swats the first numeral, knocking it slightly crooked. Every numeral stays fully readable.
Loud and playful, but tightly composed with only these few elements.
```

## [The chase line](03-chase-line.png)

```text
DESIGN DIRECTION: THE CHASE LINE.
A quiet, refined, premium HUD in the spirit of an award-winning Apple Arcade title. One idea carries it: a single slim trail line that shows the chase. Flat, matte, exact vector shapes. No 3D, bevels, gloss, wood or outlines around letters.
Colors: solid deep midnight indigo from Luna's fur for surfaces, warm cream for text, lavender from her ear lining as the small secondary color, and honey-amber from the sunlit path as the single bright accent. Lettering: a heavy, wide, softly rounded modern sans with generous counters and even numerals.
One solid midnight-indigo capsule spans the width below the Dynamic Island, from the left margin to a matching indigo circle at the right that holds two cream pause bars. The capsule and circle have the same height. Inside the capsule at the left is the large cream distance. To its right runs a slim rounded trail line, honey-amber for the part already run and dim lavender for the part ahead, ending at a tiny honey flag. "Best 240 m" sits in small cream text directly beneath the flag end of the line, inside the capsule. A flat round face token of Ottie, brown with cream cheeks and thick black round glasses, rides on the line at his progress towards the flag: a little under halfway on the left screen, about one fifth of the way on the right screen.
LUNA'S REACTION: on the LEFT screen Luna does not appear in the HUD at all. On the RIGHT screen a flat round face token of Luna, indigo with lavender ears and amber eyes and a thin lavender rim, sits on the line immediately behind Ottie's token, almost touching it, and the capsule gains one thin solid honey-amber border.
Calm, spacious and exact. Only this one capsule and one circle on each screen.
```

One edit followed. The earlier picture was not kept.

```text
Edit the attached board of two iPhone game screens. Change ONLY the dark HUD bar at the top. Keep everything else exactly as it is: board, phones, Dynamic Islands, forest, characters and obstacles.
1. RIGHT SCREEN: swap the order of the two round face tokens on the trail line. The line runs left to right toward the flag, so Luna the dark panther must be on the LEFT, at the start of the line, and Ottie the brown otter with round glasses must be on the RIGHT, just ahead of her and nearer the flag. She is chasing him. The two tokens sit close but do not overlap. The honey-amber part of the line ends at Ottie. The lavender part runs from Ottie to the flag.
2. BOTH SCREENS: leave a clear gap between the capsule and the round pause button, and make the pause circle the same height as the capsule. Shorten the capsule slightly to make room. Keep equal margins at the left and right screen edges.
Keep the same flat matte style, colors, lettering and the exact words: left screen "107 m" and "Best 240 m", right screen "43 m" and "Best 240 m". The left screen shows only Ottie's token, with no Luna. The right screen keeps its thin honey-amber border.
```
