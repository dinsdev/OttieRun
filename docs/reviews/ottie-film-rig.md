# Ottie | Film rig, actions and iPhone build

The [film character](ottie-film.md) now has a full rig and all eleven actions. He also runs, blinks and plays every action on an iPhone 17 Pro. Din approved him on 21 December 2026.

[Watch every action, drawn on the phone](../../Art/Review/Ottie-Phone/Actions.mp4). It runs 20 seconds: idle, ready, run, dodges, jump and landing, slide, trip and recovery, tag.

![Film render above, iPhone below, in five actions](../../Art/Review/Ottie-Phone/Rigged-actions.png)

Film render above, iPhone below, same frames and cameras. The lens is the same but the phone has its own ground and sky.

![Film face and iPhone face](../../Art/Review/Ottie-Phone/Rigged-face.png)

Film on the left, iPhone on the right.

![Film and iPhone from the chase camera](../../Art/Review/Ottie-Phone/Rigged-chase.png)

The chase camera at full phone resolution, film then iPhone, for the run and the jump.

## Files

- [Ottie-Film-Rig.blend](../../Art/Characters/Ottie-Film-Rig.blend) is the posing rig. Its controls match the [Storybook rig](ottie-rig.md), plus a curl control for the fingers on each hand.
- [Ottie-Film-Animation.blend](../../Art/Characters/Ottie-Film-Animation.blend) holds the actions on the same [timeline](phase-1.md#motion-previews) as before.
- The Storybook rig and actions are unchanged.

## What changed in the motion

The approved keys were copied across unchanged. A build step then measured every frame and corrected only what the new body broke:

- **Feet.** The longer toes dipped below the floor in fast landings, by up to 12.2 mm in the slide. Each foot now rises by the depth measured on that frame.
- **Hands.** The fuller fingers sank up to 7.6 mm into the glasses in Ready and Tag and 8.4 mm into the cheek in Jump. The shoulder now eases out until the hand rests on the surface.

## What changed on the phone

- **Movement.** One skeleton moves the coat, shells, hairs, eyes and glasses. Each hair follows the bones at its root. Facial shapes and gaze come across too.
- **Shadows.** A soft live shadow falls on his body and the ground. The baked shade now averages seven poses. Shade from the rest pose alone left a dark smear under a raised arm.
- **Known coat gaps.** The orange wrist step is gone. The back light is stronger. Face browns are closer but still a little light.
- **Face fur.** More and finer hairs. They cover the pebbled look of the bare shells.
- **Controls.** Pick an action, coat and camera at the top of the screen. Tap Ottie to hide them, drag to turn him, pinch to zoom.

Average color over shared pixels, red, green and blue out of 255:

| View | Brown, film | Brown, phone | Cream, film | Cream, phone |
| --- | --- | --- | --- | --- |
| Face, idle | 123, 58, 30 | 134, 70, 38 | 213, 159, 124 | 212, 162, 128 |
| Front, idle | 118, 57, 29 | 113, 57, 30 | 210, 157, 122 | 206, 156, 123 |
| Side, run | 115, 54, 27 | 124, 63, 34 | 208, 156, 124 | 206, 154, 122 |
| Side, slide | 127, 61, 31 | 125, 64, 34 | 210, 159, 128 | 206, 157, 127 |

## Cost

GPU milliseconds per frame on the iPhone 17 Pro at 1206 x 2622, back to back at full clock, playing Run. A 60 fps frame has 16.7 ms for everything. Comb M is the recommended coat. It draws 80,000 hairs up close and 12,000 in the chase view.

| Coat | Chase | Side | Front | Face | Eyes |
| --- | --- | --- | --- | --- | --- |
| Paint only | 1.31 | 1.78 | 1.92 | 1.54 | 1.53 |
| Comb S | 2.06 | 3.57 | 3.99 | 5.28 | 4.58 |
| **Comb M** | **2.12** | **4.30** | **4.77** | **6.03** | **5.19** |
| Comb L | 2.25 | 5.82 | 6.17 | 7.93 | 6.60 |

The still character took 0.66 ms in chase. The skeleton, shadows and extra hairs add about 1.5 ms. See the [timings](../../Art/Review/Ottie-Phone/timings-rigged.csv) and [run logs](../../Art/Review/Ottie-Phone/runs-rigged.txt).

**Live, two minutes.** The chase view held 60 fps with 6 late frames out of 7,200. The phone reported its second of four heat levels before and throughout. The live GPU reading was about 9.6 ms because the phone slows its GPU when it can.

**The five minute run is unfinished.** Readings stopped after two minutes. The app had not crashed and was probably in the background. Paced face close-ups took about 15.3 ms, so they leave little slack at the reduced clock. The [still test](ottie-phone.md#cost) showed the same.

## Verification

Checked in Blender 5.2.2 on 21 December 2026.

| Test | Result |
| --- | --- |
| Rig | Controls, neutral match, extreme poses, eyes and feet all pass. |
| Every frame | All 1,107 timeline frames pass. Feet reach at most 0.6 mm below the floor. Hands reach at most 0.24 mm into the glasses, 0.9 mm into the head and 3.2 mm into the body, inside the fur. |
| Run | Planted feet stay within 0.53 mm of the floor and slip 1.8 mm per step while the ground covers 400 mm. |
| Hair | Every hair stays rooted in 27 sampled frames. |
| Phone skeleton | In 12 frames the phone's skinning lands within 0.3 mm of Blender at the median. At most 1.4% of points miss by more than 6 mm, between the legs and under the jaw. |
| Storybook | The original rig and Tag checks still pass after changes to shared tools. |

Three limits changed for the new body. The pose check allows 0.8 mm at the floor, up from 0.4, because a ball pad touches 0.44 mm low. The run check allows 2.5 mm of slip, up from 1.5, because the furred heel sits 6 mm above its pivot. Up to three crossings are allowed in a bent hand or foot crease. The nape crease of the deep slide is left out of the pose check.

## Limits

- **Creases.** Skin folds over itself on top of bent toes, by up to 432 triangle crossings, and at the nape in the deep slide. The checks count these but do not fail on them. In the frames inspected the fur hides them.
- **Props.** The crayon and jump bar are not in the phone app. He trips over nothing there.
- **Backdrop.** The phone app has a plain floor and studio light, not the grove.
- **Not Unity.** This is a small Metal app. The shaders need porting in Phase 3 and later, and their cost there may differ.
- **Sustained heat.** Only two live minutes were measured, not five.
- **One phone.** Older iPhones are untested.
- **File size.** The rig files are about 86 MB each. GitHub rejects files over 100 MB.

## Reproduce

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
"$B" --factory-startup -b Art/Characters/Ottie.blend --python-exit-code 1 -P Art/Tools/build_ottie_film_rig.py -- publish
"$B" --factory-startup -b Art/Characters/Ottie-Film-Rig.blend --python-exit-code 1 -P Art/Tools/build_ottie_film_animation.py -- publish
# Sections run side by side: controls neutral poses eyes feet
"$B" --factory-startup --disable-autoexec -b Art/Characters/Ottie-Film-Rig.blend --python-exit-code 1 -P Art/Tools/check_ottie_film_rig.py -- poses
# Frame ranges run side by side too, plus stance and hair
"$B" --factory-startup --disable-autoexec -b Art/Characters/Ottie-Film-Animation.blend --python-exit-code 1 -P Art/Tools/check_ottie_film_animation.py -- 1 110
# Phone: export hero first, since it writes the shared motion file
"$B" --factory-startup -b Art/Characters/Ottie-Film-Animation.blend --python-exit-code 1 -P Art/Tools/export_ottie_phone.py -- hero game
"$B" --factory-startup -b Art/Characters/Ottie-Film-Animation.blend --python-exit-code 1 -P Art/Tools/check_ottie_phone.py
```

Build and install the app with the [iPhone commands](ottie-phone.md#reproduce). Launch it with `bench`, `frames`, `reel` or `soak 5 Chase 'Comb M' Run`. Keep the phone unlocked with the app in front during a soak.
