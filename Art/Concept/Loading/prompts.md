# Loading screen concept prompts

Din asked for three loading screen pictures made with Codex, "something beautiful while everything in the background loads and warms up for the player". Codex CLI 0.177.1 made them with its built-in imagegen tool on 24 December 2026. Each is a first picture, unedited. New generations will vary.

| Picture | Mood |
| --- | --- |
| [First light](01-first-light.png) | Calm. Ottie and Luna look down the trail at sunrise |
| [Nap before the run](02-nap.png) | Cozy. The two rivals sleep under a toadstool before dawn |
| [The chase](03-chase.png) | Energy. Ottie sprints at the player with Luna in midair |

[All three on a phone](00-on-a-phone.png) adds the word "Loading" as real type in Lilita One, the same font and strength as the approved [opening screen](../Opening/04-trail-sign-tap.png). The chase loses a little off each side to fit.

These are pictures for choosing a direction. They are 852 to 898 pixels wide and Din's iPhone is 1206, so the chosen one needs a sharper final version.

## Shared setup

Attach [Ottie's actions](../../Review/Ottie-Film/Actions.png), the frame at 2 seconds of [Luna's film](../../Review/Luna/Luna.mp4) and the [approved opening screen](../Opening/04-trail-sign-tap.png), in that order. Combine this with one scene, separated by a blank line.

```text
Use case: stylized-concept. Create ONE new full-bleed portrait illustration: the loading screen artwork for Ottie Run, a storybook 3D endless runner on iPhone.
REFERENCES: Image 1 shows Ottie the otter in several poses. Match him exactly: warm brown coat, swept tuft, cream muzzle and belly, two small front teeth, thick round black glasses with a strap, short legs, a thick tapered tail, no clothes. Image 2 shows Luna the young panther. Match her exactly: deep indigo coat, lavender-lined ears, amber eyes, big soft paws, a curled tail. Image 3 shows the game's world: match its sculpted storybook 3D style, honey-colored dirt path, red toadstools with cream spots, lush rounded leaves, white daisies, lavender bellflowers, spiral ferns and giant mossy roots. Use none of the references' signs, text, interface, phone frame or layout. Exactly one Ottie and one Luna.
FORMAT: a very tall, narrow portrait for a modern phone, 9:19.5 if possible, otherwise 2:3. Keep every important thing within the central 60 percent of the width, so the sides can be cropped. The artwork fills the whole canvas edge to edge.
SPACE FOR INTERFACE: keep the top 10 percent calm and free of faces. Keep the bottom 18 percent simple, darker and quiet, because small white words are added there later.
FINISH: a breathtaking frame from a high-end animated film. One clear focal point, strong depth from foreground to misty distance, masterful natural light, rich but controlled color, crisp characters, soft background.
NO text, letters, numbers, logo, signs, progress bar, buttons, icons, frame, border or watermark. No coins, gems, magic sparkles, neon glow or lens flare.
```

## First light

```text
SCENE: FIRST LIGHT.
A quiet, sweeping view at sunrise. From a high bank we look along the honey-colored trail as it winds away through the enormous grove, beneath one giant mossy root arch after another, into glowing golden mist where the sun is just coming up. Long soft beams reach between the trunks. Cool blue-green shade still fills the foreground, warming to peach and gold in the distance. Giant toadstools stand like towers, their rims lit. Ottie and Luna are very small on the trail in the middle distance, seen from behind, side by side, looking toward the light: his round head, glasses strap and thick tail, her ears and curled tail, both with a fine rim of sunlight. They make the forest feel huge. Dewy leaves and a few daisies in soft shadow frame the bottom. Mood: calm wonder, a deep breath before the run.
```

## Nap before the run

```text
SCENE: NAP BEFORE THE RUN.
A cozy, tender close scene in the blue hour just before dawn. Ottie sleeps curled on his side on a cushion of deep moss at the foot of one giant red toadstool, whose broad cap shelters him like a roof. His thick round glasses have slipped a little crooked down his nose, his eyes are closed, his mouth is a small contented smile with two little teeth, and his thick tail is wrapped around him like a blanket. Luna is curled up asleep right against his back, chin resting on his tail, eyes closed, one big soft paw draped over him. Rivals by day, best friends at night. A few small, soft amber fireflies drift nearby, and the first warm light of morning touches the toadstool rim from behind, while the forest beyond is hushed deep teal and indigo. Lavender bellflowers bend over them. The characters fill the middle of the picture, large and easy to read. Mood: warm, quiet and funny in a gentle way.
```

