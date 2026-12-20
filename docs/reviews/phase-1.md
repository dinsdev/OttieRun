# Phase 1 | Ottie in Blender

20 December 2026. Din chose [Storybook v2](../../Art/Concept/Ottie/04-storybook-v2.png) and approved its thick glasses. The [editable Blender model](../../Art/Characters/Ottie.blend) is ready for review.

## Orbit the model

- **Mac**. Select [Ottie.usdz](../../Art/Characters/Ottie.usdz) in Finder, press Space and drag across the preview. The USDZ uses one subdivision level for quicker viewing.
- **Blender**. Open [Ottie.blend](../../Art/Characters/Ottie.blend) and drag the colored navigation gizmo in the top right of the viewport. To turn the character in place, select `Turn Ottie`, press `R` then `Z`, and move the pointer. Escape cancels the transform.
- **Video**. [Watch the five-second turntable](../../Art/Review/Ottie/Turntable.mp4) or open the [studio portrait](../../Art/Review/Ottie/Portrait.png). The camera circles a stationary character.

| Front | Profile |
| --- | --- |
| ![Front](../../Art/Review/Ottie/Front.png) | ![Profile](../../Art/Review/Ottie/Profile.png) |
| **Rear** | **Three-quarter** |
| ![Rear](../../Art/Review/Ottie/Rear.png) | ![Three-quarter](../../Art/Review/Ottie/Three%20quarter.png) |

### What to inspect

