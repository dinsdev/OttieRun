# Ottie | iPhone coat and eye test

**This page records the approved still coat.** The [moving version](ottie-film-rig.md) came later and replaces its timings and app controls.

Tested on Din's iPhone 17 Pro (A19 Pro, iOS 27.2.1) on 21 December 2026 at 1206 × 2622 with 4x antialiasing. The [film character](ottie-film.md) is affordable on this phone. A second coat, made after Din asked for longer fur and truer color, looks closer to the film and costs less than the first.

![Film render, first phone coat and combed phone coat](../../Art/Review/Ottie-Phone/Face.png)

Left to right: the Blender film version, the first phone coat, the combed coat. The two on the right were rendered on the phone. All use the same camera.

## The combed coat

- **Length.** The film hairs are about 27 mm long and rise only 3 mm. The first coat capped their lean at about 6 mm. The new one draws real film hairs at full length over six low fur shells. Each is a thin ribbon that turns to the camera.
- **Color.** The phone now uses the film scene's own color transform from a small lookup table. Dark fur also absorbs more light, as it does in Blender.
- **Light.** Each hair carries its own shading, with a back light through the edges and bounce in the folds.

![Full body, same order](../../Art/Review/Ottie-Phone/Film-and-phone.png)

Average color over the same pixels, as red, green and blue out of 255:

| View | Fur | Film | Phone |
| --- | --- | --- | --- |
| Portrait | Brown | 104, 49, 25 | 104, 50, 26 |
| Portrait | Cream | 212, 162, 129 | 208, 161, 132 |
| Face | Brown | 109, 50, 26 | 127, 66, 36 |
| Face | Cream | 214, 165, 131 | 215, 169, 140 |

The mean difference per pixel fell from 23.3 to 18.5 in the portrait and from 28.0 to 21.4 in the face view. In the face view his browns are still too light. The pale halo on the crown and cheeks is weaker than the film, the cheek locks look more separate, and the wrists have an orange step where the short paw fur begins.

## Cost

GPU milliseconds per frame, median, at full clock. A 60 fps frame has 16.7 ms for everything. Comb S, M and L draw 20,000, 40,000 and 80,000 hairs up close, and 4,000, 8,000 and 16,000 in the chase view.

| Coat | Chase | Portrait | Face | Eyes |
| --- | --- | --- | --- | --- |
| Paint only | 0.27 | 0.69 | 0.99 | 1.05 |
| 8 shells | 0.72 | 2.19 | 4.74 | 3.88 |
| 16 shells | 1.29 | 4.17 | 8.67 | 6.72 |
| Comb S | 0.62 | 1.94 | 3.99 | 3.31 |
| **Comb M** | **0.66** | **2.18** | **4.30** | **3.55** |
| Comb L | 0.76 | 2.69 | 4.94 | 3.99 |

The first coat with outline hairs took 0.97 ms in chase and 7.91 ms in the face view. See the [timings](../../Art/Review/Ottie-Phone/timings.csv), [run logs](../../Art/Review/Ottie-Phone/runs.txt) and the [first coat's timings](../../Art/Review/Ottie-Phone/timings-first-coat.csv).

- **Chase, live.** Five minutes of Comb M held 60 fps with 2 late frames out of 18,000. The phone reported no heat.
- **Face, live.** One minute of Comb M had 44 late frames out of 3,600. An identical repeat had none, and neither did Comb S.
- **Why live readings look high.** In the live face view the GPU settles near 15.3 ms with Comb M or Comb S, although their full clock costs differ. The phone appears to slow its GPU until the work just fits the frame. That leaves little slack and probably explains the late frames, but it is not proven. It also fits the climb seen in the [first coat's run](../../Art/Review/Ottie-Phone/runs-first-coat.txt). Low Power Mode was off in the repeats. Recheck close views in Unity.

## Recommendation

- Use Comb M everywhere. In the chase view it now adds visible fur and costs less than 8 shells.

![Paint, 8 shells and Comb M from the chase camera](../../Art/Review/Ottie-Phone/Chase.png)

- Paint only is a fair fallback for slower phones.
- Rig one skinned base mesh. The shells grow from it. Each combed hair must also store the bones at its root, so allow for that data when exporting the skin.

## Limits

- One fast phone. Older iPhones are untested and the minimum model is undecided.
- A small Metal app, not Unity. The shaders and the color table need porting and their cost there may differ.
- Ottie stands still while his fur tips sway. Moving 40,000 hairs with a skeleton, real-time shadows, the forest, Luna and the interface are not included.
- Five minutes, not the ten that [check F](../PRD.md#what-the-build-needs-to-prove) requires of the finished game.

## Reproduce

The [exporter](../../Art/Tools/export_ottie_phone.py) writes light meshes to `.work/phone/assets`. The gameplay mesh has 59,000 triangles before shells and hairs. The close mesh has 137,000. The [app](../../Art/PhoneTest/project.yml) needs XcodeGen and a development team. It compiles its shaders at launch. Drag to turn Ottie and pinch to zoom.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
"$B" --factory-startup -b Art/Characters/Ottie-Film-Animation.blend --python-exit-code 1 -P Art/Tools/export_ottie_phone.py
cd Art/PhoneTest
xcodegen
xcodebuild -project OttiePhone.xcodeproj -scheme OttiePhone -configuration Release -destination 'generic/platform=iOS' -derivedDataPath ../../.work/phone/build DEVELOPMENT_TEAM="$TEAM" build
xcrun devicectl device install app --device "$PHONE" ../../.work/phone/build/Build/Products/Release-iphoneos/OttiePhone.app
xcrun devicectl device process launch --console --device "$PHONE" com.dind.ottiephonetest bench
xcrun devicectl device process launch --console --device "$PHONE" com.dind.ottiephonetest soak 5 Chase 'Comb M'
```