## The chase

```text
SCENE: THE CHASE.
Pure joy and speed. A low camera on the trail looks up as Ottie sprints straight toward us, mid-stride, one foot nearly in the lens, arms pumping, tuft blown back, glasses slightly bouncing, with a huge, delighted, toothy grin, glancing up and back over his shoulder. Close behind him Luna is caught at the top of a playful leap, front paws stretched wide, amber eyes bright, with a mischievous smile, never scary. She is above and behind him, so both faces are clearly visible. A giant mossy root arch frames them, bright midday sun bursts through the leaves behind, and dust and a few loose leaves and daisy petals fly up from the path with a gentle sense of motion at the edges. The trail stretches back between giant red toadstools. The lower part is honey-colored path in soft leaf shade. Mood: a movie poster that makes you want to run.
```

## Progress bars

Din picked the chase because it "gives the player a glimpse into what the game is", and asked for "a nice loading progress bar that matches the forest vibe". Codex painted three, each at 60 percent: [honey](04-bar-honey.png), [growing vine](05-bar-vine.png) and [carved wood](06-bar-carved.png). [All three on a phone](07-bars-on-a-phone.png) compares them.

Only the bars come from these runs. They are placed on the original chase picture, cropped to the iPhone's shape, so Ottie and Luna are unchanged. "Loading" is real type in Lilita One.

Attach the cropped chase picture, then the [approved carved sign](../HUD/04-carved-grove-small.png). Combine this with one bar, separated by a blank line.

```text
Use case: precise edit of image 1, adding ONE game progress bar.
Image 1 is the edit target: the finished loading screen artwork of Ottie Run. Image 2 shows the approved interface style and is a STYLE REFERENCE ONLY for its carved wood, bark rim, pale heartwood, moss and white daisy. Copy none of its text, layout or characters.
KEEP UNCHANGED: the canvas shape, Ottie, Luna, their faces and poses, the arch, toadstools, path, light, colors and camera, exactly as in image 1.
ADD: one slim horizontal progress bar, lying perfectly level and facing the viewer, centered left to right. It spans about 62 percent of the picture width and is only about 3 percent of the picture height. Its center is about 89 percent of the way down, on the quiet dark path below Ottie's foot. It is a small, beautifully crafted storybook 3D object, lit by the same warm sun, with one soft contact shadow. It shows 60 percent progress: the filled part on the left and the empty part on the right must be clearly different at a glance, even at thumbnail size.
Leave the path directly above the bar clear, because a small word is added there later.
NO text, letters, numbers, percent sign, icons, buttons, coins, gems, sparkles, neon, glassy shine, extra characters, phone frame or watermark.
```

```text
THE BAR: HOLLOW BRANCH AND HONEY.
A straight, slim branch with rounded ends and a dark bark rim, its front carved into a long smooth groove. The empty groove is deep, dark brown wood. The filled part is warm, opaque golden honey with a soft rounded leading edge. One tiny tuft of moss sits on the left end. Nothing else.
```

```text
THE BAR: GROWING VINE.
A straight, slim, bare dark branch with rounded ends. Progress is a lush green vine growing along it from the left: the filled part is fully wrapped in small, bright, fresh leaves and soft moss, and one small white daisy with a golden center opens at the leading tip. The remaining part on the right is plain, dark, bare wood. The leaves stay compact, so the bar keeps a clean, readable shape.
```

```text
THE BAR: CARVED WOOD AND LEAF GREEN.
A slim, rounded bar carved from the same wood as the sign in image 2: a neat bark rim around a recessed channel. The empty channel is pale, cream heartwood in soft shade. The filled part is a smooth, solid, painted leaf green with a rounded leading edge and a gentle matte highlight, like a glossy leaf. One small white daisy with two leaves is tucked on the left end. Clean, bold and simple.
```

## Honey in motion

Din picked the honey bar. The [moving preview](08-chase-honey.mp4) and [still](08-chase-honey.png) are made from the honey picture with a small script, not a new generation. The empty groove is rebuilt from the bare wood on its right side.

The honey starts as one drop, fills the branch in 2 seconds and keeps a rounded front that stretches a little while it moves fastest. The start and end are eased. The preview waits 0.4 seconds empty and 0.6 seconds full, then plays once more. Nothing else in the picture moves.
