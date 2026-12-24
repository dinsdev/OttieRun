# Opening screen concept prompts

Din asked for Codex to picture three opening screens in the style of the [approved carved sign](../HUD/04-carved-grove-small.png), after [research on *Subway Surfers*](../../../docs/RESEARCH.md#how-subway-surfers-opens). Codex CLI 0.177.1 made them with its built-in imagegen tool on 24 December 2026. The three ideas are first pictures, unedited. New generations will vary.

These are pictures for choosing a direction, not finished art. Codex repainted the trees behind the title. The 240 m best is a sample number.

## Source frame

[00-frame.png](00-frame.png) is the opening from the [Phase 6 film](../../Review/Final/Game.mp4) at 3.37 seconds. The old title panel and button are patched over. The top third is a mirrored copy of the leaves below it, so it does not show the real trees.

## Shared setup

Attach the source frame, then the approved sign. Combine this with one idea, separated by a blank line.

```text
Use case: ui-mockup, as an edit of image 1.
Image 1 is the edit target: one real iPhone frame from the opening screen of Ottie Run, a storybook 3D endless runner. Its old interface has been removed. Image 2 shows the approved in-game HUD and is a STYLE REFERENCE ONLY: copy its carved wood material, bark rim, pale heartwood face, moss, white daisy, green vines and fat, rounded, dark burnt-brown carved lettering. Do not copy its layout, text or characters.
Design a finished, App Store quality opening screen on top of image 1.

KEEP UNCHANGED: the portrait 2:3 picture, its plain background, the rounded phone screen with its size and position, and the black Dynamic Island. Keep Ottie the otter with his thick round black glasses and toothy grin, Luna the dark indigo panther crouching behind him, the path, the lighting and the camera exactly as they are. Ottie's face and Luna's face stay fully visible. One repair is needed: the top third of the scene is a mirrored patch, so repaint it as natural tall tree trunks, deep green leaves, a red toadstool at the left edge and soft blue daylight between the trees.

ADD ONLY THESE THREE THINGS, spelled exactly, with no other words, numbers, buttons or icons:
1. The title "Ottie Run", the dominant element, in the upper part of the screen, entirely below the Dynamic Island and entirely above Ottie's head.
2. A small, quiet "Best 240 m".
3. One large main button near the bottom, on the open path below Ottie's feet, reading "Tap to run". It is a wide, plump toadstool-cap shape in rich red, softly rounded like a pill with a gently domed top, with a few cream spots only near its ends, a thin cream lower rim, and big, clean cream lettering in the same fat rounded style. It is about 70 percent of the screen width, clearly tappable, with a clear margin above the bottom of the screen.

QUALITY: the polish of a top-charting mobile game made by a studio with a superb art director. Crisp edges, precise spacing, lighting that matches the warm sun in the scene, and one confident idea. Ottie remains the star.
AVOID: coins, gems, stars, currency, shops, settings, extra buttons, tab bars, badges, emoji, watermark, captions, a second Luna, neon glow, glossy stock UI, clutter, thin text.
```

## [Hanging sign](01-hanging-sign.png)

```text
IDEA: THE HANGING SIGN.
The title is a large version of the approved HUD sign. A wide pale heartwood board with a chunky bark rim hangs from the top of the screen on two vines, one on each side of the Dynamic Island and clear of it. "Ottie Run" is carved into it on two centered lines, "Ottie" larger and "Run" beneath it, in fat, rounded, dark burnt-brown letters. The board is about 75 percent of the screen width. One moss tuft with a white daisy sits on its upper left corner. A small wooden tag carved with "Best 240 m" hangs beneath it on two tiny vine loops, just as in image 2.
```

## [Trail sign](02-trail-sign.png)

```text
IDEA: THE TRAIL SIGN.
The title is a real object standing in the forest, not an overlay. A rustic wooden trailhead sign is planted in the grassy bank BEHIND Ottie and Luna. Two sturdy bark-covered posts rise out of the leaves, and a broad plank of pale heartwood with a bark rim is fixed across them, high above Ottie's head. It is turned a few degrees in perspective to match the camera, with real depth, dappled leaf shadows across its face, moss along its top edge, and a little ivy and one daisy at the foot of a post. "Ottie Run" is carved deep into the plank in fat, rounded, dark burnt-brown letters on two lines. A small arrow-shaped plank nailed to one post beneath it is carved with "Best 240 m". The posts pass behind Ottie and Luna and never cross in front of them. No vines from the top of the screen.
```

### [Plain "Tap to run"](04-trail-sign-tap.png)

Din picked the trail sign and asked for plain white letters that flash slowly and subtly in place of the button. Attach the [trail sign](02-trail-sign.png). Codex removed the button with this prompt.

```text
Edit the attached iPhone opening screen. Remove the red toadstool button completely, with its lettering, spots and shadow. Repaint that area as the same empty, sunlit honey-colored dirt path, with gentle natural shade: soft, broad leaf shadows from trees out of view fall across the lower quarter of the path, so it is a little deeper and calmer in tone than the path beside Ottie. Add nothing else. No text, button or object in that area.
Keep everything else exactly as it is: the portrait picture, plain background, rounded phone screen, black Dynamic Island, the wooden "Ottie Run" trail sign, the "Best 240 m" arrow plank, Ottie, Luna, the forest, the lighting and the camera.
```

The words are real type, added afterwards with Pillow. They are Lilita One in white, about 25 points high on a 402 point wide iPhone and just over a quarter of the screen width, with a barely visible brown shadow (74, 38, 14). The [preview](04-trail-sign-tap.mp4) fades them smoothly from 90 percent to 54 percent and back every 3.5 seconds. Din chose the font from [this sheet](05-tap-fonts.png), then asked twice for it smaller and more subtle. All four fonts on it are under the SIL Open Font License. Commit `cf15fb5` holds the first version in National Park Bold and `d1dc099` the larger Lilita One.

## [Big carved letters](03-carved-letters.png)

```text
IDEA: BIG CARVED LETTERS.
There is NO board behind the title. The letters themselves are the logo: "Ottie" on the first line, filling about 85 percent of the screen width, and "Run" beneath it, leaning forward as if moving. Each letter is a huge, chunky, hand-carved 3D block of pale creamy heartwood with softly rounded corners, a thick dark bark edge around its sides, and a deep bark-brown drop edge that separates it cleanly from the leaves behind. The letters are slightly uneven in height and tilt, and overlap a little like toy blocks. Soft moss drapes over the tops of two or three letters, and one white daisy grows on the "R". Two short vines hold the word up from the top of the screen, clear of the Dynamic Island. "Best 240 m" sits just below on one tiny pale wooden tag. The silhouette of the whole logo must read instantly, even at app store thumbnail size.
```
