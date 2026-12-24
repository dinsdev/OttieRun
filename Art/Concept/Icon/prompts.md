# App icon concept prompts

Din asked for the app icon, the splash and then `DESIGN.md`, to finish the whole design before building. Codex CLI 0.177.1 made three icon ideas with its built-in imagegen tool on 24 December 2026. Each is a first picture. New generations will vary.

| Picture | Idea |
| --- | --- |
| [The grin](01-the-grin.png) | Ottie's face alone, laughing |
| [Right behind you](02-right-behind-you.png) | Luna leaps at Ottie from behind |
| [In the glasses](03-in-the-glasses.png) | Ottie up close, with Luna reflected in one lens |

[The test sheet](00-at-real-size.png) shows each one large, on a home screen among made-up apps, and at four shrinking sizes. The corner shape is a close copy of Apple's, not the real mask.

These are flat pictures for choosing a direction. The one Din picks still needs separate background and character layers, then dark and tinted versions. See Apple's pages on [app icons](https://developer.apple.com/design/human-interface-guidelines/app-icons) and [icon variants](https://developer.apple.com/documentation/xcode/configuring-your-app-icon).

## Shared setup

Attach [Ottie's portrait](../../Review/Ottie-Film/Portrait.png), the frame at 2 seconds of [Luna's film](../../Review/Luna/Luna.mp4) and the [approved loading screen](../Loading/08-chase-honey.png), in that order. Combine this with one idea, separated by a blank line.

```text
Use case: app icon. Create ONE original iPhone app icon for Ottie Run, a storybook 3D endless runner about an otter chased by a young panther.
REFERENCES: Image 1 shows Ottie the otter from the front. Match him exactly: warm reddish-brown coat, swept tuft, cream muzzle, brown nose, two small front teeth, amber-brown eyes and thick round black glasses. Image 2 shows Luna the panther. Match her exactly: deep indigo coat, lavender-lined ears, amber eyes and a sly smile. Image 3 shows the approved loading artwork: match its rendering quality, light and joyful expression. Use none of the references' text, interface, progress bar or layout.
FORMAT: a perfectly square, full-bleed 1:1 picture. The artwork runs to all four edges and corners. Do NOT draw rounded corners, a frame, a border, a phone or a mockup. Keep faces and key shapes inside the central 80 percent, because the corners are cut off later.
READABILITY: it must be recognized in a split second at the size of a fingernail. One huge, simple subject, a bold silhouette, strong light and dark separation from the background, and very few details. The background is simple and smooth: soft, blurred forest shapes in one color family, with no small leaves, flowers or objects.
FINISH: premium 3D character render, crisp eyes with clear highlights, warm sunlight from the upper left, a gentle warm rim light, rich clean color.
NO text, letters, numbers, logo, badge, coins, stars, glow, sparkles or watermark.
```

## The grin

```text
THE IDEA: THE GRIN.
Ottie's face fills the icon, slightly turned and tilted, bursting with joy: a huge open-mouthed smile with his two little teeth, round glasses very large, eyes wide and looking right at us, his tuft blown back by speed. Just his head and a hint of shoulder. Background: bright, fresh leaf green fading to sunny yellow-green behind his head.
```

## Right behind you

```text
THE IDEA: RIGHT BEHIND YOU.
Two faces, one simple stack. Ottie is large in the lower front, grinning nervously with wide eyes glancing up and back through his round glasses. Right behind and above him Luna's face looms, a bit smaller, with a playful sly smile, amber eyes looking down at him, and one big soft paw reaching over toward his tuft. Warm brown against deep indigo makes two bold, clearly separate shapes. Background: simple, sunny golden green.
```

## In the glasses

```text
THE IDEA: IN THE GLASSES.
A very tight close-up of Ottie's face, seen straight on: his two huge round black glasses span nearly the whole icon, with his nose and two little teeth just below, in a surprised, delighted smile. His left lens, on the right side of the picture, shows his wide amber-brown eye. The other lens carries a clear, bold, simple reflection of Luna's indigo face with bright amber eyes and a sly smile, sneaking up on him. The reflection fills that lens and reads as one simple shape. Background: just his warm fur, with a sliver of fresh green at the top corners.
```

## The grin in every iPhone style

Din picked the grin because "It's simple enough but beautiful", then asked how it looks in dark mode and Liquid Glass. [Every style on one sheet](06-all-styles.png) shows the answer. [Ottie.icon](Ottie.icon/icon.json) is a real Icon Composer file. Open the `Ottie.icon` folder in Icon Composer to change it.

- **Layers.** Apple's Vision framework cut Ottie from the picture. The green edge was cleaned off his fur. The forest behind him is rebuilt as a soft layer of its own.
- **Dark.** The same forest at night, in Luna's indigo. Ottie is a little dimmer and cooler.
- **Clear and tinted.** A high contrast grey Ottie with no forest, so the system can color him or let the wallpaper through.
- **Tried and dropped.** Glass on his lenses greyed out his pupils. Luna's amber eyes in the dark corner became two specks at home screen size.

The large pictures come from Icon Composer 27 on Xcode 27, where clear icons sit on plain grey and the tint is a sample. The small ones are from the home screen of an iPhone 18 Pro Max simulator on iOS 27, using a throwaway app. To render one style again from the repository root:

```sh
"/Applications/Xcode.app/Contents/Applications/Icon Composer.app/Contents/Executables/ictool" Art/Concept/Icon/Ottie.icon --export-image --output-file /tmp/dark.png --platform iOS --rendition Dark --width 1024 --height 1024 --scale 1
```
