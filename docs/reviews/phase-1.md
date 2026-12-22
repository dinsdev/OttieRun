# Phase 1 | Ottie in Blender

**Din approved Phase 1 on 21 December 2026**, including the model, rig, skinning and all eleven actions.

Later that day Din made the [film character](ottie-film.md) the default Ottie. This page records the original Storybook model, kept as [Ottie-Storybook.blend](../../Art/Characters/Ottie-Storybook.blend). The rig and all eleven actions still use it. `Ottie.blend` and `Ottie.usdz` now hold the film character.

Din chose [Storybook v2](../../Art/Concept/Ottie/04-storybook-v2.png) and approved its thick glasses. The [editable Blender model](../../Art/Characters/Ottie-Storybook.blend) now has short combed fur, swept cheek and crown locks, and a tapered cream V at the nape. The glasses, pose and lifted tail keep their approved shapes.

## Motion previews

[Watch all eleven actions](../../Art/Review/Ottie/Phase-1.mp4) in just under 20 seconds. Watch both paws push the glasses up in Ready, then look for the one-paw gesture at the end. The reel cuts between Blender studies at 60 fps. The practice bars and timing belong to the animation review.

Open [Ottie-Animation.blend](../../Art/Characters/Ottie-Animation.blend) and press Space for the [tag reaction](ottie-tag.md). A tap on the right shoulder interrupts the run. In the [close-up replay](../../Art/Review/Ottie/Tag.mp4), watch the eyes lead the turn and the [right mitten touch the glasses](../../Art/Review/Ottie/Tag.png).

To play an earlier preview, set **Start** and **End** in the Timeline preview range, jump to the first frame and press Space. All seven previews play at 60 fps. The first six repeat. Tag ends on a held grin and cuts back to the run when the preview repeats.

| Reel time | Preview and editing guide | Scene frames | Action timing |
| --- | --- | --- | --- |
| 0.00 s | [Idle and Ready](ottie-ready.md) | 25 to 504 | Idle loops at 25 to 288. Ready plays at 289 to 504 and returns to Idle at 505. |
| 8.00 s | [Run](ottie-run.md) | 1 to 24 | One stride. Local key 25 closes the loop. |
| 9.00 s | [Dodges](ottie-dodge.md) | 506 to 625 | Dodge Left at 524 to 559, Dodge Right at 584 to 619. Run connects them and closes at 626. |
| 10.90 s | [Jump and Landing](ottie-jump.md) | 627 to 732 | Jump at 645 to 702, Landing at 703 to 726. Run closes at 733. |
| 12.67 s | [Slide](ottie-slide.md) | 734 to 829 | Slide at 752 to 823. Run closes at 830. |
| 14.27 s | [Trip and Recovery](ottie-trip.md) | 831 to 926 | Trip at 849 to 874, Recovery at 875 to 920. Run closes at 927. |
| 16.67 s | [Tag](ottie-tag.md) | 928 to 1107 | Run up to 945. Tag at 946 to 1107. Hold the last pose at 1108. |

### Rebuild the reel

The [reel script](../../Art/Tools/review_ottie_reel.py) cuts the full-speed portions of the review movies in `Art/Review/Ottie/`. It follows the two lane changes in the wide shot and uses the rear half of the running contact movie after Recovery. The cut from Ready to Run starts a new study. All six cuts during the run match the next stride pose. The script checks each timestamp and compares all 1,180 frames against the source movies. It writes `.work/tag/review/Phase-1.mp4`.

```sh
P=/Applications/Blender.app/Contents/Resources/5.2/python/bin/python3.13
"$P" Art/Tools/review_ottie_reel.py
```

### Compare the actions

Compare [eight Tag poses](../../Art/Review/Ottie/Tag-poses.png) with the [side and rear replay](../../Art/Review/Ottie/Tag-contacts.mp4). The floor stops at 971. Check that the feet stay on the last pair of orange marks after the right foot settles.

