# Posing Ottie in Blender

Open [Ottie-Rig.blend](../../Art/Characters/Ottie-Rig.blend) with its saved layout. It opens in Pose Mode at frame 1 with no action on the timeline. The [9.75-second reel](../../Art/Review/Ottie/Rig-range.mp4) shows the look back, glasses adjustment, push-off, stride, tuck, landing and rear bank. Try the slide, wink and blink on the shelf. The [in-place run](ottie-run.md) lives in [Ottie-Animation.blend](../../Art/Characters/Ottie-Animation.blend).

![Ottie lifting his glasses, turning back, extending into a stride, tucking his knees, banking away from camera and sliding on his haunches](../../Art/Review/Ottie/Rig-poses.png)

## Try three moves

1. Click **01 Reach** on the bottom shelf. Both mittens come up to the temples. The glasses lift 6 mm. Orbit to the side to check the gap between the rims and eyes.
2. Click **04 Stride**, then **06 Plant**. Compare the outstretched legs with the grounded feet. Click **00 Rest** to return to neutral.
3. Select **Body**, the angular ring at the waist. Press `G`, `Z`, type `-0.04` and press Return. Ottie drops 4 cm while both soles stay put. The large outline on the ground is **Root**. Moving it carries the whole character, feet included.

If only part of a pose changes, right-click **00 Rest**, choose **Deselect Pose Bones**, then click the thumbnail again. [Blender's pose library](https://docs.blender.org/manual/en/5.1/animation/armatures/posing/editing/pose_library.html) applies poses to the selection. With nothing selected, the whole pose applies. **00 Rest** also resets sliders and hidden controls. Clearing rotation and location alone leaves expression and IK values in place.

Use `Shift Option Z` on the Mac to hide the handles for a clean view. Press F12 for the studio render with fur. The **Scripting** workspace opens a short copy of the instructions in `Ottie | Start here.txt`.

## Why the shoulders and legs move this way

Ottie's arms are too short to reach the temples from their resting sockets. In **01 Reach** the shoulders slide up and out, the paws approach from outside the cheeks, then both paws rise with the frames. When animating that gesture, bring the hands into position before lifting the glasses.

His thighs disappear into the round belly. Tight weights at the knee caused a fold when the legs came forward. A wider transition across the haunches lets him tuck his knees while the soles hold their shape. Look at **05 Tuck** from the side and **07 Bank** from behind to judge the silhouette.

## Find a control

Select a handle, press `N` over the viewport and expand **Item → Properties** for its sliders. Cyan is Ottie's left and coral is his right. In the armature properties on the right, use the eye beside a **Bone Collection** to expose extra controls.

| Handle or collection | How to use it |
| --- | --- |
| Gold rings | Move **Body** for weight shifts. Rotate **Hips** against **Spine** and **Chest**. Divide a look back between the torso, **Neck** and the **Head** arch. |
| Arms | The shoulder rails can slide and turn. Lift them for a reach. Use **Arm**, **Forearm** and **Paw** for a free swing, or **Paw IK** and the elbow diamond for a planted hand. |
| Legs | Move a foot outline to place the sole. Move its knee diamond to steer the bend. A foot stays put when the body moves within reach. |
| Foot roll | In foot IK, rotate **Heel** on local X down to −23° for heel contact or **Roll** up to 40° for push-off. Use **Toes** separately. |
| Green diamond | **Tail** turns at the rump. **Sweep** goes from the sculpted curl at 0 through straight back at 0.5 to the opposite curl at 1. Enable **Tail joints** to bend six sections independently. |
| Face | Move the eye-shaped handle above the head along local X and Z for gaze. Use **Blink**, **Wink.L**, **Wink.R**, **Open** and **Smile**. Move the brows separately. Lift the small **Glasses** diamond up to 9 mm in local Z. |
| Details | Turn the ears, crown tuft and individual thumbs. The paws retain their mitten shape. |

## Change how a limb moves

On **Body**, each **Paw IK** and **Foot IK** slider affects one side. At 0, forward kinematics (FK) lets you rotate the joints individually. At 1, inverse kinematics (IK) bends the limb toward a target. The arms start in FK and the feet in IK. Both sets of handles appear between 0 and 1.

The eleven shelf poses already match both modes. After posing by hand, moving the slider alone can cause a jump. To preserve the current pose, select one limb handle with its mode fully on or off. In **Scripting**, choose [Match limb.py](../../Art/Tools/ottie_match.py) in the Text Editor and press `Option P` over the text. It fits the other controls, switches just that limb and selects its new handle. It runs only on request and leaves keying to you. Ordinary posing works with automatic script execution disabled.

- **Auto reach** allows up to 30% extra leg length to keep the soles down. Use 0 for a fixed length, with both **Extension** sliders at 0. Each **Extension** sets that leg's minimum extra reach.
- **Knee ease** on the foot target softens the last part of a stretch. Matching a nearly straight knee can set it to 0. Restore it to 1 when you want that softness back.
- **Upper twist** and **Lower twist** on the IK targets roll the segments without moving the bend point.

Save a working copy before keying animation. The posing file uses 24 fps. Keep the animation file at 60 fps to preserve the run timing. In the Timeline's **Keying** popover choose **Ottie | Whole pose** to capture the control transforms and sliders together. **Footwork**, **Tail** and **Expression** are narrower sets. Key both sides of a mode change explicitly. Insert keys before scrubbing the timeline to keep a hand pose.

## Skin and fur

The [neutral model](phase-1.md) remains the source for scale and materials. The rigged copy retains all 23 packed images. It adds four eyelid surfaces, the inside of the smile and a tongue. Both sole caps now sample the dark paw color so raised feet avoid the orange padding in the texture.

The [skin weights](../../Art/Tools/ottie_skin.py) follow the limb and tail loops of the continuous body. The 1,484 cage vertices each have one to four normalized influences. The armature acts before subdivision with Preserve Volume enabled. The glasses move as one rigid assembly.

The **Groom** eye under **Ottie** in the Outliner starts off to keep posing responsive. Turn it on to inspect all 405,399 strands. The [fur binding](../../Art/Tools/ottie_fur_binding.py) follows the subdivided triangles and surface normals on the body and head. The other tufts move with their own parts. Keep **Contour** at level 2 on those two surfaces. A different vertex count hides their bound hairs. Rebind after a topology change.

**Root** and its 37 `DEF-` descendants form one hierarchy. The remaining controls and solver bones stay in Blender. Baking the skeleton and facial shapes, choosing a mobile coat and testing the result in Unity are later steps.

## Verify the rig

Use Blender 5.2.2 LTS from the repository root. These [checks](../../Art/Tools/check_ottie_rig.py) run in fresh background sessions and discard their test keys. The first compares the saved rest pose with [Ottie-Storybook.blend](../../Art/Characters/Ottie-Storybook.blend). The second evaluates the complete movement study, including the slide, blink and wink beyond the end of the published preview.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
R=Art/Characters/Ottie-Rig.blend
"$B" --factory-startup --disable-autoexec -b "$R" --python-exit-code 1 -P Art/Tools/check_ottie_rig.py
"$B" --factory-startup --disable-autoexec -b "$R" --python-exit-code 1 -P Art/Tools/check_ottie_rig.py -- reel
```

| Test | Observed result |
| --- | --- |
| Neutral comparison | All 23 packed images matched byte for byte. Mesh points differed by at most 0.00041 mm and strand points by less than 0.0024 mm. |
| Contacts | Over 41 body lifts, sole drift stayed below 0.001 mm. Across 39 heel and toe pivot samples the largest floor gap or penetration was 0.137 mm. |
| Glasses and expression | Both mittens came within 0.65 mm of the temples in Reach. The frames cleared the eyes and lids in 27 gaze, blink and lift combinations. |
| Posing | Eleven assets, 88 preset switches and 88 manual switches passed. All four keying sets inserted and played back their channels. |
| Movement | Each skinning method passed 101 range samples and 265 changing frames of the longer study. The continuous body cleared the self-intersection checks. The full study has 329 frames including holds. |
| Fur | All 116 meshes and hair objects followed Root. The measured anchor error on the flexing coat and face stayed below 0.001 mm in the library poses. |

These tests cover the sampled moves. See the [run review](ottie-run.md#verification) for the checks on the animated stride over moving ground.

## Rebuild the review

Use [the builder](../../Art/Tools/build_ottie_rig.py) to make a fresh draft from the neutral model. Its default output is `.work/rig/draft.blend`. Passing `-- publish` replaces the saved rig, including any later animation edits. Keep your work elsewhere before rebuilding that file.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
"$B" --factory-startup -b Art/Characters/Ottie-Storybook.blend --python-exit-code 1 -P Art/Tools/build_ottie_rig.py
```

The [review renderer](../../Art/Tools/render_ottie_rig.py) uses 48 Cycles samples per still and 24 per moving frame. Run with `-- proof` alone for a smaller sample of every shot. For the six stills and full sequence, run the commands below. The FFmpeg step cuts at the rear bank hold. Use 329 frames for the extended version.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
R=Art/Characters/Ottie-Rig.blend
"$B" --factory-startup --disable-autoexec -b "$R" --python-exit-code 1 -P Art/Tools/render_ottie_rig.py -- sheet reel
printf "file '%s.png'\n" Reach 'Look back' Stride Tuck Bank Slide > .work/rig/sheet/poses.txt
ffmpeg -v error -y -f concat -safe 0 -i .work/rig/sheet/poses.txt -vf "tile=3x2" -frames:v 1 -compression_level 9 -pred mixed Art/Review/Ottie/Rig-poses.png
ffmpeg -v error -y -framerate 24 -start_number 1 -i .work/rig/reel/%04d.png -frames:v 234 -vf "scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p" -c:v libx264 -threads 2 -preset fast -crf 16 -color_primaries bt709 -colorspace bt709 -color_trc bt709 -movflags +faststart -an Art/Review/Ottie/Rig-range.mp4
ffprobe -v error -count_frames -show_entries stream=width,height,pix_fmt,r_frame_rate,nb_read_frames,duration Art/Review/Ottie/Rig-range.mp4
```
