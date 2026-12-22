# Grove | Live in the iPhone simulator

Built overnight on 22 December 2026 after Din asked to see the grove live and compare it with *Subway Surfers*. It extends the Metal [test app](../../Art/PhoneTest/project.yml) used for Ottie. It is not the game, and Unity still starts in Phase 3.

**Simulator only.** Nothing was installed on Din's iPhone, so real speed, heat and memory are unknown.

![Three stops, Blender film beside the live app](../../Art/Review/Grove-Phone/Film-and-live.png)

[Watch the eight-second run](../../Art/Review/Grove-Phone/Live.mp4), or see [all five stops](../../Art/Review/Grove-Phone/Live.png) and the [full iPhone 17 Pro screen](../../Art/Review/Grove-Phone/Screen.png).

## How it works

- **Light.** Blender works out the film light once and stores it in the scenery. The app only adds what moves: Ottie, his shadow, dust at each step, a light breeze, sunbeams, drifting specks, haze and a soft glow.
- **Leaves.** Every kind of leaf is redrawn with fewer triangles and gets simpler with distance. The moss on the arches keeps its film leaf shape because it passes close to the camera.
- **Trail.** One light map holds the shade. Ottie's shadow takes away only the sunlight, so it fades out in the tunnel.

## Match with the film

Average color out of 255, leaving out the area around Ottie, who stands in the film and runs here:

| Stop | Film | Live |
| --- | --- | --- |
| Strawberry Glade | 156, 148, 81 | 156, 145, 81 |
| Approach | 140, 144, 69 | 143, 145, 70 |
| First arch | 114, 111, 51 | 117, 116, 54 |
| Root Cathedral | 94, 99, 57 | 97, 104, 61 |
| Daylight | 124, 119, 64 | 125, 120, 66 |

What still looks simpler than the film: crown leaves close to the camera have straight edges, the spots on the nearest mushroom have visible corners, and the moss between leaves is smoother.

## Against Subway Surfers

This compares our run with the store screenshots described in the [reference study](../RESEARCH.md#subway-surfers-today). It is a judgment by eye. Neither game was run side by side with ours.

| | Verdict |
| --- | --- |
| Light and shade | Ours is richer. Sun through leaves, soft shade and a real change of mood in the tunnel. |
| Scenery detail | Ours is richer than both games. |
| Character close up | Ottie's fur is finer than anything in the screenshots. |
| Reading hazards at speed | Theirs is stronger. Flat, bright obstacles on calm ground read faster than wood and moss in a forest. Ours pass the [contrast tests](phase-2.md#verification-for-2f), but only play will settle it. |
| Action and effects | Theirs is well ahead. They have coins, trails, sparks and reactions. We have a run cycle, dust and drifting light. |
| Proven on phones | Theirs ships on many phones. Ours has only run in a simulator. |

As a still picture, the grove holds up against *City* and looks richer than the original game. As a game on a phone, that is not shown yet.

## Checks

- The live app played its loop for 14 seconds at about 60 fps on the Mac. That says nothing about an iPhone.
- In the 480 saved frames, the only sharp changes are the lane changes.
- All 30 approved Ottie views are identical to the earlier build, pixel for pixel.

## Risks before Unity

- **Triangles.** The grove holds 3.0 million and draws up to 2.7 million in one frame, with 4x antialiasing. Many are tiny. Unity reports that tiny triangles were the main GPU cost in *City*. Expect to cut this, starting with the far trees and hills.
- **Size.** The scenery data is 159 MB before compression.
- **Fixed light.** Each section is lit in its place. Sections that will be shuffled need light that still matches at the joins.

**Next measurement.** Run this app on the iPhone for five minutes, as was done for [Ottie's coat](ottie-phone.md#cost). That gives real numbers before Phase 6 depends on them.

## Reproduce

The bake takes about 12 minutes on Din's Mac. `pack` alone takes 15 seconds.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
"$B" --factory-startup -b Art/World/Grove.blend --python-exit-code 1 -P Art/Tools/export_grove_phone.py -- meshes bake pack
cd Art/PhoneTest
xcodegen
xcodebuild -project OttiePhone.xcodeproj -scheme OttiePhone -configuration Release -destination 'generic/platform=iOS Simulator' -derivedDataPath ../../.work/phone/sim-grove build
xcrun simctl install booted ../../.work/phone/sim-grove/Build/Products/Release-iphonesimulator/OttiePhone.app
xcrun simctl launch booted com.dind.ottiephonetest clean
```

Ottie's own meshes come from the [Ottie exporter](ottie-film-rig.md#reproduce). Launch with `clean grove filmed` to save the five stops and the full run in the app's `Documents/grove` folder. Then pass a copy of that folder to the review script:

```sh
"$B" --factory-startup -b --python-exit-code 1 -P Art/Tools/review_grove_phone.py -- .work/phone/run-final
```