[Watch Ottie trip and recover](../../Art/Review/Ottie/Trip.mp4). The left toes clip the low bar at 865. The right heel lands again at 875. Follow the short steps back to a normal stride at 921 in [eight poses](../../Art/Review/Ottie/Trip-poses.png) and the [side and rear replay](../../Art/Review/Ottie/Trip-contacts.mp4).

[Watch the feet-first slide](../../Art/Review/Ottie/Slide.mp4) or set the preview to 734 through 829 for the [loop](ottie-slide.md). The left heel leads at 775. Both feet glide under the [green bar](../../Art/Review/Ottie/Slide.png). The right heel catches the ground at 812. Compare [eight poses](../../Art/Review/Ottie/Slide-poses.png) with the [side and rear replay](../../Art/Review/Ottie/Slide-contacts.mp4).

[Watch the jump and landing](../../Art/Review/Ottie/Jump.mp4) at full and half speed or set the preview to 627 through 732 for [both actions](ottie-jump.md). The right toes push off at 660. The left heel lands at 703 and the knees take the weight. Compare [eight poses](../../Art/Review/Ottie/Jump-poses.png) with the [side and rear replay](../../Art/Review/Ottie/Jump-contacts.mp4).

[Watch the left and right dodges](../../Art/Review/Ottie/Dodge.mp4) from behind and in front. Follow the outside push, inside catch and tail swing at [full and quarter speed](../../Art/Review/Ottie/Dodge-contacts.mp4). Set the preview to 506 through 625 to [play the loop](ottie-dodge.md#play-and-edit).

Watch [Idle and Ready](../../Art/Review/Ottie/Idle-Ready.mp4) or set the preview to 25 through 504. Compare the [two-paw reach and wink](../../Art/Review/Ottie/Idle-Ready.png) with the [fixed side and rear views](../../Art/Review/Ottie/Idle-Ready-views.mp4). The [review guide](ottie-ready.md) gives the clip ranges and loop points.

Play the [in-place run](../../Art/Review/Ottie/Run.mp4). The [run review](ottie-run.md) records the timing and compares the [side and chase views](../../Art/Review/Ottie/Run-contacts.mp4).

For posing, open the [separate rig](../../Art/Characters/Ottie-Rig.blend). The [posing guide](ottie-rig.md) covers the controls and [range tests](../../Art/Review/Ottie/Rig-range.mp4). The [pose sheet](../../Art/Review/Ottie/Rig-poses.png) shows the glasses reach, look back, stride, tuck, bank and slide.

## Orbit the model

- **Mac**. Select [Ottie.usdz](../../Art/Characters/Ottie.usdz) in Finder, press Space and drag across the preview. The USDZ has one subdivision level, color and normal maps, and 47,794 thin triangles sampled from the longer hairs.
- **Blender**. Open [Ottie-Storybook.blend](../../Art/Characters/Ottie-Storybook.blend) and drag the colored navigation gizmo in the top right of the viewport. To turn the character in place, select `Turn Ottie`, press `R` then `Z`, and move the pointer. Escape cancels the transform. Numpad 4 and 6 orbit in steps. The saved file opens in Material Preview. Press F12 for the Cycles studio lighting.
- **Video**. [Watch the five-second turntable](../../Art/Review/Ottie/Turntable.mp4) or open the [studio portrait](../../Art/Review/Ottie/Portrait.png). The camera circles a stationary character. The [warm portrait](../../Art/Review/Ottie/Sunset.png) shows the fine hairs against a darker background.

Open the [four-view render sheet](../../Art/Review/Ottie/Turnaround.png) beside the [approved reference](../../Art/Concept/Ottie/05-storybook-v2-turnaround.png).

| Front | Profile |
| --- | --- |
| ![Front](../../Art/Review/Ottie/Front.png) | ![Profile](../../Art/Review/Ottie/Profile.png) |
| **Rear** | **Three-quarter** |
| ![Rear](../../Art/Review/Ottie/Rear.png) | ![Three-quarter](../../Art/Review/Ottie/Three%20quarter.png) |

### What to inspect

1. Compare the [face detail](../../Art/Review/Ottie/Face%20detail.png) with the [sheet](#neutral-turnaround). The thick frames wrap around the cheeks. The rims have open centers to keep the eyes clear. The resting smile shows both incisors.
2. Follow the feet, crown and tail through the turn. The limbs and tail share one mesh with the torso. Toggle the eye next to `Groom` in Blender's Outliner to compare the fine strands with the underlying painted coat. The nose, paw tips and frames stay smooth. The paws have separate thumbs and a mitten shape.
3. Check the small view below. The portrait left the back and tail open to interpretation. At 16 degrees above horizontal the lifted tail crosses part of one heel in projection. Both heels show from the lower rear camera. Compare the [moving heels at 14 degrees](ottie-run.md).

![192 pixel chase camera test](../../Art/Review/Ottie/Chase.png)

### How the coat works

The [swatch](../../Art/Textures/Ottie/Coat-grain.png) came from imagegen using the [v2 action sheet and recorded prompt](../../Art/Concept/Ottie/prompts.md#coat-grain). The [coat builder](../../Art/Tools/ottie_coat.py) uses it to lay down color and tangent-space normals along the face, limbs, bib and tail. The [groom builder](../../Art/Tools/ottie_groom.py) samples the subdivided surfaces and their UVs. Short hairs fan out from the nose. Longer hairs point down the shoulders and along the tail.

Din asked for a softer coat after the first sculpt. The [planned sculpted tufts](../PLAN.md#ottie) and packed maps still work alone. Blender adds 405,399 editable hair curves on 36 surfaces for close viewing. The [original portrait](../RESEARCH.md#source-portrait) has longer whiskers. The model keeps the v2 freckles and shorter muzzle fur. Its back and tail follow the v2 sheet.

The groom follows its parent parts in this static pose. Hide it for a lighter viewport. The [animation copy](ottie-rig.md#skin-and-fur) binds the full coat to the posed character. Quick Look still shows the neutral character. Mobile performance remains unmeasured.

### Measurements for the grove

These are the Storybook measurements. The grove now links the [film character](ottie-film.md#measurements), which shares his origin, axes and scale.

Link only the `Ottie` collection. Keep `Studio` separate. One Blender unit equals one meter. The chosen scale uses 500 drawing units per meter. The mesh measurements include the crown and tail with subdivision enabled. The fur envelope allows for strand thickness and interpolation between points.

| Property | Value |
| --- | --- |
| Mesh height | 1.174 m |
| Conservative size including hairs | 0.917 m wide, 1.048 m deep, 1.195 m tall |
| Width including tail | 0.888 m, from X = −0.312 to +0.576 m |
| Depth including tail | 1.031 m, from Y = −0.342 to +0.690 m |
| Feet | Soles at Z = 0, centered approximately at X = ±0.134 m |
| Pivot and axes | Origin between the feet, forward −Y, up +Z |

### Verification

Blender 5.2.2 reopened the file with 23 packed textures. The 74 editable meshes have 11,892 base polygons and 342,128 triangles after subdivision.

A clean rebuild produced the same geometry, UVs, groom data and packed images. The [checker](../../Art/Tools/check_ottie.py) verified closed surfaces, winding, UV data, attachment and contact. It found no self-intersections or collisions across 70 frame and eye pairs. Both rims join their respective temple and the bridge. The checker tested every strand root against its own mesh and checked taper, tint and UVs. All 110 mesh and groom objects rotated together in 15 degree steps. The 120 orbit frames have a conservative margin of at least 4.6 percent.

The original USDZ, in Git at `b346713`, passed strict ARKit validation and opened with its coat in Finder Quick Look. Blender reimported all 25 maps, including two color tables for the tapered tips. Every tip touched a mesh and cleared the frames, eyes and details of the smile. The automated pointer could not drag the Quick Look window. Keyboard orbiting worked in Blender.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
"$B" --factory-startup -b Art/Characters/Ottie-Storybook.blend --python-exit-code 1 -P Art/Tools/check_ottie.py
ffprobe -v error -show_entries stream=width,height,nb_frames,duration,avg_frame_rate Art/Review/Ottie/Turntable.mp4
```

### Reproduce the review

Run from the repository root. The [builder](../../Art/Tools/build_ottie.py) writes a separate copy to `.work/draft.blend` with the `draft` argument. Omitting it replaces the working model and any later manual edits. The [render](../../Art/Tools/render_ottie.py) commands regenerate the review files from the saved source. Cycles uses 56 samples for the neutral stills, 64 for the warm portrait and 24 per frame for the turntable. The example preserves the saved source. To regenerate that file from scratch, remove `-- draft` from the build command after saving any edits elsewhere.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
"$B" --factory-startup -b --python-exit-code 1 -P Art/Tools/build_ottie.py -- draft
"$B" --factory-startup -b Art/Characters/Ottie-Storybook.blend --python-exit-code 1 -P Art/Tools/render_ottie.py -- Portrait Front Profile Rear 'Three quarter' 'Face detail' Chase
"$B" --factory-startup -b Art/Characters/Ottie-Storybook.blend --python-exit-code 1 -P Art/Tools/render_ottie.py -- Sunset
"$B" --factory-startup -b Art/Characters/Ottie-Storybook.blend --python-exit-code 1 -P Art/Tools/render_ottie.py -- spin
ffmpeg -y -hide_banner -loglevel error -i Art/Review/Ottie/Front.png -i Art/Review/Ottie/Profile.png -i Art/Review/Ottie/Rear.png -i "Art/Review/Ottie/Three quarter.png" -filter_complex "[0:v][1:v]hstack=2[top];[2:v][3:v]hstack=2[bottom];[top][bottom]vstack=2,scale=2048:2048:flags=lanczos" -frames:v 1 Art/Review/Ottie/Turnaround.png
ffmpeg -y -hide_banner -loglevel error -framerate 24 -start_number 1 -i .work/orbit/%04d.png -frames:v 120 -an -c:v libx264 -crf 16 -vf "scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p" -color_primaries bt709 -colorspace bt709 -color_trc bt709 -movflags +faststart Art/Review/Ottie/Turntable.mp4
```

## Neutral turnaround

![Ottie facing front and in profile above the back and front three-quarter views](../../Art/Concept/Ottie/05-storybook-v2-turnaround.png)

The [1254 × 1254 reference](../../Art/Concept/Ottie/05-storybook-v2-turnaround.png) has four 627 × 627 views. Align the feet first, then compare the glasses and crown. Use the back view for the tail attachment and the profile for the muzzle and frame depth.

| Position | View | Detail to check |
| --- | --- | --- |
| Top left | Front | Both incisors show in a resting smile. The paws clear the belly. |
| Top right | Side | The frame sits forward of the eye and the arm reaches the ear. |
| Bottom left | Back | The tail sweeps to Ottie's left and both heels show. |
| Bottom right | Front three-quarter | Check the cheek volume and the bridge of the glasses together. |

The [generated reference](../../Art/Concept/Ottie/prompts.md#neutral-turnaround) gives approximate proportions. Use the [measured model](#measurements-for-the-grove) for dimensions. Ottie's tail points right on the page in the front view and left in the back view.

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

## Handoff to the grove

Use the [neutral model](../../Art/Characters/Ottie-Storybook.blend) and [measurements](#measurements-for-the-grove) for the [Phase 2 blockout](../PHASES.md#phase-2). Link only the `Ottie` collection and leave the character source unchanged.