1. Compare the [face detail](../../Art/Review/Ottie/Face%20detail.png) with the [sheet](#neutral-turnaround). The thick frames wrap around the cheeks. The rims have open centers to keep the eyes clear. The resting smile shows both incisors.
2. Follow the feet, crown and tail through the turn. The limbs and tail share one mesh with the torso. Sculpted locks and painted streaks simplify the [portrait's](../RESEARCH.md#source-portrait) fine fur. The paws have separate thumbs and a mitten shape.
3. Check the small view below. The portrait left the back and tail open to interpretation. At 16 degrees above horizontal the lifted tail crosses part of one heel in projection. Both heels show from the lower rear camera. Recheck during the running stride in Phase 5.

![192 pixel chase camera test](../../Art/Review/Ottie/Chase.png)

### Measurements for the grove

Link only the `Ottie` collection. Keep `Studio` separate. One Blender unit equals one meter. The chosen scale uses 500 drawing units per meter. These measurements include the crown and tail with subdivision enabled.

| Property | Value |
| --- | --- |
| Height | 1.171 m |
| Width including tail | 0.888 m, from X = −0.312 to +0.576 m |
| Depth including tail | 1.031 m, from Y = −0.342 to +0.690 m |
| Feet | Soles at Z = 0, centered approximately at X = ±0.134 m |
| Pivot and axes | Origin between the feet, forward −Y, up +Z |

### Verification

Blender 5.2.2 reopened the file with four packed textures. The 64 editable meshes have 11,416 base polygons and 325,616 triangles after subdivision. Mobile optimization, rigging and in-game performance remain untested.

The [checker](../../Art/Tools/check_ottie.py) verified closed surfaces, winding, UV data, attachment and contact. It found no self-intersections or collisions across 70 frame and eye pairs. Both rims join their respective temple and the bridge. All parts rotated together in 15 degree steps. The minimum border in the 120 orbit frames was 6.5 percent.

The USDZ passed strict ARKit validation and opened in Finder Quick Look. The automated pointer could not drag inside the preview. Rotation was tested in Blender.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
"$B" --factory-startup -b Art/Characters/Ottie.blend --python-exit-code 1 -P Art/Tools/check_ottie.py
usdchecker --arkit --strict Art/Characters/Ottie.usdz
ffprobe -v error -show_entries stream=width,height,nb_frames,duration,avg_frame_rate Art/Review/Ottie/Turntable.mp4
```

### Reproduce the review

Run from the repository root. The [builder](../../Art/Tools/build_ottie.py) writes a separate copy to `.work/draft.blend` with the `draft` argument. Omitting it replaces the working model and any later manual edits. The [export](../../Art/Tools/export_ottie.py) and [render](../../Art/Tools/render_ottie.py) commands regenerate the review files from the saved source. Cycles uses 40 samples for stills and 10 for the turntable.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
"$B" --factory-startup -b --python-exit-code 1 -P Art/Tools/build_ottie.py -- draft
"$B" --factory-startup -b Art/Characters/Ottie.blend --python-exit-code 1 -P Art/Tools/export_ottie.py
"$B" --factory-startup -b Art/Characters/Ottie.blend --python-exit-code 1 -P Art/Tools/render_ottie.py -- Portrait Front Profile Rear 'Three quarter' 'Face detail' Chase spin
ffmpeg -y -hide_banner -loglevel error -framerate 24 -start_number 1 -i .work/orbit/%04d.png -frames:v 120 -an -c:v libx264 -crf 16 -vf "scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p" -color_primaries bt709 -colorspace bt709 -color_trc bt709 -movflags +faststart Art/Review/Ottie/Turntable.mp4
```

## Neutral turnaround

![Ottie facing front and in profile above the back and front three-quarter views](../../Art/Concept/Ottie/05-storybook-v2-turnaround.png)

The [1254 × 1254 reference](../../Art/Concept/Ottie/05-storybook-v2-turnaround.png) has four 627 × 627 views. For the Blender blockout, align the feet first, then compare the glasses and crown. Use the back view for the tail attachment and the profile for the muzzle and frame depth.

| Position | View | Detail to check |
| --- | --- | --- |
| Top left | Front | Both incisors show in a resting smile. The paws clear the belly. |
| Top right | Side | The frame sits forward of the eye and the arm reaches the ear. |
| Bottom left | Back | The tail sweeps to Ottie's left and both heels show. |
| Bottom right | Front three-quarter | Check the cheek volume and the bridge of the glasses together. |

The [generated reference](../../Art/Concept/Ottie/prompts.md#neutral-turnaround) gives approximate proportions. The model will establish exact dimensions. Ottie's tail points right on the page in the front view and left in the back view.

## Storybook comparison

The action sheets below show rear idle and running on top, then tripping and looking back below.

| [Original](../../Art/Concept/Ottie/01-storybook.png) | [Thicker glasses and lifted tail](../../Art/Concept/Ottie/04-storybook-v2.png) |
| --- | --- |
| ![Original Storybook poses](../../Art/Concept/Ottie/01-storybook.png) | ![Revised Storybook poses](../../Art/Concept/Ottie/04-storybook-v2.png) |

Check the upper left first. At 96 pixels per pose the original tail hides the left foot. The lifted tail lets both feet show, and the wider black arms of the glasses are visible beside the ears. In the lower right, compare how much of the face the heavier rims occupy when Ottie looks back.

## Original directions

| [Storybook](../../Art/Concept/Ottie/01-storybook.png) | [Button](../../Art/Concept/Ottie/02-button.png) | [Skipper](../../Art/Concept/Ottie/03-skipper.png) |
| --- | --- | --- |
| ![Storybook in four poses](../../Art/Concept/Ottie/01-storybook.png) | ![Button in four poses](../../Art/Concept/Ottie/02-button.png) | ![Skipper in four poses](../../Art/Concept/Ottie/03-skipper.png) |
| Broad cheeks, amber eyes and a soft walnut coat come closest to the portrait. The low tail hides a foot and the glasses almost disappear from behind. | The cream cheeks wrap behind the ears. Thick frames, a single curl and a lifted tail make the rear view easy to pick out. The large head leaves little room for the stride. | Longer limbs and carved chestnut planes separate the paws clearly in motion poses. The pointed cheeks and lean build move furthest from the original. |

## Next review

Review the sculpt and silhouette with Din. The [forest](../PHASES.md#phase-2) comes in a separate conversation. Rigging and character animation belong to [Phase 5](../PHASES.md#phase-5).
