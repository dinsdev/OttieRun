# Ottie | iPhone coat and eye test

Tested on Din's iPhone 17 Pro (A19 Pro, iOS 27.2.1) on 21 December 2026 at 1206 × 2622 with 4x antialiasing. The [film character](ottie-film.md) is affordable on this phone in the gameplay view, with a coat rebuilt for real time.

![Paint, 8 shells, and 12 shells with outline hairs](../../Art/Review/Ottie-Phone/Face.png)

Left to right: paint only, 8 fur shells, 12 shells with real outline hairs. All three were rendered on the phone.

## Results

GPU milliseconds per frame, median, at full clock. A 60 fps frame has 16.7 ms for everything.

| Coat | Chase | Portrait | Face | Eyes |
| --- | --- | --- | --- | --- |
| Paint only | 0.38 | 0.49 | 1.06 | 1.18 |
| 8 shells | 0.65 | 2.05 | 5.00 | 5.45 |
| 16 shells | 1.17 | 3.85 | 9.73 | 9.91 |
| 24 shells | 1.67 | 5.84 | 14.78 | 14.88 |
| **12 shells and hairs** | **0.97** | **3.18** | **7.91** | **8.11** |
| 20 shells and hairs | 1.47 | 5.21 | 12.87 | 12.70 |

- **Sustained.** Five minutes of the chase view with 12 shells and hairs held 60 fps with no late frames out of 18,000. Flat out GPU time was 0.94 ms before and 0.96 ms after.
- **Paced readings look higher.** The GPU lowers its clock when work is light. The same chase frame reads 4.0 ms when paced at 60 fps offscreen and 5.1 ms on screen. Use the flat out numbers to compare coats.
- **One unexplained run.** The first long run had 4 late frames in 10,800 and its GPU reading rose from 6.5 to 15.3 ms. It did not log the view, so a change to a closer camera is possible but unproven. The logged repeat stayed flat. See the [run logs](../../Art/Review/Ottie-Phone/runs.txt) and [timings](../../Art/Review/Ottie-Phone/timings.csv).

## How it looks

![Paint, 16 shells, and 12 shells with hairs from the chase camera](../../Art/Review/Ottie-Phone/Chase.png)

From the chase camera the three coats are hard to tell apart. The differences show in close views.

![Blender film character beside the phone version](../../Art/Review/Ottie-Phone/Film-and-phone.png)

Blender is on the left and the phone on the right. Framing and lights differ. The eyes carry over well: one surface per eye bends the view onto the iris in the shader. The coat is shorter and more velvety than the film fur. The cream looks too yellow and the brown less rich under the test lights. Combed length and color need another pass.

## Recommendation

- Use 12 shells and hairs for the opening, tag and other close views.
- Use 8 shells for the run. Paint only is a fair fallback for slower phones.
- Rig one skinned base mesh. The shells grow from it, so they need no rig of their own. Outline hairs follow their root.

## Limits

- One fast phone. Older iPhones are untested and the minimum model is undecided.
- A small Metal app, not Unity. The shaders need porting and their cost there may differ.
- Ottie stands still while his fur tips sway. Skinning, real-time shadows, the forest, Luna and the interface are not included.
- Five minutes, not the ten that [check F](../PRD.md#what-the-build-needs-to-prove) requires of the finished game.

## Reproduce

The [exporter](../../Art/Tools/export_ottie_phone.py) writes light meshes to `.work/phone/assets`. The gameplay mesh has 59,000 triangles before shells and hairs. The close mesh has 137,000. The [app](../../Art/PhoneTest/project.yml) needs XcodeGen and a development team. It compiles its shaders at launch. Drag to turn Ottie and pinch to zoom.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
"$B" --factory-startup -b Art/Characters/Ottie.blend --python-exit-code 1 -P Art/Tools/export_ottie_phone.py
cd Art/PhoneTest
xcodegen
xcodebuild -project OttiePhone.xcodeproj -scheme OttiePhone -configuration Release -destination 'generic/platform=iOS' -derivedDataPath ../../.work/phone/build DEVELOPMENT_TEAM="$TEAM" build
xcrun devicectl device install app --device "$PHONE" ../../.work/phone/build/Build/Products/Release-iphoneos/OttiePhone.app
xcrun devicectl device process launch --console --device "$PHONE" com.dind.ottiephonetest bench
xcrun devicectl device process launch --console --device "$PHONE" com.dind.ottiephonetest soak 5 Chase '12 + hairs'
```
