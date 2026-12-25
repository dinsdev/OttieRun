# Ottie Run | Work ledger

## 2026-12-20 | Research and interview

- Started in an empty project directory. Initialized local Git on main. Recorded the [reference study](RESEARCH.md) at `a13bd4c`. Reviewed the launch footage, portrait galleries, original artist's notes, SYBO controls and the Unity case study. A separate research pass checked art claims against primary sources.
- Din requested planning only. Confirmed all four [interview decisions](PRD.md#dins-interview-decisions). The proposed portrait layout, three lanes, distance and local best, six-second recovery window, obstacle spacing and performance target await testing. Ordinary bushes stay at the trail edge so scenery cannot be mistaken for a hazard.
- The original 784 by 1168 [portrait](RESEARCH.md#source-portrait) stays in the adjacent image-assets folder. Preserve that path when moving the repository or restore the same source before Phase 1. No external assets were imported.
- Local inspection found Unity 6000.7.1f1 with iOS support, Blender 5.2.2 and Xcode 27.0. No installs, Unity project, license changes, art generation, signing, builds, external publication or device tests. Device access and signing remain unverified.
- Fresh review exposed three cases now covered by [the plan](PLAN.md). The camera must settle before the first decision, collision counts belong to the whole row, and real obstacle shapes must be tested against timed actions. The [phase checks](PHASES.md#checks) include the commands to resume.

### Verification and handoff

The planning checks passed across six documents. They resolved 59 local references (37 section targets), checked 20 web link formats, parsed three shell examples with `zsh -n`, confirmed five phase entries and all four interview answers, and matched the portrait checksum. The example yields 12 meters of sight distance, 16 meters between rows and six seconds from the first to the fourth row. These are arithmetic checks only. Use `git diff --cached --check` before committing. Record runtime evidence under the owning phase once it exists.

The original planning checkpoint was `f9e6b48`. The following revision supersedes its phase assignments.

## 2026-12-20 | Separate Blender conversations

Din asked to finish Ottie's design and model in one conversation and the 3D world in another before starting game development. This update changes the plan only. No build phase has begun or been accepted.

- [Phase 1](PHASES.md#phase-1) now delivers the finished, editable Ottie model with materials, textures and stills. His measurements give the environment a consistent scale.
- [Phase 2](PHASES.md#phase-2) now delivers a modeled grove with reusable sections, obstacles and a connected trail. Preview it with the Phase 1 model linked read-only. Static views can expose scale and visibility problems. Movement checks remain open until Unity.
- The old Phases 2 through 5 move to 3 through 6. Phase 5 takes Luna's design and modeling, both rigs and animation. Phase 6 integrates the existing grove and verifies the iPhone build. Gameplay decisions and the MVP scope are unchanged.

Verified the six phase assignments, prerequisites, review paths and task entries. Checked local links, section targets, shell syntax and the original portrait checksum. Compared the gameplay rules and acceptance checks against `f9e6b48`. No models or game builds were created or tested in this revision.

**Resume in a new conversation** with `Build Phase 1`. Check the [canonical portrait](RESEARCH.md#source-portrait), read [Ottie's brief](PLAN.md#ottie) and explore the simplified design with Din. Deliver `Art/Characters/Ottie.blend`, the character sheet, still renders and measurements. Stop for review. In a separate conversation, `Build Phase 2` starts the [forest](PLAN.md#grove). Unity begins with `Build Phase 3`.

## 2026-12-20 | Phase 1 concept review

Din asked to start with three 2x2 sheets showing rear idle, run, trip and look back. Used the original portrait and the built-in imagegen tool for [Storybook, Button and Skipper](reviews/phase-1.md). The [prompt set](../Art/Concept/Ottie/prompts.md) records the source path and checksum. The backs are inferred. No direction has been chosen or accepted.

Checked the portrait with `shasum -a 256 ../image-assets/ottie/IMG_2310.JPG` and the three 1254 by 1254 PNGs with `file Art/Concept/Ottie/*.png`. Inspected all twelve poses and compared rear silhouettes using `qlmanage -t -s 192 -o "$(mktemp -d)" Art/Concept/Ottie/*.png`. Storybook's low tail hides a foot. Button's hinges and cheek patches stay visible at small size. These are still concepts. No Blender scene or device test yet.

**Resume Build Phase 1** with Din's direction choice. Refine the face and rear silhouette, then draw the neutral turnaround before modeling. Continue the [review](reviews/phase-1.md) with the editable source, stills and measurements.

## 2026-12-20 | Storybook refinement

Din chose Storybook to explore thicker glasses and a slightly lifted tail. Edited the first sheet with Button as the glasses reference. Saved the [revised grid](../Art/Concept/Ottie/04-storybook-v2.png) and [edit prompt](../Art/Concept/Ottie/prompts.md#storybook-revision). The three original sheets are unchanged.

Compared the four poses at full size and with `qlmanage -t -s 192 -o "$(mktemp -d)" Art/Concept/Ottie/{01-storybook,04-storybook-v2}.png`. The lifted tail exposes both feet and the wider frames remain visible from behind. Resume `Build Phase 1` with Din's [side-by-side review](reviews/phase-1.md#storybook-comparison) before the turnaround. Acceptance remains open.

## 2026-12-20 | Neutral turnaround

Din approved Storybook v2, specifically the glasses, and requested one neutral four-view reference for Blender. Used [v2](../Art/Concept/Ottie/04-storybook-v2.png) with the [turnaround prompts](../Art/Concept/Ottie/prompts.md#neutral-turnaround). Corrected the front view so the tail and crown sweep reverse on the page between front and back. Saved the [final sheet](../Art/Concept/Ottie/05-storybook-v2-turnaround.png) and preserved the action sheets.

Checked all four views visually. Verify size with `sips -g pixelWidth -g pixelHeight Art/Concept/Ottie/05-storybook-v2-turnaround.png`. In each 627 pixel square, a read-only pixel scan found the bottom of the brown silhouette between rows 597 and 599, counting from zero. Heights varied from 582 to 588 pixels. These are approximate guides for alignment.

**Resume Build Phase 1** at the [Blender blockout](reviews/phase-1.md#neutral-turnaround). Keep the v2 frames and the low lifted tail. The sheet is generated reference art. No model, renders or measurements yet. Phase acceptance remains open.

## 2026-12-20 | Editable Ottie and 360 degree review

Din approved the turnaround and requested a Blender model that rotates all the way around. Built [Ottie.blend](../Art/Characters/Ottie.blend) locally with Blender 5.2.2 using the v2 sheet. Chose one continuous torso, limbs and tail, separate face and frame meshes, and four packed UV textures. The character is unrigged. Only the orbit camera moves. The [review](reviews/phase-1.md) records dimensions, renders, differences and [reproduction commands](reviews/phase-1.md#reproduce-the-review).

The first geometry pass exposed a fold in the shoulder loops. Corrected their ordering, smoothed the joints and adjusted the rims to clear the muzzle and nose. Reopened the file and ran the [mesh and orbit checks](reviews/phase-1.md#verification). Both feet meet Z = 0. All 64 parts turned together. All 70 glasses and eye pairs cleared. The 192 pixel chase view shows some heel overlap with the tail at 16 degrees. Check that in motion later.

Inspected seven Cycles stills and sampled the [120-frame turntable](../Art/Review/Ottie/Turntable.mp4) across the full circle. The [USDZ](../Art/Characters/Ottie.usdz) passed strict validation and displayed with materials in Finder. Automated Quick Look dragging was unavailable. Blender verified the actual rotation. No Unity, rigging, forest, device work or publication.

**Resume** with Din's review of the [model](reviews/phase-1.md#orbit-the-model). Phase acceptance is pending. For changes, continue `Build Phase 1`. After approval, `Build Phase 2` in a separate conversation uses the [measurements](reviews/phase-1.md#measurements-for-the-grove) and links the Ottie collection.

## 2026-12-20 | Phase 1 coat study

Din liked the model and requested fur closer to the reference. Kept the approved frames, stance and raised tail from `38c939f`. The [imagegen prompt](../Art/Concept/Ottie/prompts.md#coat-grain) records the source for a grayscale swatch. Bake its strokes into UV color and normal maps for the portable model. Keep the individual Blender hairs separate for close renders. Retain the planned tuft and texture approach for game use.

The first test overexposed the crest and cheeks. Finer hairs, warmer cream, reshaped crown tips and tapered neck tufts brought the silhouette closer to the [turnaround](reviews/phase-1.md#neutral-turnaround). Sampled strand clearance detected four touches at the face. Trimming between control points cleared those contacts. The draft passed the mesh and rotation checks with 74 meshes and 36 editable sets of curves.

**Resume Build Phase 1** with the rear coat, Blender viewport and portable shading comparison. Rebuild the saved model and review files after that pass. Acceptance remains with Din.

## 2026-12-20 | Textured Ottie ready for review

Used the coat study from `647afde`. The [Blender file](../Art/Characters/Ottie.blend) carries the 23 packed images and a separate groom. The [portable model](../Art/Characters/Ottie.usdz) retains some of the longer hairs to soften the silhouette. The first portable test showed crosshatching on the cheeks. The final version leaves short facial fur in the maps and keeps only tapered triangles that contact the lighter mesh. The [review](reviews/phase-1.md#how-the-coat-works) describes the two versions and the [rebuild commands](reviews/phase-1.md#reproduce-the-review).

Reopened the scene, tested keyboard orbit in Material Preview and inspected the neutral stills, [four views](../Art/Review/Ottie/Turnaround.png), [warm portrait](../Art/Review/Ottie/Sunset.png) and [small chase view](../Art/Review/Ottie/Chase.png). The [checks](reviews/phase-1.md#verification) cover all 405,399 roots, attachment and rotation of 110 objects, 70 eyewear and eye pairs, and the borders at 120 camera positions. Sampled the curved hairs between their keys and found no overlap with the frames, eyes or details of the smile. The rendered [turntable](../Art/Review/Ottie/Turntable.mp4) decodes to 120 distinct frames at 1024 × 1024 and 24 fps. The loop has no repeated endpoint.

A clean rebuild reproduced the mesh coordinates, UVs, strand positions, radii, tints and packed images. The final package passed strict ARKit validation, displayed in Quick Look and reimported with 25 textures. All 47,794 portable tips touched the surface. Finder did not accept automated dragging. Tested rotation in Blender and checked additional angles with Apple's USD renderer. The groom is static. Rig deformation and phone performance remain untested. No later phase or remote push.

**Resume** with Din's [Phase 1 review](reviews/phase-1.md#orbit-the-model). Only the design is approved. Use `Build Phase 1` for further changes. After acceptance, `Build Phase 2` in a separate conversation links the character at the [updated scale](reviews/phase-1.md#measurements-for-the-grove).

## 2026-12-20 | Finish Ottie before the grove

Din wants to finish Ottie first and will start a fresh conversation. This supersedes the earlier handoff to Phase 2. The [build guide](PHASES.md#ottie-in-motion) keeps the phase numbers stable and moves Ottie's Blender rig, skinning and actions into Phase 1. Phase 5 still covers Luna and Unity integration. This handoff changes documentation only. No rigging or animation has started.

**Resume with `Build Phase 1`** at [Ottie in motion](PHASES.md#ottie-in-motion). Recheck the [textured model](reviews/phase-1.md#verification) from `be226af` and preserve it as the neutral source. Rig a copy, check fur deformation and glasses clearance, then test a run cycle from the side and behind before the remaining actions. The current turntable moves the camera only. Review the finished character with Din before the grove.

## 2026-12-20 | Phase 1 rig in progress

Din requested the rig so movement can follow later. Work covers the armature, skin, groom attachment, pose controls and deformation tests in a separate `Art/Characters/Ottie-Rig.blend`. Keep the production actions for the animation step. Blender 5.2.2 reopened the neutral source and passed the [model checks](reviews/phase-1.md#verification) for 74 meshes, 405,399 strands and 70 frame and eye pairs. The source Git blob is `cfb1212f76cd403f31677d37ffa985272beba478`.

**Resume** from the original [model](../Art/Characters/Ottie.blend). Fit the joints to its shared limb and tail loops. Check the neutral silhouette, planted soles, paw reach, gaze, rigid frames and full coat through representative poses. Leave the character in neutral for animation.

## 2026-12-20 | Joint fit and motion tests

The [builder](../Art/Tools/build_ottie_rig.py) fits an armature to the approved mesh in a separate working file. The [skin](../Art/Tools/ottie_skin.py) follows the five existing branches across the 1,484-point body cage. Widened the shoulder and haunch transitions to clear folds in the stride and tuck. The arm span falls short of the temples at rest. Mobile shoulders let both paws reach the glasses, then follow the 6 mm lift. Corrected two underside UV caps in the copy because raising the heels revealed orange texture padding.

The original high-resolution coat moved at rest in a test with Blender's standard surface deformation. The [groom binding](../Art/Tools/ottie_fur_binding.py) instead follows each root's subdivided triangle and rotates its original strand with the surface. The closed eyelids and inner smile sit inside the head at rest. Neither the model source nor its 23 packed maps changed.

Ran the draft build and [checks](../Art/Tools/check_ottie_rig.py) with Blender 5.2.2 from the repository root.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
"$B" --factory-startup -b Art/Characters/Ottie.blend --python-exit-code 1 -P Art/Tools/build_ottie_rig.py
"$B" --factory-startup -b .work/rig/draft.blend --python-exit-code 1 -P Art/Tools/check_ottie_rig.py
```

Both skinning methods passed 101 samples each. The checker measured less than 0.001 mm of planted sole drift, 0.647 mm from each mitten to the frame, and less than 0.001 mm of root error on the two flexing surfaces. The 27 gaze and blink combinations passed. All 116 rigged mesh and hair objects followed the ground control. Ruff 0.17.0 passed.

**Resume** from the draft command above. Add visible animator handles, a rest pose and the range samples to the pose shelf. Reopen and test the separate animation file, inspect its renders and document the controls before starting production motion.

## 2026-12-20 | Pose controls and saved library

Built on `2f2ca61`. Shaped and colored 53 handles. The foot adjustment and individual tail joints share the same rig but can stay out of view until needed. The master tail handle follows the tip while its rotation still pivots at the rump. The mode switches on Body now hide the inactive handles on each side. The [builder](../Art/Tools/build_ottie_rig.py) renders its own thumbnails and embeds eleven native pose assets, including neutral. The tilt around the rounded heel uses the measured sole profile. The heel, roll and toe tests kept both soles within 0.137 mm of the ground over 39 samples.

Repeated the [draft commands](#2026-12-20--joint-fit-and-motion-tests), with automatic script execution disabled on reload. The selected-pose experiment exposed a tail property changing type at full sweep. Kept it floating point and checked all 110 joint matrices and custom properties after applying every asset over a different pose. Checked the Pose Mode workspace and thumbnails in a new Blender window. A custom-property reset and initial movement review remain to be documented.

**Resume** with the final movement review, shoulder and leg silhouettes, visible pose shelf and controls guide. Rebuild the separate animation source, check it from disk and produce the review reel. Production actions remain pending.

## 2026-12-20 | Saved animation rig and contact review

Added the [rig](../Art/Characters/Ottie-Rig.blend), a [movement preview](../Art/Review/Ottie/Rig-range.mp4), matched IK and FK controls, soft leg extension, four keying sets and an optional [limb matcher](../Art/Tools/ottie_match.py). Kept the neutral source at Git blob `cfb1212f76cd403f31677d37ffa985272beba478`. The reference file and static USDZ passed their [original checks](reviews/phase-1.md#verification).

The first full build passed the neutral, grooming, skinning and keying tests. The measured maximum joint matrix difference was 0.00000295 through 176 mode changes. In a separate Blender window, clicked Reach, Stride, Blink and Rest, lowered Body by 4 cm over the feet and ran the optional matcher from Scripting. The pose shelf returned to the original joint matrices. Tested 184 more switches outside the poses with less than 0.000036 change.

The extra frame sweep detected chest contact in the slide at frame 271. Split the tuck between chest, neck and head and kept the viewing angle. Rebuilt with the [draft command](#2026-12-20--joint-fit-and-motion-tests). Copied that draft to the animation file, reopened it with automatic script execution disabled and checked all eleven assets, including the revised slide. The complete Preserve Volume pass covered 265 changing samples and 64 holds. Ruff 0.17.0 passed on the ten rig tools.

**Resume** at the review checkpoint. Battery reached 4% during rendering. Stopped the long render after the bank. The 234-frame 1024 × 1024 preview ends on the bank hold at 24 fps and passed full decode. Recheck the revised file with `check_ottie_rig.py` and `check_ottie_rig.py -- reel` using the draft commands with `Art/Characters/Ottie-Rig.blend` as input. Finish the controls guide and sheet using the new slide. Production clips remain pending.

## 2026-12-20 | Rig ready for Din's review

The [posing guide](reviews/ottie-rig.md) covers the rig at `bb56485`, the [six poses](../Art/Review/Ottie/Rig-poses.png), [video](../Art/Review/Ottie/Rig-range.mp4), controls and [reproduction commands](reviews/ottie-rig.md#rebuild-the-review). Rendered the corrected slide for the sheet from the saved file. Inspected the sheet and decoded preview. Its only repeated frames were the seven deliberate holds. The video ends after the bank. The slide, blink and wink are on the pose shelf and in the extended test sequence.

Both [verification passes](reviews/ottie-rig.md#verify-the-rig) succeeded with automatic scripts disabled. Checked the saved file directly and ran the extended sweep on the byte-identical draft, Git blob `7c33ef87a9df38e6d77ad1dd5f1d5e2f755b2d96`. Each skinning method passed 101 range samples and all 265 changing frames. In the planted poses, sole drift peaked at 0.000091 mm. The largest anchor error was 0.000191 mm. The original Blender model and USDZ are unchanged. The pose assets leave the timeline free for production.

**Resume with `Build Phase 1`** at [Ottie in motion, step 2](PHASES.md#ottie-in-motion). Start with the saved rig. Recheck [the source](reviews/phase-1.md#verification) and rig before adding animation. Test a single in-place run against moving ground in profile, then check heel visibility and tail swing at chase size. Record contact frames, frame rate and stride length before tackling the remaining actions. Only the Storybook v2 design has Din's approval. No Unity export, device measurements or remote push.

## 2026-12-20 | In-place run in progress

Din requested animation starting with the in-place run. Work from the saved rig at `bb56485` and preserve both inputs. Test a separate action at 60 fps so the short stance at the proposed 8 m/s has multiple samples. Check the planted sole against moving ground, inspect clearance and the repeated seam, then compare the profile and small chase view. Leave the other actions for the next step.

### Run action and three-quarter preview

Rechecked the source, USDZ and both rig passes in Blender 5.2.2. The neutral and rig Git blobs still match the [rig handoff](#2026-12-20--rig-ready-for-dins-review). Saved [Ottie-Animation.blend](../Art/Characters/Ottie-Animation.blend) separately to keep those baselines intact. The early heel recovery folded the haunch under the tail. Pitched the hips, widened the returning foot arc and delayed the sweep. A fresh review flagged pose switches. Keyed the unused control values once and tested Run after Slide, Reach and Blink.

The [run checker](../Art/Tools/check_ottie_run.py) passed on the draft and the byte-identical saved file with scripts disabled. The [preview](../Art/Review/Ottie/Run.mp4) decodes to 240 frames at 60 fps. One stride covers 3.2 m in 0.4 s. Frames 1 through 4 and 13 through 16 are the left and right stances. Peak sole height error was 0.1379 mm. Each stance accumulated 0.2022 mm of slip over 400 mm. No measured seam error. Both skinning methods passed at quarter frames.

**Resume** with the profile and chase renders. From the project root, use the following commands for a new draft, saved action checks and all three shots. Keep the draft separate from subsequent edits.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
A=Art/Characters/Ottie-Animation.blend
"$B" --factory-startup --disable-autoexec -b Art/Characters/Ottie-Rig.blend --python-exit-code 1 -P Art/Tools/build_ottie_run.py
"$B" --factory-startup --disable-autoexec -b "$A" --python-exit-code 1 -P Art/Tools/check_ottie_run.py
"$B" --factory-startup --disable-autoexec -b "$A" --python-exit-code 1 -P Art/Tools/render_ottie_run.py
```

## 2026-12-20 | Run review and handoff

The [action and first video](reviews/ottie-run.md) are at `a590227`. The [side and rear comparison](../Art/Review/Ottie/Run-contacts.mp4) follows the same stride at full and quarter speed. The [six chase samples](../Art/Review/Ottie/Run-chase.png) use 192 pixels per view. Lowered the chase camera from 16 to 14 degrees to show the feet under the tail. Checked all 24 frames in each view. The forward heel briefly hides behind the body in flight. Both landings remain visible. The [review commands](reviews/ottie-run.md#reproduce-the-review) reproduce the checks, renders and encodes.

Reopened the animation file in a separate Blender window and checked the opening frame and timeline. Material Preview crossed the loop seven times in three seconds and visited all 24 frames across those loops. It skipped frames even with rendering stopped. Use the videos for timing. Decoded both movies and matched downsampled grayscale frames against the Cycles sources. All 240 frames of the run and all 408 frames on each side of the comparison matched the expected pose order, including the four-frame holds in slow motion. Ruff 0.17.0 passed for all three new tools. The two original Blender sources and USDZ are unchanged.

**Resume with `Build Phase 1`** at [Ottie in motion, step 3](PHASES.md#ottie-in-motion) after Din's run review. Start from [Ottie-Animation.blend](../Art/Characters/Ottie-Animation.blend) and preserve Run at 60 fps. Address feedback first, then animate idle and the ready look back with the glasses adjustment. Other actions, forest, Unity and device tests remain pending. Only Din accepts the result. No remote push.

## 2026-12-20 | Idle and Ready in progress

Din liked the movement and requested Idle and Ready. Start at `5cd8e98` with the [animation file](../Art/Characters/Ottie-Animation.blend), Git blob `d4d1f385f74dc154f3a5a2f6192f97a128d5d80b`. Keep the run, neutral model and posing rig intact. Give Idle a breathing loop and Ready a two-paw glasses adjustment, a look back and a grin. Check both actions in Blender, including contacts, expression, coat and framing, and make previews. Leave dodges and other actions for later.

**Resume** from the existing [run handoff](#2026-12-20--run-review-and-handoff). Draft new work under `.work/ready/` before updating the animation file.

### Idle and Ready | Blender checkpoint

Rechecked the [neutral model and USDZ](reviews/phase-1.md#verification), [both rig passes](reviews/ottie-rig.md#verify-the-rig) and the [run](reviews/ottie-run.md#verification) before animating. The new [actions](../Art/Characters/Ottie-Animation.blend) share the pose and velocity at the cut. Both feet stay down. The left paw comes in three frames early and leaves three frames early. The glasses reach 8.6 mm above rest. Ottie notices something over his right shoulder, grins and winks.

A side-by-side inspection caught Run's repeated endpoint on the first Idle frame. A separate lower track keeps all 24 running frames and lets Idle take over cleanly on frame 25. The first camera test flipped Ottie across the screen mid-turn. Replaced the cut with an orbit, increased tail clearance and let the raised paw settle during the grin. The [sheet](../Art/Review/Ottie/Idle-Ready.png) compares scene frames 25, 346 and 444.

Blender 5.2.2 opened the file with automatic scripts disabled. Verified playback across the loop and the switch into and out of strip editing. Material Preview skipped frames during rendering. The [checks](reviews/ottie-ready.md#verification) cover both skinning methods, the full coat and all 504 frames against the individual actions. Compared the twelve original actions, including the Run key coordinates and handles, to the saved source at `5cd8e98`. Rebuilding the [two drafts](reviews/ottie-ready.md#rebuild-a-draft) also reproduced all 16 actions, including two camera actions. The neutral source, separate rig and USDZ are unchanged.

**Resume** with the motion previews. Use [the renderer](../Art/Tools/render_ottie_ready.py) in separate background sessions for `story`, `profile` and `chase`. Pass a first and last scene frame after the shot name to resume a partial render. The [stills commands](reviews/ottie-ready.md#reproduce-the-stills) show the invocation. Use frames 25 through 504 at 60 fps for each view. Render one angle at a time to limit memory use. Inspect the videos and verify the frame order before handoff. Leave acceptance to Din.

### Idle and Ready | Motion preview

Saved the actions and pose sheet at `04be92b`. The [eight-second movie](../Art/Review/Ottie/Idle-Ready.mp4) shows the two breaths, glasses lift, turn and wink. Checked the Idle seam separately before joining the shots. At 4.4 s the camera cuts to the close-up. It then travels around Ottie and leaves him facing the trail. The review camera cuts back to the front on replay.

The [render and encode commands](reviews/ottie-ready.md#reproduce-the-motion-preview) keep the sRGB transfer curve used by the PNGs. Decoded all 480 frames of the 1200 by 1200 movie and checked every presentation timestamp. Each frame matched its own Cycles image more closely than either neighbor at 176 pixels in grayscale. The largest root mean square error was below 0.5 levels out of 255. Inspected the blink, glance, grip, turn, grin and release in the renders and movie.

**Resume** with `profile` and `chase` at frames 25 through 504. Check both halves of the fixed-camera comparison and record the handoff. Din has the movie and Blender file for review.

## 2026-12-20 | Idle and Ready review

The [moving shot](../Art/Review/Ottie/Idle-Ready.mp4) is at `de4d42c`. The [fixed views](../Art/Review/Ottie/Idle-Ready-views.mp4) show the same eight seconds from the side and behind. The feet stay down while the shoulders turn. The tail crosses part of one heel in projection. The lower edges of both heels remain visible at the floor. The [review guide](reviews/ottie-ready.md) gives the times to watch, Blender ranges, checks and [fixed camera commands](reviews/ottie-ready.md#reproduce-the-fixed-views).

Each half of the comparison matched all 480 expected frames, with a maximum root mean square error below 0.7 grayscale levels out of 255 at 176 pixels. Checked the ground contact silhouettes in the original PNGs and the decoded 1152 by 576 movie. At a grayscale threshold of 143, the last dark pixel in three sample columns per heel varied by at most one row. Row 482 of the rear view showed two distinct feet on every frame. The side view showed one continuous footprint at row 498.

Ran the [Run renderer](reviews/ottie-run.md#reproduce-the-review) on the combined file. Compared all 24 fresh poses per angle at 176 pixels in grayscale against the existing movies. All 240 frames of the three-quarter view and all 408 frames on each side of the contact movie matched the intended pose, including the slow holds. The existing movies and character sources stayed unchanged. Ruff 0.17.0 passed for the tools.

**Resume with `Build Phase 1`** at [Ottie in motion, step 3](PHASES.md#ottie-in-motion) after Din's review. Address feedback first, then work on the left and right dodges. Start with [Ottie-Animation.blend](../Art/Characters/Ottie-Animation.blend). Keep Run at 1 through 24, Idle at 25 through 288 and Ready at 289 through 504. Preserve the loop keys outside playback. The tap, sprint transition, Luna, game camera and device tests remain for the later phases. No acceptance recorded and no remote push.

## 2026-12-20 | Left and right dodges in progress

Din requested both dodges. Start at `1758ff2` with [Ottie-Animation.blend](../Art/Characters/Ottie-Animation.blend), Git blob `1a73255d78770b3f6e4500c3f70438b9be7f9f5b`. Keep the existing three clips, the neutral model and the separate rig intact. Work in `.work/dodge/`. Leave the other actions for later.

**Resume** with the [source](reviews/phase-1.md#verification), [rig](reviews/ottie-rig.md#verify-the-rig), [Run](reviews/ottie-run.md#verification) and [Idle and Ready](reviews/ottie-ready.md#verification) checks. Fit a shoulder-led bank and delayed tail to each outside push and inside catch. Test both feet against forward and sideways travel, the transitions to and from Run and the side and rear views.

### Dodge actions | Blender checkpoint

Rechecked the original model, USDZ, both rig passes, Run and Idle and Ready before adding actions. The [combined file](../Art/Characters/Ottie-Animation.blend) now opens at frame 506. Play through 625 for a complete loop. [Dodge Left and Dodge Right](reviews/ottie-dodge.md#play-and-edit) each span 36 frames with 12 intervals of lateral travel inside the gesture. Both rejoin Run on the opposite foot. The toes and heel compensate for the moving ground while Root stays fixed. Keep the controller timing independent of the follow-through.

The first draft overextended the trailing ankle, folded the skin behind it and pinched the tail base. Shortened the lateral reach, opened the ankle angle and shifted the tail bend toward the tip. A second pass delayed the deepest crouch until after contact. The weakest heel sightline improved from 29.3% to 47.6% with the original camera. Compared the two rear silhouettes, the profile and the face in Cycles.

Blender 5.2.2 passed the [dodge checks](reviews/ottie-dodge.md#verification) with scripts disabled on the saved file. Both skinning methods passed 480 samples each. The worst accumulated slip was 0.204 mm per stance. Entering and leaving strip editing preserved the sampled poses. All 16 pre-existing actions matched the original keys, handles and ranges. [Rebuilding from the separate rig](reviews/ottie-dodge.md#rebuild-a-draft) reproduced all 19 actions, including the lane ruler. The neutral model, USDZ and posing rig are unchanged. Ruff 0.17.0 passed.

**Resume** with the [four review views](reviews/ottie-dodge.md#render-the-views). The first renders use the verified draft, byte-identical to the saved animation at Git blob `897611d42d76633e6c45ac442be0d7fa3723bf3f`. Finish the Run and Idle and Ready regression passes, compare the decoded videos with their source frames and leave acceptance to Din.

### Dodge actions | Rear silhouette

The [editable actions](reviews/ottie-dodge.md) are at `fe77546`. Inspected all 36 rear poses per direction and made a [twelve-pose comparison](../Art/Review/Ottie/Dodge-chase.png) from the chase camera. The two rows show matching beats. The tail lags the change of lane and clears the planted heel. Both sets of six poses reproduce identically from the [render commands](reviews/ottie-dodge.md#render-the-views) and the complete 120-frame rear sequence.

**Resume** with the side camera, the comparison movie and the wide shots. The original [Run checks](reviews/ottie-run.md#verification) also passed on the combined file. The first 504 frames matched the Run, Idle and Ready actions in isolation. Complete the remaining Idle and Ready checks before handoff.

### Dodge actions | Contact review

The [rear comparison](../Art/Review/Ottie/Dodge-chase.png) is at `3334de9`. Reopened the saved animation and passed the [Run](reviews/ottie-run.md#verification), [Idle and Ready](reviews/ottie-ready.md#verification) and [dodge](reviews/ottie-dodge.md#verification) checks. Extra coverage for entering and leaving strip editing also passed. The original clips retained their playback, contacts, glasses clearance, hair attachment and camera margins.

Inspected every profile pose of both dodges. Encoded the [synchronized side and rear movie](../Art/Review/Ottie/Dodge-contacts.mp4). The first encode lost its color tags. Setting the transfer, primaries and range at the end of the [filter chain](reviews/ottie-dodge.md#encode-the-contact-review) preserved them. Verified all 600 presentation times and compared each half with its expected Cycles source at 176 pixels square in grayscale. The largest root mean square error was 0.877 levels out of 255. Every decoded frame matched its intended pose more closely than either neighbor, including the four-frame holds.

**Resume** with the [lanes and front renders](reviews/ottie-dodge.md#render-the-views) at 240 images each. Show full-speed travel from behind, then both angles with the half-frame poses. Verify the replay order and leave acceptance to Din.

## 2026-12-20 | Dodge review and handoff

The [actions](reviews/ottie-dodge.md#play-and-edit) are at `fe77546`, the [rear comparison](../Art/Review/Ottie/Dodge-chase.png) at `3334de9` and the [contact movie](../Art/Review/Ottie/Dodge-contacts.mp4) at `7c2b311`. Finished the [lane changes](../Art/Review/Ottie/Dodge.mp4) with 240 Cycles renders per angle. The [encode](reviews/ottie-dodge.md#encode-the-lane-changes) plays two seconds from behind at full speed, four seconds from the front at half speed and four seconds from behind at half speed. Inspected both glances through the glasses, the shoulder lean, heel catches and tail swing.

Verified all 600 presentation times and source poses. At 352 by 176 pixels the largest root mean square error was below 0.836 grayscale levels out of 255. At 384 by 192 pixels the center of the silhouette crossed the middle of the shot once in each direction in every pass. The [saved animation](../Art/Characters/Ottie-Animation.blend) matched the rendered draft byte for byte. The complete [dodge checks](reviews/ottie-dodge.md#verification) passed again with strip editing enabled in the test. Re-rendered frames 288 and 289 through the [Idle and Ready renderer](reviews/ottie-ready.md#reproduce-the-motion-preview) and compared the camera cut with the existing movie. Both frames matched within 0.69 grayscale levels at 176 pixels square.

**Resume with `Build Phase 1`** at [Ottie in motion, step 3](PHASES.md#ottie-in-motion). Address Din's feedback, then start jump and landing from the saved animation. Preserve frames 1 through 625 and the closing keys, including frame 626. The 0.20 s lane crossing sits inside a 0.60 s action. Swipe timing, entry on either foot and reversals still need Unity tests. No acceptance recorded and no remote push.

## 2026-12-20 | Jump and landing in progress

Din requested jump and landing. Start from `8ec2e2f` with the [saved animation](../Art/Characters/Ottie-Animation.blend), Git blob `897611d42d76633e6c45ac442be0d7fa3723bf3f`. Preserve the earlier actions and timeline through the closing key at 626. Keep the model, USDZ and posing rig unchanged. Leave slide and later actions for separate work.

**Resume** with the [Phase 1 checks](PHASES.md#ottie-in-motion). Build under `.work/jump/`. Check the tuck, heel catch, compression and transition back to Run against moving ground. Verify the coat, glasses and tail from the side and behind.

### Jump and landing | Blender checkpoint

Rechecked the neutral model, USDZ, rig, reel, Run, Idle, Ready and both dodges. The [animation](../Art/Characters/Ottie-Animation.blend) opens on the 106-frame loop at 627. The right toes push off at 660. The left heel lands at 703 and the hips sink 6.9 cm. The 43 intervals in the air approximate the [proposed 0.72 seconds](PLAN.md#controls-before-animation). The 42 cm bar is a Studio reference. Leave the forest and gameplay measurements for later phases.

The first draft pinched the skin at both ankles and missed the leading heel target by 1.4 mm before contact. Lowered the folded feet during compression and shortened the reach. Raised the tail through the tuck to expose both heels in the rear view. Retimed the six joints to bring the tail tip back into the running swing without a snap. Switched to Ottie's left side for the landing study.

Blender 5.2.2 LTS passed the [jump checks](reviews/ottie-jump.md#verification) with automatic scripts disabled. Both skinning methods passed 424 samples. The 19 original actions matched the source keys and handles. Controls and deform matrices matched exactly across the first 626 frames and all camera assignments agreed. [Rebuilding from the separate rig](reviews/ottie-jump.md#rebuild-a-draft) reproduced all 21 actions. Ruff 0.17.0 passed.

**Resume** with the [render commands](reviews/ottie-jump.md#render-the-views). The draft and saved animation share Git blob `c1028c81f45c72a814d617967132286102f485cf`. Finish the four clip checks on the saved file and the two full-speed and slow-motion movies. Verify every decoded pose before handoff. Leave acceptance to Din.

### Jump and landing | Apex

All four [clip checks](reviews/ottie-jump.md#verification) passed on the saved animation from `2921a27`. The [apex still](../Art/Review/Ottie/Jump.png) is the 1280 by 1280 Cycles output from scene frame 681.5. The toes, raised tail, eyes and both glasses rims stay in frame. Verified the copy against `.work/jump/leap/0110.png`.

**Resume** with the [four views](reviews/ottie-jump.md#render-the-views). Finish the full-speed and half-speed replay, then the synchronized full-speed and quarter-speed views and the side and rear pose comparison. Check the decoded frames against the renders.

### Jump and landing | Short loop

Added a [small repeating preview](../Art/Review/Ottie/Jump-loop.webp) so the complete jump plays in the README. The [replay script](reviews/ottie-jump.md#make-and-check-the-replays) reproduced the WebP byte for byte from the 212 three-quarter renders. Checked all 53 decoded poses and their timestamps at 30 fps. A deliberate one-frame shift in a short test sequence failed the ordering check as intended. Both movie layouts passed short encoding tests.

**Resume** with the full front renders. Make and check `Jump.mp4` using `jump`, then `Jump-contacts.mp4` and `Jump-poses.png` using `contacts` after both remaining views finish. Recheck the earlier preview renderers on the new animation.

### Jump and landing | Motion preview

Made the [full-speed jump and half-speed replays](../Art/Review/Ottie/Jump.mp4) from 212 new three-quarter renders and 212 front renders. Each replay uses fresh half-frame poses. The [movie check](reviews/ottie-jump.md#make-and-check-the-replays) matched every decoded pose to its source and all 530 timestamps to 60 fps. Inspected both cuts, the tuck, heel strike, compression, rebound and closing stride. The left heel touches down at 4.30 seconds from the front and 7.83 seconds in the final three-quarter replay.

**Resume** with the 424 profile and 424 chase renders. Make the [side and rear review](reviews/ottie-jump.md#make-and-check-the-replays) using `contacts`. Verify the earlier preview renderers and leave acceptance to Din.

## 2026-12-20 | Jump and landing review and handoff

The [editable actions](reviews/ottie-jump.md#play-and-edit) are at `2921a27`, the [apex](../Art/Review/Ottie/Jump.png) at `ce17085`, the [loop](../Art/Review/Ottie/Jump-loop.webp) at `2856703` and the [jump movie](../Art/Review/Ottie/Jump.mp4) at `08658f4`. Made the [side and rear replay](../Art/Review/Ottie/Jump-contacts.mp4) from 424 renders per camera. The [eight poses](../Art/Review/Ottie/Jump-poses.png) show both heels below the tail at the apex and the change in height from left heel contact to compression.

The [replay checks](reviews/ottie-jump.md#make-and-check-the-replays) matched all 530 timestamps and the source poses in each movie, including both halves of the contact replay. At 192 pixels square per view the largest root mean square error was 0.575 grayscale levels out of 255. All 16 images on the pose sheet matched the selected source frames. The centers of the orange marks in the side renders stayed within 0.1 pixel of the 8 m/s path at 13 samples per stance. Inspected the coat, glasses, tail, foot roll and return to Run.

Re-rendered scene frames 288 and 289 with the [Idle and Ready renderer](reviews/ottie-ready.md#reproduce-the-motion-preview) and chase outputs 36 and 37 with the [dodge renderer](reviews/ottie-dodge.md). All four matched the earlier movies within 0.64 grayscale levels RMS at 192 pixels. The [animation](../Art/Characters/Ottie-Animation.blend) and rendered draft matched byte for byte. The neutral model, USDZ and separate rig remain unchanged.

**Resume with `Build Phase 1`** at [Ottie in motion, step 3](PHASES.md#ottie-in-motion). Address Din's feedback, then work on the feet-first slide. Preserve the actions through 732 and the closing key at 733. The jump uses 0.717 seconds in the air. Check log clearance, swipe response, steering and entry from either foot in Unity later. Din's acceptance is pending. No push.

## 2026-12-20 | Feet-first slide in progress

Din requested the feet-first slide in [Phase 1, step 3](PHASES.md#ottie-in-motion). Start from `2476101` and the [animation](../Art/Characters/Ottie-Animation.blend) at Git blob `c1028c81f45c72a814d617967132286102f485cf`. Keep frames 1 through 733, the earlier actions, the posing rig, USDZ and neutral character intact. Leave trip, recovery and the tag for separate work.

**Resume** with the prerequisite checks and draft in `.work/slide/`. Measure the proposed 0.62 s slide against moving ground and a Studio clearance reference. Inspect the heels, haunches, tail, glasses and return to Run from the side and behind before handing off to Din.

### Slide | Running transitions

Moved the key and strip handling shared by Jump and Slide to [ottie_motion.py](../Art/Tools/ottie_motion.py). This keeps Run's original Bézier handles at the cuts. Ran the [draft rebuild](reviews/ottie-jump.md#rebuild-a-draft) from the posing rig. Compared the result with the input animation. All 21 actions, key coordinates, handles, four tracks, 25 markers and camera assignments matched. The maximum change across the first 733 frames of controls and deform matrices was zero.

**Resume** with the remaining motion checks and the new slide. Use a fixed Root and animate the IK targets for the heels. The shelf pose lifts Root between poses and only supplies a reference for the lean.

### Slide | Blender action and first still

Rechecked the model, USDZ, rig, full pose reel, Run, Idle, Ready, both dodges, Jump and Landing before adding a new strip. Decoded the earlier MP4s with ffprobe. Built the [new action](reviews/ottie-slide.md#play-and-edit) from the saved animation. The [preview](../Art/Characters/Ottie-Animation.blend) opens at 734. Slide spans 752 through 823 with its closing key at 824. Frame 830 closes the complete preview.

The first swing dragged a toe and the recovery folded the ankle. Lifted the right foot and opened the returning left ankle. Adjusted the knee poles, leg extension and low pose until the haunches and tail cleared the floor. Widened the shot to keep the tail in frame and lowered the viewing angle to show daylight between the glasses and the bar. The [still](../Art/Review/Ottie/Slide.png) shows scene frame 796.

Blender 5.2.2 LTS passed the [slide checks](reviews/ottie-slide.md#verification) on the draft with automatic scripts disabled. The saved copy matches the draft at Git blob `7bdfc44e6c03013c94f73c859b0c96f1a216f5fd`. All previous action keys and handles, tracks, markers, controls, deform matrices and cameras through frame 733 matched the input. The [rebuild from the separate rig](reviews/ottie-slide.md#rebuild-a-draft) reproduced all 22 actions, five tracks, 33 markers and 830 evaluated frames.

Reopened the saved animation with the [slide checker](reviews/ottie-slide.md#verification). Both skinning methods passed 384 samples. The overhead bar cleared the mesh by at least 9.1 cm and the conservative hair envelope by 6.37 cm. The character stayed below 98 cm from frame 778 through 804. The left heel glided for 37 intervals from 775 to 812. The bar and low interval are studio measurements.

**Resume** with the [four views](reviews/ottie-slide.md#render-the-views) in `.work/slide/`. Continue from the first missing index in each sequence. Finish the earlier clip checks on the saved file and confirm the renderers reproduce the expected views. The running approach and follow-through are separate from the proposed 0.62 s glide. Leave acceptance to Din.

### Slide | Short loop

Run, Idle and Ready, both dodges, Jump and Landing, and Slide passed their [checks](reviews/ottie-slide.md#verification) on the saved file at `669945d`. Used output 125 of the 192 three-quarter renders for the [still](../Art/Review/Ottie/Slide.png). Checked the drop, glide, right heel catch and closing stride in the [1.6 s loop](../Art/Review/Ottie/Slide-loop.webp). All 48 WebP frames matched their source poses and 30 fps timestamps.

Jump and Slide now share the [replay tools](reviews/ottie-slide.md#make-and-check-the-replays). On a short fixture, both movie layouts and the WebP matched the prior Jump encoder byte for byte. The frame check rejected a deliberately shifted sequence.

**Resume** after the 192 front renders with `review_ottie_slide.py slide`. Run `contacts` after the 384 renders per side and rear view. Check the moving marks, both movies, pose sheet and earlier renderers before handoff.

### Slide | Motion preview

Made the [eight-second movie](../Art/Review/Ottie/Slide.mp4) from 192 three-quarter and 192 front renders. The full-speed pass lasts 1.60 seconds. Both half-speed passes use fresh half-frame poses. Left the bar out of the front view to show the face and both soles. Inspected the cuts, heel contacts, lean, expression and recovery.

The [movie checks](reviews/ottie-slide.md#make-and-check-the-replays) matched all 480 poses and timestamps at 60 fps. At 192 pixels square, the largest root mean square error was 0.646 grayscale levels out of 255. The copied file decoded without errors.

**Resume** with the profile and chase renders. Check the orange marks against the 8 m/s ground speed, then run `review_ottie_slide.py contacts`. Compare the earlier renderers to their movies before handoff.

## 2026-12-20 | Feet-first slide review and handoff

The [editable action](reviews/ottie-slide.md#play-and-edit) is at `669945d`, the [loop](../Art/Review/Ottie/Slide-loop.webp) and [still](../Art/Review/Ottie/Slide.png) at `5295308` and the [movie](../Art/Review/Ottie/Slide.mp4) at `b1ac162`. Made the [side and rear replay](../Art/Review/Ottie/Slide-contacts.mp4) from 384 renders per view. The [pose sheet](../Art/Review/Ottie/Slide-poses.png) shows the drop, heel glide, bar pass and right step out. The reclining body hides the soles from behind. Watch the glasses above the ears and the tail swing in that view.

The [replay checks](reviews/ottie-slide.md#make-and-check-the-replays) matched all 480 timestamps in each movie and both views of all eight poses. The largest grayscale error in either movie was 0.682 levels RMS out of 255 at 192 pixels square per view. The orange mark centers in the side renders followed the projected 8 m/s path within 0.048 pixel across 65 samples. In the 192 pixel side replay, five to six rows of background separated Ottie from the bar throughout frames 791 to 798.

Re-rendered [Idle and Ready](reviews/ottie-ready.md#reproduce-the-motion-preview) frames 288 and 289, [dodge](reviews/ottie-dodge.md) chase outputs 36 and 37, and [jump](reviews/ottie-jump.md#render-the-views) leap outputs 109 and 110 and profile outputs 305 and 306. All eight matched the earlier movies within 0.638 grayscale levels RMS at 192 pixels square. The saved animation matched the rendered draft byte for byte. The neutral model, USDZ and posing rig remain unchanged.

**Resume with `Build Phase 1`** at [Ottie in motion, step 3](PHASES.md#ottie-in-motion). Address Din's feedback, then work on trip and recovery before the tag reaction. Start from [Ottie-Animation.blend](../Art/Characters/Ottie-Animation.blend), preserve frames 1 through 829 and keep the closing pose at 830. The left heel glides for 0.617 s. The 0.43 s below the 98 cm Studio bar is a separate measurement. Test the actual branch, swipe window, entry on either foot and steering in Unity later. Din's acceptance is pending. No push.

## 2026-12-21 | Trip and recovery ready for review

Din requested the trip and recovery in [Phase 1, step 3](PHASES.md#ottie-in-motion). Start from `810e8f2` and [Ottie-Animation.blend](../Art/Characters/Ottie-Animation.blend) at Git blob `7bdfc44e6c03013c94f73c859b0c96f1a216f5fd`. Preserve frames 1 through 830, the neutral model, USDZ and separate rig. Leave the tag for a separate request.

**Resume** with the prerequisite checks and the draft under `.work/trip/`. Test the trip, balance steps and return to Run over 8 m/s ground. Inspect the coat, frames, paws and tail in motion from the side and behind.

### Trip | Running steps and preview selection

Shared the heel roll and airborne ankle path between Jump, Slide and the upcoming scramble in [ottie_motion.py](../Art/Tools/ottie_motion.py). The [preview selector](../Art/Tools/ottie_preview.py) replaces the increasing number of calls needed to reach earlier clips. It checks each range and camera in a fresh Blender background session. Tested all four previews and confirmed that it rejected a changed start frame. Run keeps its separate cyclic playback test.

Rebuilt the [timeline through Slide](reviews/ottie-slide.md#rebuild-a-draft) from the posing rig. All 22 actions matched the input keys, handles and ranges. Five tracks, 33 markers, all cameras and all controls and deform matrices matched through frame 830. Ruff 0.17.0 passed. The neutral file, strict ARKit validation, Blender USDZ reimport, rig, 329-frame pose reel and Run passed. Decoded all 12 earlier movies with ffprobe.

**Resume** with the remaining motion checks, then build from the saved animation in a fresh session. Start the preview at 831. Use the right foot twice around the missed left step and space the subsequent footfalls progressively farther apart.

### Trip | Ground timing and motion checks

The [Idle and Ready](reviews/ottie-ready.md#verification), [dodge](reviews/ottie-dodge.md#verification), [jump](reviews/ottie-jump.md#verification) and [slide](reviews/ottie-slide.md#verification) checks passed on the saved animation before adding Trip and Recovery. The [shared motion checks](../Art/Tools/check_ottie_motion.py) compare strip edits and action boundaries, verify the review camera, test strand attachment and measure heel visibility. Both Jump and Slide passed after the extraction.

The [moving ruler](../Art/Tools/render_ottie_motion.py) now takes intermediate heel strikes so its orange marks can follow the irregular recovery. Compared the earlier Jump and Slide rulers in Blender. Both retained all 98 faces, vertices, material indices and sampled transforms. The nine new marks line up with frames 837, 849, 861, 875, 882, 890, 899, 909 and 921.

**Resume** with the draft in `.work/trip/animation.blend`. The left toe grazes the bar at 865 and the right foot catches Ottie at 875. Check both skinning methods at the two quick knee bends and inspect the replays before handoff.

### Trip | Editable actions

Saved [Trip and Recovery](reviews/ottie-trip.md#play-and-edit) after Slide in [Ottie-Animation.blend](../Art/Characters/Ottie-Animation.blend). The new preview spans 831 through 926, with the closing pose at 927. The left toes graze the Studio bar at 865. A second right footfall at 875 makes the missed left step visible. Subsequent steps come 7, 8, 9, 10 and 12 frames apart. The normal stride resumes at 921. Keep the chase timer independent of this motion.

The [trip checks](reviews/ottie-trip.md#verification) passed on the draft. Adjusted the ankle arcs to keep both skinning modes clear through the quick knee bends. All nine footfalls matched their orange marks within 0.002 mm. Moving the left target 3 mm in memory made the check fail at 882. The saved file matches the checked draft byte for byte. Compared with the input at `810e8f2`, all 22 earlier actions retained their keys, handles and ranges. The five earlier tracks, 33 markers, controls, deform matrices and cameras matched through 830. All five preview selections passed after reopening. The neutral model, USDZ and separate rig are unchanged.

**Resume** with the [render and replay checks](reviews/ottie-trip.md#render-the-views). Compare the snag and catch in the side and rear views. Leave the tag reaction for the next request.

### Trip | First playback

The [actions](reviews/ottie-trip.md) are at `eeec417`. Rendered [frame 873](../Art/Review/Ottie/Trip.png) at 1280 pixels with 36 samples. The [short loop](../Art/Review/Ottie/Trip-loop.webp) uses every other frame of a 768 pixel render at 60 fps. It plays for 1.60 seconds. Compared all 48 decoded frames with the source. The largest grayscale error was 0.753 levels RMS out of 255 at 192 pixels. The bar passes behind the left foot before the right heel lands. The short steps settle back to the normal gait.

**Resume** with the front, side and rear views. Keep the native 60 fps renders separate from half and quarter frame renders so the timing checks can detect a missing frame in either set.

### Trip | Four views at native speed

Rebuilt [Trip and Recovery from the posing rig](reviews/ottie-trip.md#rebuild-a-draft). All 24 actions, six tracks and 43 markers matched. The same cameras, controls and deform matrices appeared through frame 927. The [short loop and still](reviews/ottie-trip.md) are at `62bff33`.

Added a [quick review](reviews/ottie-trip.md#render-the-views) for testing changes to the timing. Each camera renders 96 poses at 60 fps. Fresh renders of the snag, reach, heel catch and flinch matched the corresponding source frames within 0.034 grayscale levels RMS at 192 pixels square. Compared the orange mark positions in the side renders against 8 m/s ground travel. All 122 complete marks were within 0.084 pixel of the projected centers using the left and right edge coverage.

The [first movie](../Art/Review/Ottie/Trip.mp4) and [side and rear replay](../Art/Review/Ottie/Trip-contacts.mp4) both passed all 480 timestamps at 60 fps. The slow portions hold each rendered pose for two or four frames. All 16 tiles of the [pose sheet](../Art/Review/Ottie/Trip-poses.png) matched. The largest movie error across the four views was 0.918 grayscale levels RMS out of 255 at 192 pixels square.

**Resume** with the full [render and replay checks](reviews/ottie-trip.md#render-the-views) without `--quick`. Check the earlier animation scripts on the saved file and compare sample renders with the prior movies before handoff.

### Trip | Coat clearance

The four native views are at `7489c49`. In a fresh session, checked the saved Layout and Animation cameras, the two editable strips, the embedded guide and all ten new markers. The bar was visible at the snag and absent in the older previews. Swapping the two frames at the snag in memory made the replay comparison fail at the expected index.

A box around the strands included empty space near the low bar. Projecting each strand along its own radial direction separated it from the cylinder. The [trip checker](../Art/Tools/check_ottie_trip.py) now bounds the curved handles and thickness. Raising the bar by 8 mm in memory triggered a failure at 866.875. The saved animation is unchanged.

The full [trip check](reviews/ottie-trip.md#verification) passed on [Ottie-Animation.blend](../Art/Characters/Ottie-Animation.blend). The smallest lower bound on strand clearance was 5.695 mm at 866.875 across 177 samples. A denser check between 866 and 867 at 32 samples per frame found a lower bound of 5.584 mm at 866.90625. The largest hair anchor error through the preview was 0.000223 mm.

**Resume** with the earlier clip checks and render comparisons. Full resolution output is under `.work/trip/`. Use [the renderer](reviews/ottie-trip.md#render-the-views) without `--quick` to resume a partial shot. Check and replace the preview movies only after the corresponding renders are complete.

### Trip | Ground and camera in the earlier dodges

The [strand check](reviews/ottie-trip.md#verification) is at `26a177b`. The saved animation passed Run and Idle and Ready. Compared new renders with the earlier movies at the Idle and Ready cut, the dodge from behind and both angles of Jump and Slide. All 12 matched within 0.650 grayscale levels RMS at 192 pixels square.

The full dodge check stopped at the left crossing. Repeated the quarter-frame samples in a fresh session against the input at `810e8f2`. The Studio ground and camera occasionally kept the previous sample even though the keyed X channel read correctly. In the old file two of 490 samples differed, by up to 59.5 mm on the ground. Tried driving the forward motion on Delta Location Y to leave the keyed Location X independent. In memory and after saving a draft, all 980 repeated crossing samples agreed with the ground curves and the intended camera positions.

The draft retains all 24 actions, handles and key times, six tracks, 43 markers and 927 camera selections. All controls and deform matrices still match. At 384 quarter-frame samples from 831 through 926.75, the evaluated character vertices, controls, deform matrices, camera and visible Studio transforms matched the file used for the three-quarter render. The ten new profile, chase and wide renders of both dodges matched the original movies within 0.697 grayscale levels RMS out of 255 at 192 pixels high.

Saved the [ground guide fix](reviews/ottie-dodge.md#verification) in the animation file. The [dodge builder](../Art/Tools/build_ottie_dodge.py) separates the two channels. The profile renderer reads the ground's world position. The checker also compares the evaluated belt, lane and camera positions against the intended motion every quarter frame. Both original and added checks passed. A rebuild from the separate rig preserved all keys and passed another 490 crossing samples. Jump and Slide passed on the timeline with Trip and Recovery.

**Resume** with the final six checks on the saved file at Git blob `d8469e5601a2d4b60b00456b20ce5acc2ddc6e5d`. Finish the [full resolution replays](reviews/ottie-trip.md#render-the-views) without `--quick`. The first camera used the same visible scene with the earlier hidden dodge guide. Compare its renders with the other three views and the native preview.

### Trip | Full three-quarter view

The saved animation is at `2ac6aec`. Rendered 192 images at 1280 pixels square. Compared all 96 whole-frame poses against the first preview. Each matched its own frame more closely than either neighbor. The [still](../Art/Review/Ottie/Trip.png) matched output 85 within 0.037 grayscale levels RMS at 192 pixels square. Remade the [loop](../Art/Review/Ottie/Trip-loop.webp) from every fourth image. It passed all 48 timestamps and poses with a peak error of 0.768 grayscale levels RMS out of 255. The copied loop decoded cleanly.

**Resume** with the front view, then run `review_ottie_trip.py trip` for the [movie](reviews/ottie-trip.md#make-and-check-the-replays). The saved file passed Trip and Run in fresh sessions. Finish the remaining clip checks and the two contact views.

### Trip | Saved timeline verification

All six [motion checks](reviews/ottie-trip.md#verification) passed in fresh background sessions on the saved animation at `2ac6aec`. This includes the original lane crossing, both axes of the moving guide and camera tracking. The separate rig, neutral file and USDZ match `810e8f2`. The current [short loop](../Art/Review/Ottie/Trip-loop.webp) is at `a8f2bc4`.

The full front render shows the eyes dropping to the snag, the squeeze as the knees compress and the gaze lifting again on the first left catch. The glasses stay with the head. **Resume** with the [trip movie](reviews/ottie-trip.md#make-and-check-the-replays) when all 192 front renders are ready. Then compare the two 384-image contact views with the corresponding native poses.

### Trip | Full movie

The [movie](../Art/Review/Ottie/Trip.mp4) now uses 192 three-quarter and 192 front renders, each at 1280 pixels with 36 samples. The 96 frames at running speed lead into two half-speed replays. Compared all 96 whole frames in each view with the initial previews. Each matched its own pose more closely than either adjacent pose. Inspected the toe catch, right heel reach, blink and the two camera changes in the decoded movie.

The [movie checks](reviews/ottie-trip.md#make-and-check-the-replays) matched all 480 poses and timestamps over eight seconds at 60 fps. The largest grayscale error at 192 pixels square was 0.555 levels RMS out of 255. The copied file decoded cleanly.

**Resume** with the 384 renders each for profile and chase. Compare the orange positions against the 8 m/s belt and the earlier pose sheet. Run `review_ottie_trip.py contacts` and check both sides of the full replay before handoff.

### Trip | Ground marks in profile

The [full movie](../Art/Review/Ottie/Trip.mp4) is at `6507145`. The 384 profile renders showed the left toes brushing the green bar at 865 and the same right heel landing at 861 and 875. Each of the 96 whole-frame renders matched the corresponding native preview more closely than either neighbor.

Measured both edges of the orange marks in the near row, allowing for the local floor color and shadow. Across 499 complete mark observations, the largest difference from the projected 8 m/s path was 0.063 pixel at 896 pixels square.

### Trip | Full side and rear replay and handoff

The [editable animation](../Art/Characters/Ottie-Animation.blend) and corrected Studio guide are at `2ac6aec`. The [loop](../Art/Review/Ottie/Trip-loop.webp) is at `a8f2bc4` and the [full movie](../Art/Review/Ottie/Trip.mp4) at `6507145`. The [side and rear replay](../Art/Review/Ottie/Trip-contacts.mp4) pairs 384 renders per view. The [pose sheet](../Art/Review/Ottie/Trip-poses.png) shows eight moments from both angles. From behind, the tail sweeps across the back as the right heel catches. The side view separates the left toe graze from the first ground contact.

Ran the [replay checks](reviews/ottie-trip.md#make-and-check-the-replays) on the finished files. Both movies passed all 480 timestamps and poses at 60 fps. The maximum error in either movie was 0.635 grayscale levels RMS out of 255 at 192 pixels square per view. All 16 tiles matched the full renders and the intended poses in the earlier sheet. Both movies, both PNGs and the loop decoded without errors. The [motion checks](reviews/ottie-trip.md#verification) passed on the saved file, including the earlier actions. Ruff 0.17.0 and the local document links passed.

**Resume with `Build Phase 1`** at [Ottie in motion, step 3](PHASES.md#ottie-in-motion). Address Din's feedback, then animate the tag reaction in the [animation file](../Art/Characters/Ottie-Animation.blend). Preserve frames 1 through 926 and the closing key at 927. The 9 cm Studio bar is a practice cue. Test the real log, entry on either foot and steering in Unity later. The 0.933 s return to stride is independent of the six-second chase window. Din's acceptance is pending. No push.

## 2026-12-21 | Tag reaction in progress

Din requested the final [Phase 1 action](PHASES.md#ottie-in-motion). Start at `6fc7faa`. Preserve the neutral source, USDZ, posing rig and the animation through the closing key at 927. Mark a tap on the right shoulder for Luna to match in Phase 5. Give Ottie a sharp blink, raised paws and a bounce through the tail. Let the eyes lead a turn over the shoulder, then finish with a sheepish grin and a one-paw adjustment of the glasses.

**Resume** with the source, rig and six animation checks from the [last review](reviews/ottie-trip.md#verification). Work in `.work/tag/`. Verify the run transition, braking steps, planted feet, grip, glasses and fur. Inspect the poses from the side and behind and compare the earlier timeline before saving. Leave acceptance to Din.

### Tag | Earlier poses and the review floor

The neutral and USDZ checks, strict ARKit validation, turntable probe, both rig checks, Run, Idle and Ready, Dodges, Jump and Landing and Slide passed. A [rebuild from the rig](reviews/ottie-trip.md#rebuild-a-draft) matched all 24 actions, 17,610 keys and handles, six tracks, 43 markers and 23 packed maps at `6fc7faa`. Across frames 1 through 927 the controls, deform matrices, camera selections, camera transforms and visible Studio transforms matched exactly. A test change to one Run handle failed the comparison.

Separated the [floor marks and render ranges](../Art/Tools/render_ottie_motion.py) from the fixed 8 m/s motion so the last steps can slow down. Compared the old and new Jump, Slide and Trip rulers. Geometry, materials and all 1,195 quarter-frame transforms including the closing keys matched. Rendered Jump profile 221, Slide three-quarter 81 and Trip profile 137 with the full review settings. The maximum difference from the same movie frames was 0.591 grayscale levels RMS out of 255 at 192 pixels square.

**Resume** after the [Trip and Recovery check](reviews/ottie-trip.md#verification) on the input. Use `Art/Tools/build_ottie_tag.py` with the saved animation to produce `.work/tag/animation.blend`. Review the right shoulder, both foot plants, the eye line over the shoulder and the grip before replacing the saved animation.

### Tag | Acting and timing preview

The input Trip and Recovery check passed. Continued from `2846072`. Added [Tag](reviews/ottie-tag.md) after the previous closing key. The [animation](../Art/Characters/Ottie-Animation.blend) opens at 928. At 946 the left heel takes the next step and the right shoulder takes the tap. The eyes shut, the paws fly up and the tail bounces as the steps shorten. The gaze leads a turn over the right shoulder. A glance down gives the grin a beat before the one-paw callback to Ready. The last pose holds at 1108 so gameplay can wait for retry.

- The earlier mouth still looked like a cheer when open. A keyed Gasp control draws in the corners and rounds the opening in this animation copy. Removed the default driver mapping points because they snapped near-endpoint values in three subframes. The four shapes followed the property at all 297 quarter-frame samples. All 5,320 mouth vertices matched the input at every frame from 1 through 927.
- Adjusted the braking toes, cheek clearance and one-handed grip after testing both skinning methods. The [Tag checks](reviews/ottie-tag.md#verification) passed on the draft. Peak slip was 0.203 mm. The planted feet drifted less than 0.001 mm. The temple gap stayed within 0.65 mm. A 6 mm test offset to the shoulder triggered the expected collision at 1056. No test offsets were saved.
- The [rebuild from the rig](reviews/ottie-tag.md#rebuild-a-draft) matched all 26 actions, 4,414 curves, 19,641 keys and handles, seven tracks, 56 markers, 23 packed maps and 18 cameras. Controls, Gasp values, deform matrices, studio transforms and camera selection matched at all 1,108 whole frames. The same comparison through 927 against `6fc7faa` found no change to the earlier motion. The neutral model, unkeyed rig and USDZ matched their Git blobs. Both Blender workspaces opened on the Tag camera. Saved the checked draft as the animation file and compared the files byte for byte.
- Inspected the approach, blink, rebound, turn, grip and release in the orbit, side and rear renders. The first WebP carried parts of the old backdrop through the camera move. Encoding independent frames for Tag kept the existing error limit. The [timing preview](../Art/Review/Ottie/Tag-loop.webp) passed all 90 positions and timestamps over three seconds. Peak RMS error was 0.697 grayscale levels out of 255 at 192 pixels square. Reproduce it with the [render command](reviews/ottie-tag.md#render-the-views) using `-- tag --quick` and the [review command](reviews/ottie-tag.md#make-and-check-the-replays) using `loop --quick`.

**Resume** with the [seven motion checks](reviews/ottie-tag.md#verification) on the saved file and the full renders in `.work/tag/`. Finish the close-up, side and rear reviews, verify the movies, still, pose sheet and full loop, and update the Phase 1 handoff. The [shoulder coordinates](reviews/ottie-tag.md#timing-for-integration) give Luna a target for Phase 5. No Luna model, gameplay or forest in this change. Din's acceptance is pending.

### Tag | Motion review in progress

The [editable Tag action](reviews/ottie-tag.md) and the first three-second preview are at `1d1d540`. The complete Tag check passed again after reopening that saved file. The revised close-ups keep the second eye visible during the adjustment. All 900 frames and timestamps in the 768-pixel timing movie matched the source poses. Reproduce with the [quick options](reviews/ottie-tag.md#make-and-check-the-replays) for `tag` and `front`, then `tag --quick`.

Cut a [Phase 1 reel](reviews/phase-1.md#motion-previews) to compare Ready with Tag at running speed. The first cut uses the timing render for Tag. It passed all 1,180 image and timestamp checks. Reopened the animation and compared the poses at 13 and 506, 620 and 627, 733 and 734, 830 and 831, 921 and 1, then 7 and 928. The largest channel or matrix difference was below 0.000001. Rendered Run 1 and 12 and rear Run 1 and 6 again. The four images matched the source movie frames at the cuts within 0.644 grayscale levels RMS at 192 pixels square.

All [seven checks](reviews/ottie-tag.md#verification) passed on `Art/Characters/Ottie-Animation.blend` at `1d1d540`. The stored poses through the Trip and Recovery closing key at 927 still play correctly. Regenerated the reel from the saved timing movie and the earlier review files. All 1,180 frames and timestamps matched. The largest difference was 0.688 grayscale levels RMS at 192 pixels square.

**Resume** with the full [Tag renders](reviews/ottie-tag.md#render-the-views) starting at the first missing output per camera. Replace the timing previews only after the full replays pass. Rebuild the [reel](reviews/phase-1.md#rebuild-the-reel) with the full movie before the final Phase 1 review.

## 2026-12-21 | Phase 2 grove concepts

Din requested three [world directions](reviews/phase-2.md) while the Phase 1 movies render. Used the built-in imagegen tool with [these prompts and references](../Art/Concept/Grove/prompts.md). Kept the trail clear to compare the open glade, root tunnel and elevated crossing. Camera and character scale vary. Cloudtop Crossing explores a higher route than the planned grove.

Checked the two reference hashes with `shasum -a 256 Art/Review/Ottie/{Rear,Run-chase}.png`. All three 941 by 1672 PNGs matched the generated originals byte for byte. Compared the views at 324 by 576 in color and grayscale. Strawberry Glade gave Ottie the clearest outline. Repeat the comparison from the project root with `ffmpeg -hide_banner -loglevel error -xerror -i Art/Concept/Grove/01-strawberry-glade.png -i Art/Concept/Grove/02-root-cathedral.png -i Art/Concept/Grove/03-cloudtop-crossing.png -filter_complex 'hstack=inputs=3,scale=972:576:flags=lanczos,format=rgb24' -frames:v 1 .work/grove-review.png`. Switch to `format=gray` and a different output name for grayscale.

**Resume Phase 2** with Din's choice. Expand that direction into matched glade and tunnel studies before detailing the [Blender world](PHASES.md#phase-2). No direction selected, scene built or obstacle visibility tested yet. The [Phase 1 video handoff](#tag--motion-review-in-progress) remains separate.

## 2026-12-21 | Glade and tunnel transitions

Din chose Strawberry Glade for the clearings and The Root Cathedral for the tunnels at `eeb3e2e`. Used both selected images and Ottie's running poses for [three new views](reviews/phase-2.md#trail-transitions). Used each new view as an additional reference for the next one. The [prompts](../Art/Concept/Grove/prompts.md#transition-prompts) record the order and source hashes.

All three PNGs matched the generated originals. The approach is 941 by 1672 pixels. The first arch and exit are 941 by 1671. Compared each at 324 by 576 in color and grayscale. The curled fern and red cap pass opposite edges of the camera. Ottie appears slightly larger at the exit and the lane seams lose contrast in bright sun. Repeat the comparison from the project root with the following command. Change `rgb24` to `gray` and use a new output name for grayscale.

```sh
mkdir -p .work
ffmpeg -hide_banner -loglevel error -xerror -i Art/Concept/Grove/04-approach.png -i Art/Concept/Grove/05-first-arch.png -i Art/Concept/Grove/06-daylight.png -filter_complex '[0:v]scale=324:576,setsar=1[a];[1:v]scale=324:576,setsar=1[b];[2:v]scale=324:576,setsar=1[c];[a][b][c]hstack=inputs=3,format=rgb24' -frames:v 1 .work/grove-transitions.png
```

**Resume Phase 2** with Din's feedback on the transitions. The next [Blender blockout](PHASES.md#phase-2) should hold the camera and scale fixed and check all three lanes through the exit. Obstacle sightlines and the 3D joins remain untested. Phase 1 video work continues separately.

## 2026-12-21 | Blender references approved

Din approved [the glade, tunnel and all three transition images](reviews/phase-2.md#approved-blender-references) for Blender and paused Phase 2. The five PNGs match `37ba881`. Cloudtop Crossing stays outside the build.

**Resume with `Build Phase 2`** at [step 1](PHASES.md#phase-2). Link the neutral Ottie for scale and block out the trail in reference order. Check all three lanes from the portrait camera, especially where the exit brightens. Review the blockout with Din before detailing.

## 2026-12-21 | Phase 1 full renders

The [timing review](#tag--motion-review-in-progress) is at `c3bc2f1`. Finished the 360 full-size orbit renders. All 180 whole poses matched the same frames in the draft more closely than their neighbors. Inspected the shoulder dip, raised paws, braking steps, gaze, grip and final head tilt. The full [three-second preview](../Art/Review/Ottie/Tag-loop.webp) replaced the timing copy. All 90 frames and timestamps matched over 3,000 ms. Peak RMS error was 0.654 grayscale levels out of 255 or less at 192 pixels square.

**Resume Phase 1** with the `front` close-ups and both fixed cameras. Use the [Tag render ranges and replay checks](reviews/ottie-tag.md#render-the-views). Rebuild the [reel](reviews/phase-1.md#rebuild-the-reel) after the full Tag movie passes. Keep the [Phase 2 handoff](#2026-12-21--blender-references-approved) separate.

### Tag | Full movie and Phase 1 reel

The final loop is at `e389197`. Finished both 1280-pixel camera passes with 36 Cycles samples and a distinct pose every half frame. The [Tag movie](../Art/Review/Ottie/Tag.mp4) passed all 900 pose and timestamp comparisons at 60 fps. The maximum RMS error was below 0.668 grayscale levels out of 255 at 192 pixels square. Confirmed the cut to the second close-up at frame 978. The [still](../Art/Review/Ottie/Tag.png) matches `.work/tag/front/0275.png` at 1065, one frame before release. Use the [render commands](reviews/ottie-tag.md#render-the-views), then run the [replay check](reviews/ottie-tag.md#make-and-check-the-replays) with `tag`.

Rebuilt the [Phase 1 reel](reviews/phase-1.md#rebuild-the-reel) from the full movie. All 1,180 frames and timestamps passed at 60 fps. Peak error was below 0.688 grayscale levels RMS. Both movies and the still decoded without errors. Inspected the cuts and expressions in the finished files.

**Resume Phase 1** with the fixed `profile` and `chase` shots in `.work/tag/`. Render through 720 in each, run the replay check with `contacts`, inspect all 16 poses, and update the review and final handoff. Acceptance remains with Din.

### Phase 1 | Tag contact review and handoff

The full [movie and still](reviews/ottie-tag.md) are at `16bb3db`. Finished the [side and rear replay](../Art/Review/Ottie/Tag-contacts.mp4) and [eight pairs of poses](../Art/Review/Ottie/Tag-poses.png) from 720 quarter-frame renders per camera. Inspected the heels against the orange marks, the tail through the turn, the paw on the frames and the tilt into the final grin. The last two foot plants hold through the turn. Both views matched all 900 poses and timestamps, with a maximum RMS error below 0.653 grayscale levels at 192 pixels square. All 16 tiles matched their source images.

- Reproduce from [Ottie-Animation.blend](../Art/Characters/Ottie-Animation.blend) with the [seven motion checks](reviews/ottie-tag.md#verification), [four renders](reviews/ottie-tag.md#render-the-views) and [three replay commands](reviews/ottie-tag.md#make-and-check-the-replays). The [reel command](reviews/phase-1.md#rebuild-the-reel) uses the finished movies in `Art/Review/Ottie/`.
- Reopened the saved file at frame 928. Layout and Animation use the Tag camera. Confirmed the seven tracks, eleven named motion actions, 60 fps timing and right-shoulder marker at 946. The neutral model, posing rig and USDZ still match `6fc7faa` byte for byte.
- Decoded all 42 files in `Art/Review/Ottie/` with `ffmpeg -nostdin -v error -xerror -i "$file" -f null -`. Checked the six new delivery files against their source copies and verified the movie and WebP timestamps with ffprobe. Ruff 0.17.0 lint and formatting, document links, shell syntax and whitespace checks passed.
- The shoulder tap is a cue. [Luna's actual contact](reviews/ottie-tag.md#timing-for-integration), the exported mouth shapes, entry on either foot and retry still need testing with the two characters in Unity. The review ends on the grin and cuts back to the run. It does not prescribe a gameplay delay.

**Stop for Din's [Phase 1 review](reviews/phase-1.md#motion-previews).** Acceptance is pending. For changes, resume with `Build Phase 1`. The separate [Phase 2 handoff](#2026-12-21--blender-references-approved) remains paused. When Din resumes it with `Build Phase 2`, start from the approved references and link the neutral model for scale. No push.

## 2026-12-21 | Phase 1 approved

Din approved the full [Phase 1 delivery](reviews/phase-1.md) at `8c97b00`, including Ottie's model, rig, skinning and all eleven actions. Recorded acceptance for all nine [Phase 1 tasks](TASKS.md). No asset changes.

**Resume in a fresh conversation with `Build Phase 2`.** Start at [step 1](PHASES.md#phase-2) with the [five approved grove references](reviews/phase-2.md#approved-blender-references). Link the [neutral Ottie collection](reviews/phase-1.md#measurements-for-the-grove) for scale. Check all three lanes from the portrait camera, especially at the bright tunnel exit. Review the blockout with Din before detailing.

## 2026-12-21 | Six Blender milestones for the grove

Din wants one chat per milestone. The [six commands](PHASES.md#phase-2) supersede the earlier `Build Phase 2` handoff. The [project instructions](../AGENTS.md) route each command to its own inputs, review and finish checks. Phase 1 and the five images remain approved. All six Blender milestones are [planned](TASKS.md). No grove scene or Unity project has been created.

Keep the camera and trail dimensions in the [grove brief](PLAN.md#grove) as starting values. Use the Phase 1 practice bars to size the first obstacles in 2E. Verify actual movement in Phase 3.

Checked the six command links, finish criteria and tracker rows. Parsed the local Markdown links, section targets and shell examples. Ran the [input checks](PHASES.md#grove-checks) against the approved model and five images. A fresh read of the repository identified 2A's inputs, deliverables and stopping point without the planning chat. Blender verification remains part of 2A.

**Resume with `Build Phase 2A`** in a fresh chat. Run the [grove checks](PHASES.md#grove-checks), link the neutral Ottie collection and create `Art/World/Grove.blend` using the [five approved views](reviews/phase-2.md#approved-blender-references). Stop at the [blockout and camera review](PHASES.md#phase-2a) before ground detailing.

## 2026-12-21 | Phase 2A in progress

Din requested the [blockout and camera](PHASES.md#phase-2a) at `554296a`. The [grove checks](PHASES.md#grove-checks) matched the neutral model to `2fe9e08` and all five views to `37ba881`. The [source check](reviews/phase-1.md#verification) passed in Blender 5.2.2 LTS. Ottie stands 1.195 m tall including the coat, with both feet at Z = 0. The tail extends toward +X, screen left in the chase view.

**Resume** with one straight trail in Blender and a relative link to the neutral collection. Use `.work/grove-2a/` for drafts. Compare centered and following cameras on both sides, measure the three targets 12 m ahead and reopen the scene before rendering the five portraits and travel pass. Stop at Din's composition review.

### Phase 2A | Saved camera and blockout

Built one [editable grove](../Art/World/Grove.blend) from the [approved views](reviews/phase-2.md#approved-blender-references). All five [stops](reviews/phase-2.md#five-stops) are on the same straight six-meter trail. Tried 24, 30 and 36 mm at a similar character size. The 24 mm test made the tail prominent and the 36 mm view brought the tunnel mouth forward. Kept 30 mm, 2.89 m high and 5.30 m behind. At a fixed X = 0, the left lane cut off the tail and almost all of the body. The camera now takes 1.25 m of each two-meter shift. This is a position comparison. Movement timing and damping are still open.

Lowered the entrance, moved the curl and last caps to opposite sides of the sightline, separated the mushroom groups and extended the scenery beyond the last marker. The first camera samples showed a small white spot in the tunnel. A spotlight was within 39 cm of the wood. Moved the opening lights inward and inspected the approach, roof and exit again. Checked the saved framing in the Blender window and enlarged the viewport preview. The render lens stayed unchanged.

At full size one bell looked detached. Its stem ran through a root. Moved the bells and curls into gaps between roots and brought the last red pair forward enough to clear the entrance. A new surface check covers the 19 distinct landmarks against one another and the six vaults. Moved the Cathedral stop from 42 m to 40 m so both sides are visible.

The [reopen and rebuild commands](reviews/phase-2.md#reopen-and-reproduce-2a) passed on the draft and the saved file. Saved the draft to the new `Art/World/Grove.blend` with Blender's relative path remapping. The [checks](reviews/phase-2.md#verification-for-2a) covered the link and packed images, actual scale, five stops, 1,443 lane and frame combinations including end keys, 510,594 scenery triangles and all 405 marker rays. Changing the lens by 1 mm, moving the first arch marker by one frame, moving the first bells into the trail and blocking the exit marker each triggered the intended failure in memory. Saved none of those changes. The approved images and Phase 1 sources remain unchanged.

**Resume** with the [render script](../Art/Tools/render_grove.py) on the saved scene. Use `-- portraits`, `-- lanes` and `-- travel` in fresh Blender sessions. Full renders go to `.work/grove-2a/` by mode. Check the comparisons, every movie frame and all source links before handing 2A to Din. No ground detailing or Unity.

### Phase 2A | Portraits and lane checks

Scene checkpoint `421924b`. Rendered all [five portraits](../Art/Review/Grove/2A/Trail.png) and [25 lane views](reviews/phase-2.md#five-stops) from that file. The [daylight comparison](../Art/Review/Grove/2A/Daylight-lanes.png) shows why the 1.25 m lateral movement matters. A fixed camera loses most of Ottie at both edges. The saved camera keeps the tail clear and all three posts distinct. Inspected the three lane positions and both fixed views at every stop. At the exit the seams fade beyond the posts. The posts still read in grayscale.

Ran the [render and review commands](reviews/phase-2.md#reopen-and-reproduce-2a) with Blender 5.2.2 LTS and FFmpeg 9.0.2. Sampled the stripes and bases on all 75 posts at 324 pixels wide. Decoded all eleven sRGB PNGs again, including every panel in order. All portrait and lane pixels matched the Cycles renders. The five smaller views matched their resized originals.

**Resume** with the 480-frame pass rendering to `.work/grove-2a/travel/`. If interrupted, start with the first missing frame using `-- travel --frames FIRST 480`. Encode at 60 fps, compare every decoded frame with its source and inspect the transitions. Repeat the grove checks, update the review and stop for Din.

### Phase 2A | Timeline and continuous sightlines

Stills checkpoint `40a5a8a`. A fresh Blender window hid the stop labels below the time ruler. Raised the Timeline's top edge in Layout, saved a copy and reopened it in a separate project folder with only the two Blender files and check scripts. The relative link resolved there, all five labels fit and the full 9:16 frame stayed visible.

Compared the two versions before replacing the original blockout. Camera settings, transforms, 122 local meshes, lights, shader graphs, render settings and marker positions matched. In five small 216 × 384 CPU rerenders, at most five pixels per view differed by one code value. Repeating the unmodified original varied by up to seven pixels at the same magnitude. Kept the new workspace. The review images and movie use the camera from `421924b`.

Extended the [scene check](../Art/Tools/check_grove.py) from the five stops to all 481 frame positions. All 38,961 rays passed. A temporary blocker that crossed the left marker for one frame between stops failed at frame 64 as expected. Reopened the [saved scene](../Art/World/Grove.blend) after the layout change and repeated the check.

**Resume** with the travel pass in `.work/grove-2a/travel/`. If needed, run the [renderer](../Art/Tools/render_grove.py) with `-- travel --frames FIRST 480` from the first missing frame. Finish the movie check and handoff for 2A.

### Phase 2A | Camera pass

Timeline checkpoint `9fb19f6`. A clean rebuild reproduced the scene data checked above. Added a [paired comparison](../Art/Review/Grove/2A/Comparison.png) with the five approved views above the corresponding renders. Verified the pairings, the original stills and the first 160 frames of travel. The checker rejected an incomplete sequence, repeated frames, an unmarked view and a wrong lane assignment in disposable tests.

**Resume** when the [travel render](../Art/Tools/render_grove.py) reaches `0480.png`. Run the [review script](../Art/Tools/review_grove.py) in background Blender with `-- travel`. Inspect the transitions and copy the verified `Travel.mp4` from `.work/grove-2a/review/` to `Art/Review/Grove/2A/`. Run `-- check` against that folder before the final 2A handoff.

## 2026-12-21 | Phase 2A ready for composition review

The [camera pass](../Art/Review/Grove/2A/Travel.mp4) covers 64 m in eight seconds. The [five stops and lane comparisons](reviews/phase-2.md#five-stops) use the same [editable scene](../Art/World/Grove.blend). The [paired views](../Art/Review/Grove/2A/Comparison.png) show the wider tunnel opening in the blockout. The next clearing is visible through the roots, the last bells stay on the right at 58 m and the roof clears the top of the frame by the end. Ottie stays in his neutral pose. His tail covers part of one heel.

Ran the [saved scene and media checks](reviews/phase-2.md#reopen-and-reproduce-2a) with Blender 5.2.2 LTS and FFmpeg 9.0.2. The neutral source passed again. Git matched Ottie to `2fe9e08` and all five approved PNGs to `37ba881`. The [results](reviews/phase-2.md#verification-for-2a) cover 38,961 clear marker rays, 75 rendered posts and all 480 movie frames. Each frame matched its timestamp and source. A separate full-resolution decode found 480 distinct pictures. Reviewed the entrance, shaded stretch, exit and final clearing. Ruff checks and formatting passed for all 53 tools. Checked local links and shell examples in the changed documents.

**Resume** with Din's [composition review](reviews/phase-2.md#phase-2a--blockout-and-camera). Acceptance is pending. Use `Build Phase 2A` for changes. After Din approves, use `Build Phase 2B` in a fresh conversation for [ground and landscape](PHASES.md#phase-2b). Reopen `Art/World/Grove.blend` and repeat the two saved checks before editing. The bands on the flat strip are temporary. No section joins, asset library, hazards or Unity work started.

## 2026-12-21 | Phase 2A approved

Din approved the [camera and layout](reviews/phase-2.md#phase-2a--blockout-and-camera) at `b7fbdf9`. Keep the 30 mm chase camera, 62.5% lateral follow, three lanes and five stops. The blockout is a 3D prototype. The [approved illustrations](reviews/phase-2.md#approved-blender-references) guide the finished terrain, scenery, materials and lighting.

Repeated the [saved scene and media checks](reviews/phase-2.md#reopen-and-reproduce-2a). All 38,961 sightlines passed, the five portraits matched and the movie retained all 480 timestamps. The scene and review media are unchanged.

**Resume** in a fresh chat with `Build Phase 2B` for [ground and landscape](PHASES.md#phase-2b). Run the [grove checks](PHASES.md#grove-checks) and the two saved 2A checks before editing [Grove.blend](../Art/World/Grove.blend). Phase 2B has not started.

## 2026-12-21 | Phase 2B in progress

Din requested [ground and landscape](PHASES.md#phase-2b) at `87d520d`. Git matched all five approved views and the neutral model. Blender 5.2.2 LTS passed the neutral check and reopened the approved 2A scene with the 23 maps, 19 landmarks and 38,961 sightlines intact. The media check passed for the five views, 75 posts and 480 timestamps.

**Resume** in `.work/grove-2b/` from the [approved scene](../Art/World/Grove.blend). Test four 16 m sections over the 64 m pass. Preserve the camera, landmarks, lights and flat six-meter play area. Check the banks, joins and two worn seams on the saved geometry and in renders before replacing the working scene. Stop at Din's ground review.

### Phase 2B | Saved ground

Replaced the temporary strip, cushions and far clearing in [Grove.blend](../Art/World/Grove.blend). At 8 m/s, four two-second sections cover the existing pass. A fifth shape opens the clearing. Linked copies add the camera lead-in and the long view after 64 m. The [measurements](reviews/phase-2.md#sections-and-joins) give the origins and handoff points.

In the first phone studies the stripes looked too dark in shade. Softened their cores, broke up the margins and lowered the near banks. Raised a patch of soil under the glade parasol where 11.9 cm of the base showed. Staggered the warm and cool patches and varied the distance between the hills. In the Blender window the path still ended against blue sky. Added the ridge beyond 192 m and moved both long slope origins to that joint to keep the shading normals aligned.

Ran the [rebuild and scene checks](reviews/phase-2.md#reopen-and-reproduce-2b) in Blender 5.2.2 LTS. Reopened a standalone copy with only the two Blender files and check scripts. The packed maps and relative link worked. Mesh positions, topology, materials, object transforms, lights and camera matched across all 123 non-ground objects from 2A. The [ground checks](reviews/phase-2.md#verification-for-2b) passed. Separate unsaved tests rejected a shifted opening lane, hidden collection, invisible tile, 1 mm gap, 1 mm step, bank intrusion, altered profile, moved UV, mismatched paint, non-repeating texture and raised mushroom.

**Resume** from the saved 2B scene. Finish `Art/Tools/render_grove_ground.py -- terrain` and `-- portraits` in fresh Blender sessions. Review the plan, join details and phone images in `.work/grove-2b/`. Replay the ground at speed with `Art/Tools/render_grove.py -- travel`. Assemble and verify the review files before handing 2B to Din. Keep the 2A media.

### Phase 2B | Ground stills

Ground checkpoint `fef8087`. Reopened the saved Blender window at frames 1, 121, 211, 301 and 436. The vertex colors show the seams while scrubbing and the skyline closes the view. Rendered and inspected the [seven portraits](reviews/phase-2.md#phase-2b--ground-and-landscape), [plan](../Art/Review/Grove/2B/Plan.png), [joins](../Art/Review/Grove/2B/Joins.png) and [hills](../Art/Review/Grove/2B/Hills.png). The plan makes the linked repeats after 64 m visible. They sit beyond the camera pass.

Ran the [stills commands](reviews/phase-2.md#reopen-and-reproduce-2b). All 12 join images matched their place on the plan. Kept the first of each of six different transitions at full resolution. Both lines stayed darker than the surrounding earth from 2 to 12 m ahead across all seven portraits at 324 × 576. The [review script](../Art/Tools/review_grove_ground.py) caught a misplaced join, missing seam, line across a boundary, swapped exit views, incomplete sequence and duplicate movie frame in disposable tests. The first 40 encoded frames matched their sources.

**Resume** with the [camera pass](../Art/Tools/render_grove.py) in `.work/grove-2b/travel/`. If needed, append `--frames FIRST 480` to `-- travel` with the first missing frame. Run the review script in background Blender with `-- travel` when all 480 frames are available. Inspect and copy the verified movie from `.work/grove-2b/review/` to `Art/Review/Grove/2B/`. Repeat `-- check` on the saved review and the source checks before handing 2B to Din.

### Phase 2B | Reuse and portability

Stills checkpoint `a5e0d03`. Exported the two Blender files, tools and 2B images from the commit into an empty folder. Restored the approved 2A scene there from `87d520d`. Followed the [clean rebuild](reviews/phase-2.md#reopen-and-reproduce-2b). The rebuilt geometry, topology, UVs, corner colors, material graphs, packed images, transforms, timeline and camera matched the working scene. The clean copy passed the scene and stills checks.

In an unsaved session, rendered all [25 ordered pairs](reviews/phase-2.md#verification-for-2b) using linked copies. The change in brightness across the join stayed below the median change between rows for every pair. Checked the bottom rim of each tree trunk and both main feet of each arch with downward rays against the ground. All 1,152 rim vertices of the 72 trees were at least 98 cm below the surface. All 288 rim vertices at the 12 arch feet were at least 47 cm below. No changes to the 2A scenery.

**Resume** at the [travel check](#phase-2b--ground-stills) after the render reaches frame 480. The saved ground and stills are ready for Din to review. Approval is pending.

### Phase 2B | Camera pass checkpoint

The [ground review](reviews/phase-2.md#phase-2b--ground-and-landscape) is available at `ee91883`. The extra camera pass paused for power after frame 234. All 234 numbered images in `.work/grove-2b/travel/` have complete PNG headers and end markers. The seam measurements passed through frame 231, including the approach to the 32 m join.

**Resume** the existing render on external power. If that process has ended, start from disk with the command below. Then run the [travel check](#phase-2b--ground-stills). Keep the saved scene and review stills.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
"$B" --factory-startup -b Art/World/Grove.blend --python-exit-code 1 -P Art/Tools/render_grove.py -- travel --frames 235 480
```

## 2026-12-21 | Phase 2B ready for ground review

Resumed after `3b0e023` and finished the [eight-second camera pass](../Art/Review/Grove/2B/Travel.mp4). Inspected the frames on either side of the pause, the three section changes during playback and the clearing at the end. The seam check passed through all 480 frames. FFmpeg 9.0.2 decoded 480 distinct full-resolution images. Every frame matched its own render more closely than either neighbor. All five portrait comparisons passed. The [results](reviews/phase-2.md#verification-for-2b) include the smallest measured difference at phone width.

Repeated the [input checks](PHASES.md#grove-checks), neutral Ottie check, 2A media check and [saved scene and review checks](reviews/phase-2.md#reopen-and-reproduce-2b) in Blender 5.2.2 LTS. The character files, approved references and 2A media are unchanged. Ruff and formatting checks passed for 59 tools. Checked local links and shell examples. The [scene](../Art/World/Grove.blend) at `fef8087` and [stills](../Art/Review/Grove/2B/) at `a5e0d03` are unchanged. The temporary renders are no longer needed.

**Resume** with Din's [ground review](reviews/phase-2.md#phase-2b--ground-and-landscape). Acceptance is pending. Use `Build Phase 2B` for revisions. After approval, use `Build Phase 2C` in a fresh chat for the [forest asset library](PHASES.md#phase-2c). Reopen the saved scene and repeat the 2B checks before placing scenery. Keep the 30 mm camera, three lane centers, 16 m ground sections and linked neutral Ottie. No 2C or Unity work started.

## 2026-12-21 | Ottie film character study ready for review

Din asked how to make Ottie more realistic and chose the film character direction, keeping the approved proportions. This is a side study outside the numbered phases. Built the [study](reviews/ottie-film.md) in a separate [Blender file](../Art/Characters/Ottie.blend) with its own [script](../Art/Tools/build_ottie_film.py). It covers the eyes, nose, whiskers and right hind paw.

Moved the paw from left to right because the tail hides the left one from the chase camera. Kept one painted catchlight per eye after the portrait looked dull without it. Used four toes to match the pads on the Storybook v2 sheet.

The clearance, ground contact and rebuild checks passed. Checksums of all four files in the approved character set match their values from before the study.

Found while comparing soles: the approved feet have a jagged brown patch in the middle of each sole, where the texture closes. Left as is because the model is approved.

**Resume** with Din's review of the study. Rig, skin and actions are untouched. Phase 2B still awaits its own [ground review](reviews/phase-2.md#phase-2b--ground-and-landscape).

## 2026-12-21 | Ottie film character study, full body

Din approved the study's direction and asked to continue. Added the left hind paw, both hands, a thicker neck and layered fur to the same [study](reviews/ottie-film.md). Both new soles replace the patchy texture noted above. The approved model still has it.

Rejected two drafts. Thin fingers looked unsettling, so the hands are chubby. Flattening the nape tufts removed the approved cream V, so it returned as a fur marking. The checks passed, two builds matched and the four approved character files are unchanged.

**Resume** with Din's review of the full body and the decision to replace the approved Ottie. Replacing him reopens the Phase 1 rig, skinning and all eleven actions. Test a lighter coat on an iPhone before relying on this fur in the game. Phase 2B still awaits its own review.

## 2026-12-21 | Film character is the default Ottie

Din approved the full body and asked to lock it in as the default. Committed at `ed51b95`. The [film character](reviews/ottie-film.md) replaced `Ottie.blend` and `Ottie.usdz`. The original moved unchanged to [Ottie-Storybook.blend](../Art/Characters/Ottie-Storybook.blend). The scripts that build and check the original model and rig now use that name, so they cannot overwrite the default. Links in the two entries above follow the renamed files.

Closed the open surfaces on the paws, nose, lids and eyes, seated every hair root and set the pads exactly on the floor. The [checks](reviews/ottie-film.md#verification) passed for the model, grove, USDZ, original model and rig. A first USDZ draft had blank white eyes because Blender exports clear shells as opaque. The export now leaves them out and the check requires a visible iris.

The rig, skinning and eleven actions still show the Storybook Ottie. Saved grove images and movies do too. No iPhone test has been run.

**Resume** with a lighter coat and eye shader test on an iPhone, then rebuild the rig and actions for the new body. Phase 2B still awaits its own [ground review](reviews/phase-2.md#phase-2b--ground-and-landscape).

## 2026-12-21 | iPhone coat and eye test

Din asked to start the test. Built a small Metal [app](../Art/PhoneTest/project.yml) instead of a Unity project because Unity starts in Phase 3. On an iPhone 17 Pro, 12 fur shells with outline hairs took 0.97 ms in the chase view and about 8 ms in face close-ups. Five minutes of the chase view held 60 fps with no late frames. The [first timings](../Art/Review/Ottie-Phone/timings-first-coat.csv) and [run log](../Art/Review/Ottie-Phone/runs-first-coat.txt) include one unexplained run.

The eyes carry over well. The coat is shorter than the film fur and its colors need tuning. No Unity work started and no character file changed.

**Resume** with Din's review of the phone look, then the rig for the film character on one skinned base mesh. Older iPhones are untested. Phase 2B still awaits its own [ground review](reviews/phase-2.md#phase-2b--ground-and-landscape).

## 2026-12-21 | Combed iPhone coat

Din asked to improve the phone coat before rigging. It now draws full length film hairs over six low shells and uses the film scene's color transform. The [review](reviews/ottie-phone.md) compares it with the film render from the same camera. Portrait browns and creams match within a few steps out of 255. Face browns are still too light and the back light is weaker.

The recommended coat takes 0.66 ms in chase and 4.30 ms in the face view, down from 0.97 and 7.91. Five minutes of chase had 2 late frames out of 18,000. One live face run had 44 late frames in a minute. Its repeat had none. The phone seems to slow its GPU to fit the frame, so close views need a recheck in Unity.

**Resume** with Din's review of the coat, then the rig on one skinned base mesh with bone data stored per hair. Older iPhones are untested. Phase 2B still awaits its own [ground review](reviews/phase-2.md#phase-2b--ground-and-landscape).

## 2026-12-21 | iPhone coat approved

Din reviewed the combed coat and said, "It looks nice now!" The rig comes next, in a fresh conversation.

**Resume** by rigging the film character in [Ottie.blend](../Art/Characters/Ottie.blend) as a separate copy. No work on it has started.

- Skin one base mesh. The phone shells grow from it, and each combed hair needs the bones at its root.
- [Ottie-Rig.blend](../Art/Characters/Ottie-Rig.blend) and [Ottie-Animation.blend](../Art/Characters/Ottie-Animation.blend) hold the Storybook rig and actions. Use them as references and keep them unchanged. The [posing guide](reviews/ottie-rig.md) explains the controls.
- After the rig, move the eleven actions across and check them on the new body.
- Known coat gaps, for later tuning: light face browns, a weak back light and an orange step at the wrists. See the [coat review](reviews/ottie-phone.md).

Phase 2B still awaits its own [ground review](reviews/phase-2.md#phase-2b--ground-and-landscape).

## 2026-12-21 | Film Ottie rigged, moving and on the iPhone

Din asked to finish the Ottie redesign completely and make sure he looks amazing on the iPhone, then look at the grove. The [review](reviews/ottie-film-rig.md) has the phone movie, comparisons with the film renders and all measurements.

- Built a separate [rig](../Art/Characters/Ottie-Film-Rig.blend) and [animation file](../Art/Characters/Ottie-Film-Animation.blend). The approved Storybook weights and keys carry over by data. Per-frame corrections lift the longer toes and move the fuller hands clear of the glasses and cheek. The Storybook files are unchanged.
- The phone app now moves him with one skeleton, facial shapes, live soft shadows and shade averaged over seven poses. The chase view costs 2.12 ms at full clock on the iPhone 17 Pro, up from 0.66 for the still.
- Two early soak runs recorded no frames. The app was probably in the background, since the phone was in use. A later run held 60 fps with 6 late frames out of 7,200, then stopped reporting after two minutes. The five minute run is still open.
- Toe and nape creases are counted, not limited. Props are not in the phone app. Older iPhones and Unity are untested.

**Resume** with Din's review of the [phone movie](../Art/Review/Ottie-Phone/Actions.mp4) and the app on the phone. Then return to the grove at the Phase 2B [ground review](reviews/phase-2.md#phase-2b--ground-and-landscape).

## 2026-12-21 | Film Ottie approved

Din reviewed the rigged Ottie and said, "Ottie is approved. Looks amazing for a phone game character." The five minute live run is still open. Recheck sustained heat and face close-ups in Unity.

**Resume** with Din's Phase 2B [ground review](reviews/phase-2.md#phase-2b--ground-and-landscape). After approval, start a fresh chat with `Build Phase 2C`.

## 2026-12-21 | Grove ground notes for the next chat

Din looked at the Phase 2B views and will continue in a new chat. No decision yet, and no grove file changed.

Claude's suggestions, not approved by Din:

- Repaint the trail a paler, sandier color. Its orange sits close to Ottie's reddish brown, most of all in shade.
- Add pebbles, worn patches and stray grass at the edges. The large smooth areas look plain beside his fur.
- Keep the shape, lanes and layout.
- Render the review views again with the film Ottie. The current ones show the Storybook model.

**Resume** with `Build Phase 2B` to revise the ground, or approve it and use `Build Phase 2C`.

## 2026-12-21 | Grove ground revised

Din asked for ground that looks as good as the film Ottie, approved the proposed revision and asked for Codex to generate any textures. He was sent the stills and the camera pass. Acceptance is pending.

- **Surface.** Sandy soil, worn ruts, pebbles, an uneven moss border, round moss pads and a short grass verge. The trail mesh stays flat. The camera, lanes, 16 m sections and all 123 objects outside the ground are unchanged. See the [review](reviews/phase-2.md#ground-surface).
- **Scope.** Din approved moving the short verge grass forward from 2C. Clover, ferns and daisies stay in 2C.
- **Codex.** It made the [soil and moss swatches](../Art/Textures/Grove/prompts.md) after Claude relayed Din's approval word for word. It declined the pebble sheet at its approval gate, so the pebbles are painted in code.
- **Checks.** The scene, stills and all 480 frames passed, along with the input checks, Ruff and formatting. The join test now compares pattern and position, for the reason given in the [review](reviews/phase-2.md#verification-for-2b).
- **Open.** The materials and grass have not run on an iPhone. The ruts are softer than the old lane lines, with a minimum of 8.17 out of 255 in motion, so judge them in the movie.

The scene, stills and tools are in `78a664b`. Rebuild with the [recorded commands](reviews/phase-2.md#reopen-and-reproduce-2b).

**Resume** with Din's [ground review](reviews/phase-2.md#phase-2b--ground-and-landscape). Use `Build Phase 2B` for changes. After approval, use `Build Phase 2C` in a fresh chat for the [forest asset library](PHASES.md#phase-2c).

## 2026-12-21 | Phase 2B approved

Din approved the revised [ground and landscape](reviews/phase-2.md#phase-2b--ground-and-landscape) from `78a664b` and said, "2B looks good." This change updates the docs only. The scene and media are unchanged, and the checks were not repeated.

The materials and grass still need an iPhone test. See the [limits](reviews/phase-2.md#verification-for-2b).

**Resume** in a fresh chat with `Build Phase 2C` for the [forest asset library](PHASES.md#phase-2c). Run the [grove checks](PHASES.md#grove-checks) and the [saved 2B checks](reviews/phase-2.md#reopen-and-reproduce-2b) before editing [Grove.blend](../Art/World/Grove.blend). Phase 2C has not started.

## 2026-12-21 | Forest asset library ready for review

Din asked to build 2C in the same chat as the 2B approval and approved Codex for texture and image generation. Acceptance is pending.

- **Library.** 30 editable sources in 12 families live in the `Library | Forest` scene of [Grove.blend](../Art/World/Grove.blend). The grove uses 614 linked copies. See the [asset sheet](../Art/Review/Grove/2C/Assets.png).
- **Scope.** The glade and cathedral samples are fully dressed. The remaining blockout trees, caps, bells, curls and arches were replaced too, so the five views stay coherent. Lights, camera, ground and clouds are unchanged. Painting and light wait for 2D.
- **Codex.** It made the [bark and felt swatches](../Art/Textures/Grove/prompts.md#forest-swatches). The moss swatch is reused from 2B.
- **Landmarks.** The first draft pushed the last red cap out of the first-arch view. The arch now sweeps back and every cap keeps its 2A distance. Three bell groups and the curls [moved](reviews/phase-2.md#landmarks-that-moved).
- **Checks.** The new [forest checks](../Art/Tools/check_grove_forest.py), all earlier scene checks and the media check passed. The 2B scene still passes with the updated scripts.
- **Open.** 6.70 million placed triangles need lighter versions before Unity. No phone test and no new travel movie.

**Resume** with Din's [2C review](reviews/phase-2.md#phase-2c--forest-asset-library). Use `Build Phase 2C` for changes. After approval, use `Build Phase 2D` in a fresh chat for [materials and lighting](PHASES.md#phase-2d). Phase 2D has not started.

## 2026-12-21 | Phase 2C approved

Din approved the [forest asset library](reviews/phase-2.md#phase-2c--forest-asset-library) from `2e7c1a2` and said, "Let's approve 2C." This change updates the docs only. The scene and media are unchanged, and the checks were not repeated.

Din also asked for more realistic, film-like surroundings. The proposed [film look](PHASES.md#film-look) is now in the 2D brief. It adds moss tufts, looser treetops, ground litter and new clouds to the original materials and lighting work. Its cost on an iPhone is unknown. See the [2C limits](reviews/phase-2.md#verification-for-2c).

**Resume** in a fresh chat with `Build Phase 2D` for [materials and lighting](PHASES.md#phase-2d). Run the [grove checks](PHASES.md#grove-checks) and the [saved 2C checks](reviews/phase-2.md#reopen-and-reproduce-2c) before editing [Grove.blend](../Art/World/Grove.blend). Start with the glade and show Din the before and after. Phase 2D has not started.

## 2026-12-21 | Glade film look ready for review

Din approved the 2D plan and one sun ahead and to the left. The Strawberry Glade is finished to that look. Acceptance is pending, and the tunnel has not started.

- **Look.** See the [before, after and concept](reviews/phase-2.md#phase-2d--materials-and-lighting).
- **Decision.** Claude kept the approved 2C scene in [Grove.blend](../Art/World/Grove.blend). The 2D draft builds from it into `.work/grove-2d/`, so each revision does not add about 100 MB to Git.
- **Checks.** All scene checks passed on the draft and on the 2C scene. Both lane seams passed at phone size in all three lanes.
- **Open.** 12.04 million placed triangles and no phone test. See the [phone cost](reviews/phase-2.md#phone-cost).

**Resume** with Din's review of the glade. After approval, use `Build Phase 2D` to rebuild the draft, carry the look through both transitions, the tunnel and the exit, then save it as the working scene.

## 2026-12-21 | Materials and lighting ready for review

Din reviewed the glade from `9487c2a` and said, "Build the tunnel." The approved look now runs along the whole trail. Acceptance of the full milestone is pending.

- **Tunnel.** Bluer roots with sunlit moss, open shade trees, paler bells and ten sunbeams. See the [settings](reviews/phase-2.md#materials-and-light-settings).
- **Decision.** The sunbeams are flat sheets that end 3.12 m above the trail, so none can cover an obstacle. They stand in for a real volume, which would be costly on a phone.
- **Scene.** [Grove.blend](../Art/World/Grove.blend) now holds 2D. The approved 2C scene is in Git at `2e7c1a2`.
- **Checks.** All scene, seam, grayscale and media checks passed. See the [results](reviews/phase-2.md#verification-for-2d).
- **Open.** 11.88 million placed triangles, no phone test and no travel movie. The scene file is 93 MiB, close to GitHub's 100 MiB limit.

**Resume** with Din's [2D review](reviews/phase-2.md#phase-2d--materials-and-lighting). Use `Build Phase 2D` for changes. After approval, use `Build Phase 2E` in a fresh chat for [gameplay obstacles](PHASES.md#phase-2e). Phase 2E has not started.

## 2026-12-21 | Phase 2D approved and large files in Git LFS

Din approved Phase 2D and asked to finish all of Phase 2 before testing the grove on an iPhone. Din also asked for Git LFS and a push.

- **Storage.** Every `.blend`, `.usdz` and `.mp4` file is now in Git LFS. Images stay in normal Git.
- **History.** The 81 commits waiting to be pushed, plus this approval, were converted before anyone else had them. Their contents are the same but their commit IDs changed. The commit and file IDs in these documents were updated to match.
- **Restoring an old scene.** Pipe it through LFS, as in `git show <commit>:Art/World/Grove.blend | git lfs smudge > Grove.blend`.

**Resume** with `Build Phase 2E` in a fresh chat for [gameplay obstacles](PHASES.md#phase-2e). Phase 2E has not started. The triangle count and the untested phone effects in the [2D review](reviews/phase-2.md#phone-cost) carry over to the iPhone test after 2F.

## 2026-12-21 | Obstacle references ready for review

Din started Phase 2E and asked for Codex to generate obstacle images to model from. Acceptance is pending.

- **Images.** Trunk, log and branch each have a three-view sheet. Two more views place them in the glade and the cathedral. See the [review](reviews/phase-2.md#phase-2e--gameplay-obstacles) and [prompts](../Art/Concept/Obstacles/prompts.md).
- **Decision.** The branch stands on its own two stems so it can move to any lane as one piece.
- **Proportions.** The generated sizes drift. Model from the [starting sizes](reviews/phase-2.md#starting-sizes).
- **Checks.** Inspected every image and a grayscale pair. The scene is unchanged and its checks were not run.

**Resume** with Din's choice on the references, then `Build Phase 2E`. Run the [grove checks](PHASES.md#grove-checks) and the [saved 2D checks](reviews/phase-2.md#reopen-and-reproduce-2d) before editing [Grove.blend](../Art/World/Grove.blend).

## 2026-12-22 | Obstacles modeled and ready for review

Din reviewed the references and said, "Model them." The trunk, log and branch are in [Grove.blend](../Art/World/Grove.blend). Acceptance is pending.

- **Variety.** Din noted that the three must not always line up in the same order. The matching rows are only a light test. The requirement is now in the [plan](PLAN.md#fair-endless-ground).
- **Look.** Backlight at 12 m hid the first log ends and sank the branch into the bank. The saw cuts now turn further toward the player, the cut wood holds some light and the bough stands in front of a brighter crown.
- **Fix.** The shape check found leaves hanging to 0.947 m. They were raised above the slide limit.
- **Checks.** Scene, contrast and movement checks passed. See the [results and open questions](reviews/phase-2.md#verification-for-2e).
- **Scene.** The approved 2D scene is in Git at `cf6727c`.

**Resume** with Din's [2E review](reviews/phase-2.md#phase-2e--gameplay-obstacles). Use `Build Phase 2E` for changes. After approval, use `Build Phase 2F` in a fresh chat for [assembly](PHASES.md#phase-2f). Phase 2F has not started.

## 2026-12-22 | Phase 2E approved

Din approved the [obstacles](reviews/phase-2.md#phase-2e--gameplay-obstacles) from `6e1be2a` and said, "Approve 2E." This change updates the docs only. The scene and media are unchanged, and the checks were not repeated.

**Resume** with `Build Phase 2F` in a fresh chat for [assembly and verification](PHASES.md#phase-2f). Run the [grove checks](PHASES.md#grove-checks) and the [saved 2E checks](reviews/phase-2.md#reopen-and-reproduce-2e) before editing [Grove.blend](../Art/World/Grove.blend). Vary the obstacle order, lanes and combinations along the route, as Din [asked](PLAN.md#fair-endless-ground). Check that no trunk hides a second hazard in its lane. The [open movement questions](reviews/phase-2.md#open-for-phase-3) stay with Phase 3. Phase 2F has not started.

## 2026-12-22 | Finished grove ready for world review

Din started Phase 2F with "Just cook" and went to bed. The assembled grove is in [Grove.blend](../Art/World/Grove.blend). Acceptance is pending.

- **Built.** A fully planted clearing after the tunnel, five varied obstacle rows and an eight-second [travel movie](../Art/Review/Grove/2F/Travel.mp4).
- **Decision.** A center trunk needs at least 16 m after it. At 14 m it hides the next center obstacle. The rule is in the [plan](PLAN.md#fair-endless-ground) and the scene check.
- **Fix.** In the first route, the 34 m branch came between Ottie and the camera and hid him for up to 14 frames. He now steps back at 38 m. Frames 268 to 298 were rendered again and a new check covers it.
- **Checks.** Scene, light, joins, moves and movie passed. Three review tests were corrected, as listed with the [results](reviews/phase-2.md#verification-for-2f).
- **Scene.** The approved 2E scene is in Git at `6e1be2a`.

**Also built overnight.** Din asked for the grove live in the simulator, better graphics where possible and a comparison with *Subway Surfers*. The [live grove](reviews/grove-phone.md) runs in the existing Metal test app with the film light stored in the scenery. The [comparison](reviews/grove-phone.md#against-subway-surfers) is by eye from store screenshots. Din asked for the simulator only, so nothing ran on the iPhone. Speed, heat and memory there are unmeasured, and up to 2.7 million triangles in a frame is a real risk.

**Resume** with Din's [world review](reviews/phase-2.md#phase-2f--the-finished-grove). Use `Build Phase 2F` for changes. After approval, use `Build Phase 3` in a fresh chat for the [Unity movement prototype](PHASES.md#phase-3) with its [open movement questions](reviews/phase-2.md#movement-questions-for-phase-3). Phase 3 has not started.

## 2026-12-22 | Grove running on Din's iPhone

Din looked at the grove, said "I love it" and asked for it on his iPhone to test before approving the whole of Phase 2. Acceptance is still pending.

- **Built.** The [live grove](reviews/grove-phone.md#on-the-iphone) is installed as "Ottie test" on his iPhone 17 Pro. It is a looping run to watch, with no swipe controls. Those start in Phase 3.
- **Result.** It held 60 fps for a minute, but GPU time rose from 12.00 to 15.17 ms of the 16.67 ms allowed. Triangles need cutting before Luna, effects and the interface are added.
- **Fix.** The frame counter in the test app ignored frames that never reached the screen. It now counts them.
- **Open.** No five-minute heat run, no memory reading and no older iPhone. One early run on the old counter took longer than it should have and was not explained.

**Resume** with Din's phone test and [world review](reviews/phase-2.md#phase-2f--the-finished-grove). Use `Build Phase 2F` for changes. After approval, use `Build Phase 3` in a fresh chat for the [Unity movement prototype](PHASES.md#phase-3) with its [open movement questions](reviews/phase-2.md#movement-questions-for-phase-3). Phase 3 has not started.

## 2026-12-22 | Phase 2 approved

With the [live grove](reviews/grove-phone.md#on-the-iphone) installed on his iPhone, Din said, "Approve Phase 2." That accepts the [finished grove](reviews/phase-2.md#phase-2f--the-finished-grove) from `298832e` and the live version from `17df518`. This change updates the docs only. The scene and media are unchanged, and the checks were not repeated.

**Carried forward.** GPU time on the iPhone 17 Pro is close to the 60 fps limit, so triangles need cutting before Luna, effects and the interface are added. A five-minute heat run, memory and older iPhones are [not measured](reviews/grove-phone.md#on-the-iphone).

**Resume** with `Build Phase 3` in a fresh chat for the [Unity movement prototype](PHASES.md#phase-3) with its [open movement questions](reviews/phase-2.md#movement-questions-for-phase-3). Phase 3 has not started.

## 2026-12-22 | Movement prototype ready for review

Phase 3 is built in [Game](../Game), the first Unity work. Acceptance is pending. See the [review](reviews/phase-3.md).

- **Built.** A Unity 6000.7.1f1 project with the approved camera, swipes, arrow keys, three hazards and a repeating practice trail. Everything drawn is a stand-in.
- **Decision.** A jump or slide swiped during another move waits for the ground. The [plan](PLAN.md#controls-before-animation) allows only one at a time, and the finish check says no swipe may be lost.
- **Decision.** The branch stems do not count as a hit. A passed obstacle turns see-through when it would hide Ottie. The camera trails a lane change by 0.03 s.
- **Checks.** 48 movement tests and 9 scene tests passed. The same touches gave identical results at 30 and 60 fps, in the Editor and on the iPhone 17 Pro. Two runs played by hand on the phone replay exactly.
- **Finding.** The three hits in those runs were all branches, two from sliding too early. Din decides whether the slide should last longer.
- **Setup.** Unity Cloud, analytics and unused packages are off or removed. Signing stays out of the project. iOS gives Unity no launch arguments, so device checks use environment variables.
- **Open.** Touch delay, heat, memory, older iPhones and a fresh reviewer.

**Resume** with Din's [review](reviews/phase-3.md). Use `Build Phase 3` for changes. After approval, use `Build Phase 4` in a fresh chat for the [endless loop](PHASES.md#phase-4). It can reuse the [simulation](../Game/Assets/Scripts/Sim) and the practice trace. Phase 4 has not started.

## 2026-12-22 | Longer slide

Din reviewed the slide question and said, "Try 0.72 s." It was 0.62 s. Phase 3 acceptance is still pending.

- **Result.** The [slide window](reviews/phase-3.md#slide-length) grew from 408 to 508 ms. Replaying the hand-played runs, one of the two early slides now clears.
- **Checks.** All 48 movement tests and 9 scene tests pass. The new build is on the iPhone 17 Pro. Its practice run gave the same 41 events as the Editor at 30 and 60 fps, with longest frames of 33.61 and 18.53 ms. The review clip and pictures are new, except the iPhone screenshots.
- **Open.** Nobody has played the longer slide by hand yet.
- **Carried forward.** The Blender slide lasts 0.62 s, so Phase 5 has to retime it.

**Resume** with Din's [review](reviews/phase-3.md). Use `Build Phase 3` for changes. After approval, use `Build Phase 4` in a fresh chat for the [endless loop](PHASES.md#phase-4). Phase 4 has not started.

## 2026-12-22 | Phase 3 approved

With the 0.72 s slide installed on his iPhone, Din said, "Looks good! Approved." That accepts the [movement prototype](reviews/phase-3.md) from `d480989` and the longer slide from `45581cf`. This change updates the docs only. The game is unchanged, and the checks were not repeated.

**Carried forward.** No hand-played run with the longer slide is logged. Touch delay, heat, memory and older iPhones are [not measured](reviews/phase-3.md#limits). Phase 5 has to retime the Blender slide and add the stumble after a hit.

**Resume** with `Build Phase 4` in a fresh chat for the [endless loop](PHASES.md#phase-4). It can reuse the [simulation](../Game/Assets/Scripts/Sim) and the practice trace. Phase 4 has not started.

## 2026-12-22 | Endless chase ready for review

Phase 4 is built in [Game](../Game). Acceptance is pending. See the [review](reviews/phase-4.md).

- **Built.** A seeded endless trail, Luna's chase, the opening, pause and result screens, retry, and a saved best distance. The practice trail stays as a test.
- **Decision.** The trail uses twelve short patterns and their mirror images. Every join is checked with the real movement code.
- **Decision.** The chase lasts exactly 6 seconds of game time. A hit on the last step before that is a tag. A hit at 6 seconds starts a new chase.
- **Decision.** Only the button resumes a paused run, and it starts at once with no countdown.
- **Checks.** 70 rule tests and 19 scene tests passed. 1,440 joins and 100 runs of 100 sections all have a safe route. Ten minutes in Unity covered 4,800 m with at most 21 obstacles active. The iPhone app then ran ten minutes in real time on the simulator, with no hits and 43 KB of memory growth. An earlier try ended at 100 seconds when Din tapped pause to test it.
- **Fixed.** Buttons could stop working after leaving the app, because Unity ignored a touch on the same spot as before. The game now clears the old touch. The failing taps work on the simulator, and a test covers it.
- **Replaced.** `Trail section.prefab` from Phase 3 became `Glade section` and `Roots section`. The [Phase 3 recording command](reviews/phase-3.md#reproduce) now names its two recordings, so it does not mix in the new one.
- **Open.** The new build is installed on the iPhone 17 Pro, but the phone was locked, so it has not run there. The [command](reviews/phase-4.md#reproduce) is ready. A full run by hand is still to do. Touch delay, heat, memory and older iPhones are not measured.
- **Decision.** Din asked for a HUD design phase after Phase 6. [Phase 7](PHASES.md#phase-7) now covers the distance counter, pause button and screens. They only show the game's state, so they can change without touching the chase or scoring. Until then they stay simple.
- **Decision.** Din also asked for a phase covering the loading screen, splash, app icon and settings, plus an open design session. That is [Phase 8](PHASES.md#phase-8). Sound is not planned in any phase, so Phase 8 asks Din about it before designing settings.
- **Carried forward.** Phase 5 replaces the stand-ins, stretches the Blender slide to 0.72 s and adds the stumble and the braking at a tag. It should also decide whether Luna stays on screen during a dodge.

**Resume** with Din's [review](reviews/phase-4.md). Use `Build Phase 4` for changes. After approval, use `Build Phase 5` in a fresh chat for [Luna and the characters](PHASES.md#phase-5). Phase 5 has not started.

## 2026-12-22 | Phase 4 approved

After trying it on the simulator, Din said, "Approve Phase 4." That accepts the [endless chase](reviews/phase-4.md) from `6e163fe` and the results in `7e3a41f`. This change updates the docs only. The game is unchanged, and the checks were not repeated.

**Carried forward.** The build is installed on the iPhone 17 Pro but has not run there, so frame times, heat and memory are [not measured](reviews/phase-4.md#limits). The [ten-minute command](reviews/phase-4.md#reproduce) needs the phone unlocked. Phase 5 has to retime the Blender slide to 0.72 s, add the stumble and the braking at a tag, and decide whether Luna stays on screen during a dodge.

**Resume** with `Build Phase 5` in a fresh chat for [Luna and the characters](PHASES.md#phase-5). It can reuse the chase timing and the seed 7 [replay log](../Art/Review/Run/Chase-log.csv). Phase 5 has not started.

## 2026-12-22 | Luna directions ready to pick

Phase 5 has started with Luna's look. Din asked for three black panther images from Codex before any modeling.

- **Made.** [Velvet](../Art/Concept/Luna/01-velvet.png), [Button](../Art/Concept/Luna/02-button.png) and [Ribbon](../Art/Concept/Luna/03-ribbon.png), each showing Luna from behind, bounding, crouching and tapping. The [prompts](../Art/Concept/Luna/prompts.md) are saved.
- **Open.** Din has not picked one. No photo of his cat was used. No Luna model, rig or Unity work exists yet.

**Resume** with Din's pick. Then make a neutral turnaround of it and model `Art/Characters/Luna.blend`.

## 2026-12-23 | Luna sculpt ready for review

Din picked [Velvet with Button's ears](../Art/Concept/Luna/04-velvet-v2.png) and asked to see the sculpt before any fur. The [turnaround](../Art/Concept/Luna/05-velvet-v2-turnaround.png) sets her measurements.

- **Built.** [The builder](../Art/Tools/build_luna.py) joins her head and body into one skin and saves a draft to `.work/luna/Luna.blend`. She is 1.06 m to the ear tips in Ottie's studio and scale. No fur, rig or published `Luna.blend` yet.
- **Checks.** Closed skin, floor contact, symmetry, eye clearance and texture map pass. Her outline overlaps the sheet by 93% from the front, 93% from the side and 88% from behind, below the 94% target.
- **Open.** From three-quarters her muzzle, smile and chest are smaller than the approved look, her forehead is taller, and the cheek tufts leave gaps. Din has not approved the sculpt.

**Resume** with Din's answer. Build and check the draft with the commands below, then start the coat only after he approves.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
"$B" --factory-startup -b --python-exit-code 1 -P Art/Tools/build_luna.py -- build
"$B" --factory-startup -b --python-exit-code 1 -P Art/Tools/build_luna.py -- check
```

## 2026-12-23 | Luna's face refined and rig ready to animate

After seeing the sculpt, Din said, "Go with your gut and refine it," and then asked for a rig, a pleasing idle and run, and a film by morning. The film needs the coat, so work continues past the sculpt review. The sculpt before fur stays in Git at `09120ab`. Din has not approved the refined face, rig or coat.

- **Face.** Three separate tries were compared with the approved sheet. The strongest was polished and reviewed twice. Her brows sit in the skin, her cheeks are fuller, the back of her head has broad swept locks and her eyes shut fully. She has no whiskers because they crossed her smile and read as scratches.
- **Rig.** [The builder](../Art/Tools/build_luna_rig.py) adds 59 deform bones and 57 controls to any build of the sculpt. A separate review found skin crossing the eye on side glances and a hind leg that folded badly under the hip. Both are fixed and tested.
- **Checks.** The sculpt check and every section of the [rig check](../Art/Tools/check_luna_rig.py) pass. Skin alone overlaps the sheet by 92% from the front, 92% from the side and 86% from behind. That is lower than the first sculpt from behind. The new shape was chosen by eye against the sheet.
- **Limits.** A paw raised close under the hip stops short of its control. Legs stretch when the body rises more than 1 cm with the paws planted. Eye, lid and fold shapes must be baked for Unity, and each point uses up to eight joints.

**Resume** by building the rig, then add the coat and the idle and run.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
"$B" --factory-startup -b --python-exit-code 1 -P Art/Tools/build_luna.py -- build
"$B" --factory-startup -b --python-exit-code 1 -P Art/Tools/build_luna.py -- check
"$B" --factory-startup -b --python-exit-code 1 -P Art/Tools/build_luna_rig.py
"$B" --factory-startup -b --python-exit-code 1 -P Art/Tools/check_luna_rig.py
```

## 2026-12-23 | Luna's idle and run ready for review

Din asked for the rig, idle and run to be finished overnight and for a film of both in the morning. Watch [the film](../Art/Review/Luna/Luna.mp4) with [the review notes](reviews/phase-5.md). Din has not approved the refined face, coat, rig or motion.

- **Built.** [Luna.blend](../Art/Characters/Luna.blend) holds her rig, her coat of about 674,000 hairs and the Idle and Run actions. The run is an in-place gallop: 30 frames and 4 m a stride at 8 m/s. It lines up with Ottie's 24-frame stride every two seconds.
- **Reviewed.** Fresh reviewers studied each shot of a first cut. They found her slightly cross-eyed from the front, a thorn at the heel of a reaching front paw, a blank eye in profile and a dark head from behind. The heel, profile and head were fixed, and her gaze was brought close to the approved sheet. Every shot was then drawn again.
- **Checks.** The [rig](../Art/Tools/check_luna_rig.py), [run](../Art/Tools/check_luna_run.py) and [idle](../Art/Tools/luna_idle.py) checks pass. No hair crosses her eyes, nose, mouth or pads in the neutral pose. The idle check rejected the first version of the eye fix because a glance was too fast, so the glance was slowed and the limit kept.
- **Limits.** The motion was judged from frames and measurements, not live. The [known flaws](reviews/phase-5.md#known-flaws) are listed with the film. Nothing is in Unity.

**Resume** with Din's notes on the film. Then animate her crouch, bound and tag, and bake her shapes for Unity. The [review notes](reviews/phase-5.md#reproduce) list every build command.

## 2026-12-23 | Luna approved

Din said, "Luna is looking amazing and the details are beautiful. Mark it as approved and push." That accepts [her look, rig, coat, idle and run](reviews/phase-5.md) from `b878adf`. Phase 5 itself is still open. This change updates the docs only. The model and film are unchanged, and the checks were not repeated.

**Carried forward.** The [known flaws](reviews/phase-5.md#known-flaws) stay listed. Her coat of about 674,000 hairs needs a game version, and her eye, lid and fold shapes must be baked for Unity. GPU time on the iPhone 17 Pro was already [close to the 60 fps limit](reviews/grove-phone.md#on-the-iphone) before she was added.

**Resume** with `Build Phase 5` for [Luna and the characters](PHASES.md#phase-5). Animate her crouch, bound and tag from [Luna.blend](../Art/Characters/Luna.blend), then bake her shapes and test one stride in Unity. The [review notes](reviews/phase-5.md#reproduce) list every build command.

## 2026-12-23 | Luna's crouch, bound and tag ready for review

Din said, "Start them," when asked about these three moves. Watch [the film](../Art/Review/Luna/Moves.mp4) with [the review notes](reviews/luna-moves.md). Din has not approved the new motion.

- **Built.** [Luna.blend](../Art/Characters/Luna.blend) now holds Crouch, Bound and Tag beside the approved Idle and Run. The crouch loops for four seconds. The bound takes 56 frames and runs into her gallop. The tag starts from her gallop, pats Ottie and ends in her idle.
- **Rig.** Lying on her forearms bent her wrists further than the run does and pinched the back of the paw into a thorn. The heel and main pad now tuck in beyond 43 degrees. Her approved idle and run stay below that, and her skin in them is unchanged.
- **Checks.** The [new checks](../Art/Tools/check_luna_moves.py) pass for all three moves. The rig, run and idle checks pass again on the changed rig. The check first reported paws slipping because it sampled between frames, so its sampling was fixed and the limits were kept.
- **Film.** Crouch and Stare were drawn a second time. The first set came after the tag shots in one run and still had Ottie in them. The script now always draws Luna's own shots first.
- **Limits.** The motion was judged from frames and measurements, not live. The [known flaws](reviews/luna-moves.md#known-flaws) are listed with the film. Nothing is in Unity.

**Carried forward.** The game puts Luna on either side of Ottie, but she tags only his right shoulder. Both of them need a mirrored tag. Start Ottie's Tag 21 frames after hers. Her clips play in place, so the game needs their paths over the ground. Her eye, lid, fold and heel shapes must be baked, and her coat needs a game version.

**Resume** with Din's notes on the film. Then bake her shapes and test one stride in Unity. The [review notes](reviews/luna-moves.md#reproduce) list every build command.

## 2026-12-23 | Luna's crouch, bound and tag approved

Din said, "Luna looks good. The film is perfect," and asked to mark it approved. That accepts [her crouch, bound and tag](reviews/luna-moves.md) from `3f936bd`. All five of her actions are now approved. Phase 5 itself is still open. This change updates the docs only. The model and film are unchanged, and the checks were not repeated.

**Carried forward.** The [known flaws](reviews/luna-moves.md#known-flaws) stay listed. Luna and Ottie both need a mirrored tag for his left shoulder. Start Ottie's Tag 21 frames after hers. Her clips play in place, so the game needs their paths over the ground. Her eye, lid, fold and heel shapes must be baked, and her coat needs a game version. GPU time on the iPhone 17 Pro was already [close to the 60 fps limit](reviews/grove-phone.md#on-the-iphone) before she was added.

**Resume** with `Build Phase 5` for the [Unity character integration](PHASES.md#phase-5). Bake her shapes from [Luna.blend](../Art/Characters/Luna.blend), then test one in-place stride on each rig in Unity before importing the remaining clips. The [review notes](reviews/luna-moves.md#reproduce) list every build command.

## 2026-12-23 | Ottie and Luna in the game, ready for review

Din said, "Start cooking and finish phase 5 completely." The stand-ins are replaced. Watch [the chase](../Art/Review/Characters/Game.mp4) with [the review](reviews/phase-5.md). Din has not approved this part.

- **Built.** [Both characters](../Game/Assets/Characters) with their coats, eyes and 15 clips, drawn by a small renderer of their own. The approved Blender files are unchanged since `ac17b36`.
- **Changed from the plan.** The [plan](PLAN.md#toolchain-and-verification) asked for FBX and Generic rigs. FBX cannot carry Ottie's skinning, Luna's eight joints per point, the combed hair or the facial shapes. The cost is no preview or retiming in Unity. This is [Din's decision](reviews/phase-5.md#decision-for-din).
- **Checks.** 70 rule tests and 39 scene tests pass on `74be847`. A fresh clone of that commit with no Unity cache passes the 12 character tests and 8 replays. The replays were saved with the stand-ins in `d2c1ce4` and give the same contacts and score.
- **iPhone 17 Pro.** 60 seconds at full resolution. Median 16.65 ms, 95th percentile 17.12 ms, longest 18.71 ms. The graphics chip averages 9.99 ms.
- **Reviewed.** Five fresh reviewers and five verifiers found no blockers and about twenty real flaws. The visible ones are fixed. The rest are in the [limits](reviews/phase-5.md#limits).
- **Limits restored.** Two test limits were loosened to get a green run, then put back to 200 mm and 20 mm once the slide itself was fixed.

**Carried forward.** An earlier build showed one unexplained 182 ms frame that did not return in three more runs. The graphics chip has under 7 ms to spare on average before the grove is added. No ten-minute phone run yet, so heat is unknown. See-through leaves tint the coats. Unity rewrote `GraphicsSettings.asset` and `MultiplayerManager.asset` with default values and added `ProjectSettings/Packages`. Those are left uncommitted.

**Resume** with Din's notes on Phase 5. After approval, start `Build Phase 6` for the [grove](PHASES.md#phase-6). The [review](reviews/phase-5.md#rebuild-it) lists every command.

## 2026-12-23 | Phase 5 approved

Din said, "Approve Phase 5," when asked to approve it with the custom character files instead of FBX. That accepts [the review](reviews/phase-5.md) from `f5abd4c` and [the change from the plan](reviews/phase-5.md#decision-for-din). This change updates the docs only. The game is unchanged, and the checks were not repeated.

**Carried forward.** The [limits](reviews/phase-5.md#limits) stay listed. For Phase 6, the graphics chip has under 7 ms to spare on average before the grove is added. Watch for the single 182 ms frame, run ten minutes on the phone to learn about heat, and look again at the green tint behind see-through leaves. The detailed character models hold about 39 MB that can be reclaimed.

**Resume** with `Build Phase 6` for the [grove and the iPhone](PHASES.md#phase-6).

## 2026-12-24 | The grove in the game, ready for review

Din said, "Start phase 6 from beginning to end," first on the simulator only and then on his iPhone. The simple forest is replaced by the approved Blender grove. Watch [the chase](../Art/Review/Final/Game.mp4) with [the review](reviews/phase-6.md). Din has not approved this phase.

- **Built.** `5ee0a72` adds [ten forest tiles](../Game/Assets/Grove), three obstacles and their renderer. `09291dd` fixes what the iPhone showed. The approved Blender files are unchanged.
- **Own files again.** The grove is not FBX. Like the [characters](reviews/phase-5.md#decision-for-din), it uses compact files from Blender, because the film's light is stored in every point.
- **Checks.** 70 rule tests and 44 scene tests pass on `09291dd`. A fresh clone with no Unity cache passes the 44 scene tests.
- **iPhone 17 Pro, iOS 27.2.1.** Ten minutes with 42 hits. Median 16.66 ms and 95th percentile 17.04 ms in minute 2, 16.66 and 17.06 ms in minute 10. One late frame in about 36,000. Memory stayed at 139 MB and nothing new was made. No crash, error or heat warning. That run used the code just before `09291dd`. The final build then played one minute with no late frames.
- **Found on the phone.** A pause of 0.27 to 0.32 seconds on the first run after an install, and a late frame at nearly every hit. Both are [fixed](reviews/phase-6.md#fixed-along-the-way).
- **Heat was a false alarm.** The graphics chip reads about 15 ms because the phone lowers its speed to save power. At full speed the same view takes about 7 ms.
- **Reviewed.** Four fresh reviewers and four verifiers. The confirmed flaws are fixed.

**Open.** A new player's run, Airplane Mode, swipes by hand, a relaunch and a screen recording on the phone. Din's view on whether every obstacle reads at speed. Whether to delete the [unused stand-ins](reviews/phase-6.md#limits). A loading screen, which Din suggested, fits [Phase 8](PHASES.md#phase-8). It is no longer needed to hide the pause.

**Resume** with Din's notes on Phase 6. After approval, start `Build Phase 7` for the [screens](PHASES.md#phase-7).

## 2026-12-24 | Phase 6 approved

Din approved Phase 6 with the new player test still listed as open. That accepts [the review](reviews/phase-6.md) from `dd5c1cf`. This change updates the docs only. The game is unchanged, and the checks were not repeated.

**Carried forward.** The [new player test](reviews/phase-6.md#new-player-test) has not been done, so [check A](PRD.md#what-the-build-needs-to-prove) is not complete. No results have been recorded yet for Airplane Mode, swipes by hand, a relaunch or a screen recording on the iPhone. The [limits](reviews/phase-6.md#limits) stay listed, including the unused stand-ins. Phase 7 changes the screens, so repeat the timed iPhone run there.

**Resume** with `Build Phase 7` for the [screens](PHASES.md#phase-7).

## 2026-12-24 | Phase 6 played by hand

Din did the [manual steps](reviews/phase-6.md#try-it) on the iPhone and had a new player try the game. He reported, "All looks good. No issues at all." That closes the open part of [check A](PRD.md#what-the-build-needs-to-prove), so checks A to F have all passed. These results are Din's report. He gave no notes for the separate steps, and no phone recording was added to the project.

This change updates the docs only. Din asked to push it with the rest of Phase 6. The [limits](reviews/phase-6.md#limits) stay listed.

**Resume** with `Build Phase 7` for the [screens](PHASES.md#phase-7).

## 2026-12-24 | Three HUD directions to choose from

Din asked for Codex to make three distinct pictures of the HUD from the game's own frames. He then asked to settle the HUD during a run first and look at the opening screen afterwards. The paused and tagged screens also wait.

- **Made.** [Carved from the grove](../Art/Concept/HUD/01-carved-grove.png), [big toy letters](../Art/Concept/HUD/02-toy-letters.png) and [the chase line](../Art/Concept/HUD/03-chase-line.png), with their [source frames and prompts](../Art/Concept/HUD/prompts.md). Each shows a calm moment in full sun and Luna close under the roots.
- **New in all three.** The HUD shows the best distance during a run and reacts when Luna is close. Neither is in the game today.
- **Checked by eye.** Words, numbers, the Dynamic Island, and that Ottie, Luna and the obstacles stay clear. Not checked on an iPhone, at the narrowest and widest sizes, or in motion. The game is unchanged and no tests were run.
- **Known flaws.** The carved sign hangs too low and one vine runs behind the Dynamic Island. On the chase line, Luna's face needs room behind Ottie's even in the first few meters, so his place on it cannot be exact early in a run.
- **Blocked.** Codex declined a second correction to the carved sign until Din approves it himself, under his Codex approval rule.

**Resume** with Din's pick. Then finish the running HUD, look at the opening screen, and record the design in `DESIGN.md` as [Phase 7](PHASES.md#phase-7) asks.

## 2026-12-24 | Din picked the carved sign, now smaller

Din said, "I like the carved sign more. It's more on brand with the game. However, we need to make it smaller - especially the pause button (it's a secondary action)." That settles the direction. The [smaller version](../Art/Concept/HUD/04-carved-grove-small.png) awaits his review.

- **Changed.** On a 402 point wide iPhone the sign goes from about 244 to 154 points across and the pause button from about 79 to 43. The sign and its tag now end within the top quarter of the screen. Both vines are clear of the Dynamic Island. Sizes are read off the picture.
- **For the build.** Give the pause button a touch area of at least 44 points, larger than its picture. Check the "Best" tag for size on the iPhone. Keep room for four digits.
- **Codex.** It accepted this pass once the prompt quoted Din's own request.

The game is unchanged and no tests were run.

**Resume** with Din's notes on the smaller sign. Then look at the opening screen before building, as Din asked.

## 2026-12-24 | Carved sign approved as the HUD reference

Din said, "looks good! Mark this concept as approved. We'll use this as reference to build later. Right now we're just going for the design direction." That accepts the [smaller carved sign](../Art/Concept/HUD/04-carved-grove-small.png) from `c83fbdf` as a picture to build from. Phase 7 is still open and nothing is built in Unity.

**Resume** with the opening screen. Din asked for three pictures in similar styles, after research on how *Subway Surfers* does it and a discussion with him. Do not generate them before that talk.

## 2026-12-24 | Opening screen research done, pictures wait for Din

[How *Subway Surfers* opens](RESEARCH.md#how-subway-surfers-opens) records what was seen and its limits. Three layouts in the approved carved style were put to Din: a title sign that hangs from the top and becomes the distance sign, a sign standing beside the trail, and large carved letters without a board. No pictures have been made.

**Resume** with Din's answer on the layouts, then generate the three pictures with Codex. Quote his words in the prompt, since Codex asks for his approval.

## 2026-12-24 | Three opening screens to choose from

Din said, "Let's do all 3 and then we'll go deeper into the selected one." Codex made the [hanging sign](../Art/Concept/Opening/01-hanging-sign.png), the [trail sign](../Art/Concept/Opening/02-trail-sign.png) and the [big carved letters](../Art/Concept/Opening/03-carved-letters.png) over the real opening frame, with [these prompts](../Art/Concept/Opening/prompts.md).

- **Checked by eye.** Words, Ottie, Luna and the Dynamic Island. Not checked on an iPhone, at other screen sizes or in motion. The game is unchanged and no tests were run.
- **To fix on the one he picks.** In all three the button fills close to 90 percent of the screen width instead of 70, and sits close to Ottie's feet.

**Resume** with Din's pick, then refine that one. The paused and tagged screens still wait.

## 2026-12-24 | Din picked the trail sign, with plain "Tap to run"

Din said, "The trail sign looks the best here. However I don't like the 'tap to run' sign." He asked for "just plain white letters in a beautiful font that matches the vibe that flashes slowly and subtly". The [new picture](../Art/Concept/Opening/04-trail-sign-tap.png) and [moving preview](../Art/Concept/Opening/04-trail-sign-tap.mp4) await his review.

- **Changed.** The red button is gone. The words are set in National Park Bold and fade between solid and 55 percent every 3 seconds. [Three other fonts](../Art/Concept/Opening/05-tap-fonts.png) are there to compare.
- **For the build.** Tapping anywhere already starts the run, so no button is needed. Keep the words solid when Reduce Motion is on. White on the bare sunny path measures only 1.7 to 1 at its brightest spot and 3.1 to 1 at the middle value, before the text's shadow. The picture relies on leaf shade across the path that the game does not have there yet.
- **Still to solve.** The sign is a new 3D object. It has to fit the real trees and the camera's 1.2 second swing.

The game is unchanged and no tests were run.

**Resume** with Din's notes on this version. The paused and tagged screens still wait.

## 2026-12-24 | "Tap to run" in Lilita One, smaller

Din said, "I like the lilita one for the font. Let's do that and make it smaller, more subtle." The [picture](../Art/Concept/Opening/04-trail-sign-tap.png) and [preview](../Art/Concept/Opening/04-trail-sign-tap.mp4) are redone in place and await his review.

- **Changed.** Lilita One at about 32 points, down from 43 in National Park Bold. The shadow is fainter. The pulse goes from solid to 60 percent and back every 3.5 seconds.
- **For the build.** Lilita One is already in Din's SuperOttie project with its license. Bring both files over. The [readability and sign notes](#2026-12-24--din-picked-the-trail-sign-with-plain-tap-to-run) from the last entry still apply, more so at this size.

The game is unchanged and no tests were run.

**Resume** with Din's notes on this version. The paused and tagged screens still wait.

## 2026-12-24 | "Tap to run" one step subtler

Din asked for "One more step down in size and strength, same font". The [picture](../Art/Concept/Opening/04-trail-sign-tap.png) and [preview](../Art/Concept/Opening/04-trail-sign-tap.mp4) are redone in place and await his review.

- **Changed.** Lilita One at about 25 points, down from 32. The white peaks at 90 percent and dips to 54 percent every 3.5 seconds. The shadow is barely visible.
- **For the build.** This is about as faint as the words should go. Check them on the iPhone in full sun, where the path has no leaf shade yet, before going any lower.

The game is unchanged and no tests were run.

**Resume** with Din's notes on this version. The paused and tagged screens still wait.

## 2026-12-24 | Opening screen approved as a reference

Din said, "approved! Mark this as reference for when we build it." That accepts the [trail sign with plain "Tap to run"](../Art/Concept/Opening/04-trail-sign-tap.png) and its [slow pulse](../Art/Concept/Opening/04-trail-sign-tap.mp4) from `bb3f37e` as a picture to build from. The build notes in the entries above still apply. Phase 7 is still open and nothing is built in Unity.

He then asked for three loading screen pictures. That is [Phase 8](PHASES.md#phase-8) work, brought forward for the design only.

## 2026-12-24 | Three loading screens and the launch time

Codex made [three loading screens](../Art/Concept/Loading/00-on-a-phone.png): first light, a nap before the run and the chase. The [prompts](../Art/Concept/Loading/prompts.md) are saved. They were checked by eye only.

**Launch time.** Din asked for it on his iPhone 17 Pro, using the installed Phase 6 build. Seven launches in a row, each after the app was closed, reached "app active" 0.49 to 0.51 seconds after the phone reported the launch. The check finished its first message in 1.14 to 1.46 seconds, and that includes a one second wait of its own. So the game is ready in roughly half a second.

- **Not covered.** The first launch after an install or a restart, older iPhones, and the exact moment the first picture appears. An App Launch trace in Instruments ran for over three minutes without finishing and was stopped.
- **Decision.** Din said, "Even if the launch is instant a loading screen, even tho fake, is a better experience than being sent straight into the game". [Phase 8](PHASES.md#phase-8) used to say never to add a delay for it, and now records his choice.
- **Open.** How long it stays, and whether it moves. Din asked about using a film. iOS shows only a still at first, so a film would have to start from a matching picture.

The game is unchanged and no Unity tests were run.

**Resume** with Din's pick. The paused and tagged screens still wait.

## 2026-12-24 | The chase, with three progress bars

Din picked [the chase](../Art/Concept/Loading/03-chase.png) for the loading screen because it "gives the player a glimpse into what the game is". He asked for a progress bar that matches the forest.

Codex painted [three bars](../Art/Concept/Loading/07-bars-on-a-phone.png): honey in a branch, a growing vine and carved wood with leaf green. They sit on the original picture, so the characters are unchanged. Checked by eye only.

- **For the build.** The bar must reach the end just as the screen changes and never move backward. The game loads in about half a second on his iPhone, so the bar mostly follows the chosen time, and must wait near the end if loading takes longer.
- **Approval.** Din asked for his approval to be passed along to Codex "for all images in this conversation". It covers pictures only.

The game is unchanged and no Unity tests were run.

**Resume** with Din's pick of bar, then show it filling.

## 2026-12-24 | Honey progress bar in motion

Din picked the honey bar and asked to see it flow "along the hollow branch, over about 2 seconds". The [preview](../Art/Concept/Loading/08-chase-honey.mp4) shows it on the chase picture. Frames from empty to full were checked by eye.

- **For the build.** Use three layers: the empty branch, the honey and its rounded front. The branch is about 310 points wide on a 402 point wide iPhone, just over three quarters of the screen. The final picture and bar need sharper versions for a 1206 pixel wide iPhone.

The game is unchanged and no Unity tests were run.

**Resume** with Din's review of the preview.

## 2026-12-24 | Loading screen approved as a reference

Din said, "looks amazing! approved. Keep this as reference". That accepts [the chase with the honey bar](../Art/Concept/Loading/08-chase-honey.mp4) from `92fbef7`, filling over 2 seconds, as a picture to build from. Nothing is built in Unity. He asked for the game over screen next, then pause.

## 2026-12-24 | Three game over screens

Din asked for game over first, then pause. Codex made [three pictures](../Art/Concept/GameOver/00-side-by-side.png) over the real tag moment: a hanging sign, a trail marker and Luna's paw print. The [prompts](../Art/Concept/GameOver/prompts.md) are saved. Wording and characters were checked by eye only.

- **Same facts as today.** The tag line, the distance, the best and one retry. "Tap to run again" replaces the red button, to match the opening screen he approved.
- **For the build.** A swipe or tap made just as Luna catches Ottie must not skip the result. The sign needs a version for a new best, which is not pictured yet, and room for four digits.

The game is unchanged and no Unity tests were run.

**Resume** with Din's pick, then the pause screen.

## 2026-12-24 | Paw print refined, and three pause screens

Din picked the paw print for game over. The [refined sign and its new best version](../Art/Concept/GameOver/06-both.png) await his review. A new best fills the distance with honey and lets more daisies bloom.

Codex also made [three pause screens](../Art/Concept/Pause/00-side-by-side.png) over a real mid-run frame. Ottie, Luna and the next stump stay uncovered in all of them. Wording and characters were checked by eye only.

- **For the build.** Today only the large button resumes a run. "Tap to keep running" would let a tap anywhere resume it, so agree that with Din. Consider a short count before the run moves again, so the player can find Ottie first. An obstacle can sit behind the words on the path at other moments.

The game is unchanged and no Unity tests were run.

**Resume** with Din's review of the paw print and his pause pick.

## 2026-12-24 | Game over and pause approved as references

Din picked the resting sign and said, "Approve it and both paw print signs as build references". Every screen now has an approved picture to build from. Nothing is built in Unity.

| Screen | Reference | Phase |
| --- | --- | --- |
| Loading | [The chase with the honey bar](../Art/Concept/Loading/08-chase-honey.mp4) | [8](PHASES.md#phase-8) |
| Opening | [Trail sign](../Art/Concept/Opening/04-trail-sign-tap.png) and its [pulse](../Art/Concept/Opening/04-trail-sign-tap.mp4) | [7](PHASES.md#phase-7) |
| During a run | [Small carved signs](../Art/Concept/HUD/04-carved-grove-small.png) | 7 |
| Paused | [Resting sign](../Art/Concept/Pause/01-resting-sign.png) | 7 |
| Game over | [Paw print](../Art/Concept/GameOver/04-paw-print-refined.png) | 7 |
| New best | [Paw print with honey](../Art/Concept/GameOver/05-paw-print-new-best.png) | 7 |

**Still open.** Whether a tap anywhere resumes a paused run, and whether a 3, 2, 1 count comes first. Both were suggested to Din and he has not decided.

**Resume** by recording the type, colors, spacing and shapes in `DESIGN.md`, then building Phase 7 when Din says so.

## 2026-12-24 | Three app icon ideas

Din said, "Let's finish the whole design first. We'll do the app icon, splash screen and then write the design.md". Unity waits until that is done.

Codex made [three icon ideas](../Art/Concept/Icon/00-at-real-size.png): the grin, right behind you and in the glasses. They were compared by eye on a made-up home screen and down to 20 points.

- **Splash.** Apple's [launch guidance](https://developer.apple.com/design/human-interface-guidelines/launching) asks for a launch screen that looks like the first screen, with no text or logo. The likely answer is the approved chase picture without the word or the bar, so nothing jumps when they appear. Din has not decided.

The game is unchanged and no Unity tests were run.

**Resume** with Din's icon pick, then the splash, then `DESIGN.md`.

## 2026-12-24 | The grin in dark mode and Liquid Glass

Din picked the grin for the app icon. It is now a layered [Icon Composer file](../Art/Concept/Icon/Ottie.icon/icon.json) with default, dark, clear and tinted styles, all on [one sheet](../Art/Concept/Icon/06-all-styles.png).

- **Checked.** Rendered with Apple's tool. Default, dark, clear and tinted were also viewed on the home screen of an iPhone 18 Pro Max simulator on iOS 27. The throwaway apps were removed and the simulator was set back to its default style.
- **Not checked.** Din's own iPhone, older iOS versions, and whether Unity's iOS export accepts an `.icon` file or needs it added to the Xcode project after each build.

The game is unchanged and no Unity tests were run.

**Resume** with Din's review of the icon, then the splash, then `DESIGN.md`.

## 2026-12-24 | Splash and DESIGN.md

The last two parts of the design are ready for Din's review.

- **Splash.** The approved chase picture with no word or bar, so the loading screen appears over it with no jump. A [film of the whole launch](../Art/Concept/Splash/02-launch.mp4) shows it. The two pictures are identical above the word. This was made with a script from approved pictures, not a new generation.
- **[DESIGN.md](DESIGN.md).** Type, colors, sizes, shapes, motion and wording for every screen. Colors and sizes were read off the approved pictures. Text widths were calculated from the font.
- **Engraved words.** Din said, "The words have to look engraved into the wood as well! That's an important design note". It is now a [rule for every sign](DESIGN.md#engraved-words), including the live distance.
- **Lettering.** The painted words match no font and live numbers need one, so the page proposes Lilita One. The [test](../Art/Concept/Pause/04-lilita-one-test.png) engraves it on the paused and run signs. Din has not decided on the font for signs.
- **Not checked.** Nothing has run on an iPhone or in Unity. The motion for signs and Luna's ears is only a proposal.

The game is unchanged and no Unity tests were run.

**Resume** with Din's review of the icon styles, splash and `DESIGN.md`, and his answers to its [open questions](DESIGN.md#still-open). Build Phase 7 only when he says so.

## 2026-12-24 | Design approved, build Phase 7 next

Din said, "Approved! I'll start in a fresh conversation". That accepts the icon styles, the splash and launch, and [DESIGN.md](DESIGN.md) from `8ac751b`. The message he answered also suggested Lilita One for the signs, and a tap anywhere with a 3, 2, 1 count to resume. Both are recorded as accepted with it.

This change updates the docs only. The game is unchanged, and no tests were run.

- **First, try the riskiest part.** Build the distance sign with [engraved digits](DESIGN.md#engraved-words) that change during a run, and look at it on the iPhone in full sun and under the roots.
- **Art to make.** The pictures are concepts at phone size with the scene behind them. The game needs separate, sharper, see-through signs without words, plus the engraved letters and digits.
- **Behavior that changes.** Paused resumes from a tap anywhere, after a count. A new best gets its own sign. The best distance shows during a run. Luna's ears rise over the sign when she is close. A tap just after the tag must not skip the result.
- **Then.** Work through [Check when building](DESIGN.md#check-when-building). The loading screen, splash and icon belong to [Phase 8](PHASES.md#phase-8).

**Resume** with `Build Phase 7` for the [screens](PHASES.md#phase-7).

## 2026-12-24 | All design work moves into Phase 7

Din said, "phase 8 could be review and improvement list and all the design stuff go into phase 7".

- **[Phase 7](PHASES.md#phase-7)** now builds the whole approved design: the screens, splash, loading screen and app icon.
- **[Phase 8](PHASES.md#phase-8)** is the review of the whole game with Din and the ranked list of improvements.
- **Settings and sound** are topics for that review. They have no design and Din has not said what he wants from them.

This replaces the Phase 8 split in the [entry above](#2026-12-24--design-approved-build-phase-7-next). Its build notes still apply. Docs only, so no tests were run.

**Resume** with `Build Phase 7` for the [approved design](PHASES.md#phase-7).

## 2026-12-24 | Phase 7 is built

The whole approved design is in the game and on the iPhone 17 Pro. Din has not reviewed it yet. The [review](reviews/phase-7.md) has the films, pictures, checks and commands.

- **Art.** Din said, "you have my approval for any art! Just ping me and show me". Codex redrew the approved signs without words or background, with the [prompts recorded](../Art/UI/prompts.md). Each part was shown to Din as it was made.
- **Engraved letters.** A script carves each letter once from Lilita One, and the game places them. Checked on the iPhone in sun and under the roots.
- **Opening sign.** Din noticed it was missing from an early build. It is now a real board in the grove, with the approved picture laid on it.
- **Launch.** The loading screen is up about half a second after the app starts, measured on the iPhone. Unity left a black second before its first picture in development builds, so [LaunchCover.mm](../Game/Assets/Plugins/iOS/LaunchCover.mm) keeps the splash up until Unity has drawn.
- **App icon.** Unity 6000.7 has no support for Icon Composer files. [IosLaunch.cs](../Game/Assets/Editor/IosLaunch.cs) adds ours after every export.
- **Taps.** An independent review found that a swipe up to leave the app also counted as the tap to resume. Now only a finger that stays put is a tap, on every screen.
- **Last code review.** It found no crash, leak or shader defect. Its five small findings are fixed: two rare cases around leaving the app, and three gaps in tests and checks.
- **Speed.** Ten minutes on the iPhone match Phase 6 on median, 95th percentile, graphics time and memory. There were four late frames instead of one, with no cause found.
- **Decision for Din.** The [design table and the approved picture disagree](reviews/phase-7.md#where-it-differs) about the result sign by 13 points. The game follows the picture.
- **Not checked.** The launch filmed on the iPhone, the icon styles on Din's iPhone, iOS before 27 and a new player with these screens.

**Four fixes.** After the first handoff Din asked for all four suggested fixes: a brighter "Tap to run", Ottie's whole tail after a tag, a result with no best that fills its sign, and a larger "Best" during a run. The [review](reviews/phase-7.md#four-fixes-din-asked-for) shows them.

- The third can only happen in the game's own test runs, which was missed when it was suggested. A real first run shows "New best!".
- The camera turns toward a side lane instead of sliding, because [the grove was trimmed](../Art/Tools/see_grove_game.swift) to what the middle of the trail can see.
- All 140 tests pass. The final build ran a minute on the iPhone without a late frame, and the replay still ends at 131 m.

**Resume** with Din's review of [Phase 7](reviews/phase-7.md#try-it), above all the 3, 2, 1 count. Run `Build Phase 8` only when Din says so.

## 2026-12-24 | Phase 7 is approved

Din said, "Accept Phase 7". That accepts the [finished screens, launch and app icon](reviews/phase-7.md) from `c1bae50`, with the four fixes and the 3, 2, 1 count that never had its own picture.

These were [not checked](reviews/phase-7.md#not-checked) and stay open for Phase 8: the launch filmed on the iPhone, the icon styles on Din's iPhone, iOS before 27 and a new player with these screens. The cause of the [four late frames](reviews/phase-7.md#speed) in ten minutes is also unknown.

**Resume** with `Build Phase 8`, the [review and improvement list](PHASES.md#phase-8), when Din asks for it.

## 2026-12-24 | The film look is ready for review

Before going to bed Din asked to "optimize the game as much as you can so we can get Ottie, Luna and the Grove as close to the film as possible". The work is on the branch `film-look`, from `9739166`. It is not merged or pushed, and Din has not reviewed it. The [review](reviews/film-look.md) has the pictures, checks and limits.

- **Method.** Three builders worked apart on the coats, the surfaces and the plants, each checked against the film by a fresh reviewer and then improved. After the merge, four new reviewers and four doubters looked at the whole. Two more rounds fixed what they confirmed.
- **Coats.** [coat_paint.py](../Art/Tools/coat_paint.py) paints the film's hairs into a picture for each fur mesh. This replaced the strand noise block. The light on the coats is fitted to film pictures in [CoatLight.cs](../Game/Assets/Scripts/Game/Actors/CoatLight.cs).
- **Luna is lighter than the film in the shade, on purpose.** The match was right but unreadable on the result screen. Din may prefer the darker one. The values are in the same file.
- **Branches vanish behind Ottie.** This closes the green tint left open since Phase 5. A trunk or branch now fades to nothing once it is wholly behind him. Before that it stays faintly visible, since he could still run into it.
- **Bloom was tried and dropped.** On saved pictures it moved the colors away from the film and was barely visible.
- **Speed.** At full clock the opening went from 15.5 to 12.3 ms and the chase from 6.0 to 5.75 ms. The first merged build had one late frame of 40 ms, because the iPhone's shader list no longer matched. It was recorded again as the last step, and must be after any change to a shader, a mesh layout or a material.
- **Tests.** 70 rule tests and 69 scene tests pass, with the usual one skipped. The final build ran ten minutes on the iPhone with a median of 16.66 ms, two late frames and 139 MB. That build is on the phone, and the best of 849 m is kept.

**Resume** with Din's review of the [film look](reviews/film-look.md#try-it), above all Luna in the shade. If Din approves, merge `film-look` into `main`. Run `Build Phase 8` only when Din says so.

## 2026-12-24 | The film look is approved

Din said, "The optimization was a success! Looks amazing. Now push and merge to main". That accepts the [film look](reviews/film-look.md) from `c638a2f`. `main` had not changed since the branch began, so the merge is a fast-forward and the tested files are the merged files. Only docs changed after the tests, so they were not run again.

Din did not comment on Luna being lighter than the film in the shade, so she stays that way.

**Resume** with `Build Phase 8`, the [review and improvement list](PHASES.md#phase-8), when Din asks for it.

## 2026-12-24 | Phase 8 begins with a harder run

Din said the game "is too easy currently". He suggested boulders that roll toward the player and big logs Ottie can jump on top of.

- **Decision.** From three versions Din picked "Rising pace, boulders, and big logs with ramps. Pictures of both come first". The [brief](PRD.md#scope-from-din) now says so. Ramps replace jumping up, because Ottie's jump peaks at 0.69 m and a log that feels big is about 1 m high.
- **Pictures.** Codex drew [four boulders](../Art/Concept/Boulder/00-side-by-side.png) and the [big log](../Art/Concept/BigLog/00-side-by-side.png) with both ends, each in real game frames in sun and shade. Blocks at the true sizes, rendered in Unity, fixed their scale. Checked by eye, and the boulders also by [color distance](reviews/phase-8.md#the-four-boulders).
- **Approval.** Din said, "You have my permission for any art in this conversation". It covers pictures only.
- **Not done.** Nothing in the game changed and no Unity tests were run. Settings and sound are not discussed yet.

**Resume** with Din's pick of a boulder and his view of the log. Then plan the [suggested order](reviews/phase-8.md#order) as phases.

## 2026-12-24 | The mossy boulder and three new phases

- **Decision.** Din said, "we're gonna go with Mossy fieldstone for the boulder".
- **Redrawn.** The first picture was the closest in color to the trail and looked a bit like a globe. Codex redrew it with cool, pale stone and moss along the cracks. Its [color distance from the trail](reviews/phase-8.md#the-four-boulders) went from 17 to 44 in the sun and from 17 to 39 in the shade. Din has not approved the redraw yet, and has not commented on the big log.
- **Phases.** The work is now [Phase 9](PHASES.md#phase-9) for the pace, [Phase 10](PHASES.md#phase-10) for boulders and [Phase 11](PHASES.md#phase-11) for big logs. The plan and tracker list them.
- **Not done.** Nothing in the game changed and no Unity tests were run.

**Resume** with Din's view of the redrawn boulder and the log, then `Build Phase 9`. Phase 9 needs neither picture.

## 2026-12-24 | Strawberries and three powerups are approved as pictures

In a separate conversation Din asked to "make the game more fun", with coins and powerups like Subway Surfers as the example.

- **Decision.** He picked strawberries with a yarn ball, fireflies and a belly slide. A bouncy mushroom waits for a second round.
- **Pictures.** Codex drew each [pickup and its moment in the game](../Art/Concept/Powerups/00-side-by-side.png) on real frames. Din answered "Approve them all". The [review](reviews/powerups.md) has the rules, starting values and prompts.
- **Brief.** It now lists them, to build after the harder run.
- **Open.** What strawberries are for, whether the yarn also sends Luna away when she is already close, and how the belly slide ends.
- **Not done.** Nothing in the game changed and no Unity tests were run. The work has no phase yet.

**Resume** stays with the [entry above](#2026-12-24--the-mossy-boulder-and-three-new-phases): the redrawn boulder and the log, then `Build Phase 9`.

## 2026-12-24 | The boulder and log pictures are approved

Din said, "Approve both". That accepts the [redrawn mossy boulder](../Art/Concept/Boulder/05-fieldstone-v2.png) and the [big log](../Art/Concept/BigLog/01-big-log.png) as the pictures to model from in Phases 10 and 11.

**Resume** with the talk about settings and sound, the last open part of [Phase 8](PHASES.md#phase-8). `Build Phase 9` can start at any time.

## 2026-12-24 | Woodland caper for the music

In a separate conversation Din asked for music that follows the chase, vibration for the tap and hits, and small sounds for jumps and slides, with Codex making the audio.

- **Decision.** From three styles he picked Woodland caper: plucked strings, marimba and clarinet. The rest of the [design](reviews/sound.md) is proposed, not approved.
- **Prompts.** The [tune, stings and sounds](../Art/Sound/prompts.md) are written. Codex CLI 0.177.1 reports that it can call its Sound tool.
- **Blocker.** Nothing is generated. Codex stopped at Din's own rule that it needs his explicit approval first.
- **Not done.** Nothing in the game changed and no Unity tests were run.

**Resume** with Din's approval to generate the tune. The harder run still resumes from [its own entry](#2026-12-24--the-mossy-boulder-and-three-new-phases).

## 2026-12-24 | Strawberries are a count, and two phases for the powerups

- **Decision.** Din said of the strawberries, "Just a count for now. We'll add outfits later".
- **Phases.** [Phase 12](PHASES.md#phase-12) has the strawberries and fireflies. [Phase 13](PHASES.md#phase-13) has the yarn ball and belly slide, which need new animation. Both follow the big logs.
- **Proposed.** The yarn saves Ottie even when Luna is already close, and the slide ends only just after a row. Din has not judged these [rules](reviews/powerups.md#proposed-rules) yet.
- **Not done.** Docs only. Nothing in the game changed and no tests were run.

**Resume** stays with settings and sound in [Phase 8](PHASES.md#phase-8). `Build Phase 9` can start at any time.

## 2026-12-24 | Pictures of the settings sign

- **Decision.** Din picked "Music, Sounds and Vibration, opened from the opening and paused screens. No reset".
- **Pictures.** Codex drew the [button and the open sign](../Art/Concept/Settings/00-side-by-side.png) on the game's own opening and paused screens. Wording, both switch states in grayscale and what stays uncovered were checked by eye. Din has not approved them yet.
- **For the build.** The [rules](reviews/phase-8.md#settings) are written down, with two sizes in the picture that need correcting.
- **Not done.** Nothing in the game changed and no Unity tests were run.

**Resume** with Din's view of the settings pictures. The music and sounds go on in [their own conversation](reviews/sound.md). `Build Phase 9` can start at any time.

## 2026-12-24 | The settings sign is approved

Din said, "Approve it". That accepts the [settings button and sign](../Art/Concept/Settings/00-side-by-side.png) with their [rules](reviews/phase-8.md#settings). [DESIGN.md](DESIGN.md#screens) lists them. The sign has no phase yet, and should be built with the music and sounds, because the switches do nothing without them.

Only [sound](reviews/sound.md) is still open in Phase 8, in its own conversation. Nothing in the game changed here and no Unity tests were run.

**Resume** with the sound design. `Build Phase 9` runs in a conversation of its own.

## 2026-12-24 | Two takes of the tune

- **Approval.** Din said, "I approve two takes of the tune, calm and chase. Sounds wait for my pick".
- **Made.** Both [takes](../Art/Sound/prompts.md#takes) hold 150 beats per minute, and the calm and chase versions line up. Take A's chase seems to be in another key.
- **Working files.** The clips, 51.2 second loops and pretend runs are in `.work/sound`, which Git ignores. Codex's sandbox has no network, so `fetch.py` there saves each clip from the job's results.
- **Not done.** No sound effects were made, nothing in the game changed and no Unity tests were run.

**Resume** with Din's pick of a take. The three short pieces and the sounds follow.

## 2026-12-24 | The music and sounds are made

- **Approval.** Din said, "Use take B. Codex may make the three short pieces and ten sounds to go with it". He then stepped away and said, "finish up with the task and pick your favourite ones! I trust your taste".
- **Made.** [The tune's two loops, three short pieces and ten sounds](../Art/Sound/prompts.md), 28 files in Git LFS, with six runners-up in [Spare](../Art/Sound/Spare).
- **Made twice.** The three short pieces were single notes at first and the forest hissed.
- **Changed.** Take B's chase was hardly more tense than its calm version. It now uses only its tense half, with the drums from take A.
- **Checked.** Tempo, loop joins, notes and loudness on a small speaker were measured. Codex also listened to numbered clips without their names. No person has listened, and nothing was played on an iPhone.
- **Not done.** Nothing in the game changed and no Unity tests were run. Vibration is designed but not built.

**Resume** with Din listening to the sounds and approving the [plan](reviews/sound.md) for putting them in the game with the settings sign. That work still needs a phase.

## 2026-12-24 | Phase 9 in the simulator

- **Asked.** Din said to build Phase 9 with full creative freedom inside the approved plan, and "Simulator only tests for now". Din was away while it was built.
- **Made.** Speed climbs from 8 to 11 m/s over 1,000 m and rows come closer, with nine new patterns. The [review](reviews/phase-9.md) has the film, the table and the checks. `Pace` is the one source of speed and `Challenge` holds the numbers.
- **Row time.** It aims for 1.3 seconds and averages 1.6 at the hardest, because rows after a center trunk or a branch need more room. The fairness check was not loosened.
- **Saved runs in later phases.** Every log now says which phase's rules it was played with. `Challenge.Rules` is 9, and each pattern's `Since` names the phase that added it. Phases 10 and 11 raise `Rules`, append their patterns with their own number and keep the old way for lower numbers. This was chosen over an on or off value for each new kind of row, because it also covers changed spacing or odds. Three Phase 9 runs, seeds 5, 18 and 41, are saved as replay tests, and another test fails if the trail of any earlier phase changes. A log from before Phase 9 replays on the steady trail.
- **Changed from approved work.** The sweep into a slide takes 0.10 seconds, was 0.06. The old value snapped at top speed, and now and then at 8 m/s too.
- **Checked.** All 85 rule tests and 86 scene tests, in copies of the project so they could run side by side. The last change was to one scene test, which was run again by itself. Four reviewers read the work and others doubted their findings. The simulator ran the opening, a run, a tag, a retry, pause and resume, and a pilot run of 1,492 m.
- **For the sound.** Ottie takes 5.5 steps a second at the top, up from 5. The tempo of 150 fits only the start.
- **Not done.** No iPhone build and no ten-minute timing. No person has played it. Din's best of 849 m was not touched.

**Resume** `Build Phase 9` with the iPhone: build, install over the old app, time ten minutes against the [film look](reviews/film-look.md#ten-minutes) and add the result to the [review](reviews/phase-9.md#still-open). Then Din plays it, settles the numbers and decides about the 849 m best. New numbers go in both `RunSettings.asset` and `Challenge.cs`, and the tests that name the old ones need them too. Saved runs carry their own numbers, so they stay the same.

## 2026-12-24 | Phase 10 in the simulator

- **Asked.** Built while Din was away, under the same words as Phase 9: full creative freedom inside the approved plan, and "Simulator only tests for now".
- **Made.** Boulders roll toward Ottie at 4 m/s, with eight new patterns and a first one that comes alone. The [review](reviews/phase-10.md) has the film, the numbers and the questions for Din.
- **Commits.** `7d8fa8d` has the rules, the trail and how they are drawn. `5cccba3` has the model in `Grove.blend` and its scripts. `1b63984` has the fixes from the review.
- **How a boulder moves.** `Course.Place` works out where it is from a row, a lane and a clock. The clock comes from `RunSim.Clock`, the same one Ottie's distance uses. `Row.Distance` is where it meets him. `Course.Boulders` gives the lane and the stretch each boulder needs.
- **Rows can wait.** The trail moves a row back when it would stand in a boulder's lane. With the present numbers and patterns that is rare.
- **Rules are 10.** Logs carry three more numbers: the boulder's speed, how far in the first one comes and the clear time before it. Seeds 2, 13 and 31 are saved as replay tests. Runs from Phases 8 and 9 give the same trails as before.
- **Changed from approved work.** The dark patch under every obstacle has a new depth setting. Only the boulder uses it, so the others look the same.
- **Measured differently.** The Phase 9 test of empty lanes no longer counts a lane that has to stay empty for a boulder, though the boulder has gone by when Ottie gets there. Counted as in Phase 9, 34% of rows have an empty lane at full speed, over its limit of 30%. The new way gives 26%. The middle of the run is about 15 points more open. The boulder has to stand out without its dust. With it the check fails, at 60% against 75%. The limits have the same numbers as before. The [review](reviews/phase-10.md#changed-checks) has the tables, and Din decides about the more open trail.
- **Checked.** All 103 rule tests and 96 scene tests on the real project, the Blender checks, and in the simulator the opening, a run, a tag, a retry, pause and resume, and a pilot run of 1,272 m. Four reviewers read the work and four more doubted their findings.
- **Not done.** No iPhone build, timing or shader list. No person has played it. Boulders have no sound, and the [sound plan](reviews/sound.md) does not name one.

**Resume** `Build Phase 10` with the iPhone, together with [Phase 9](reviews/phase-9.md#still-open): build, record the [shader list](reviews/phase-10.md#still-open) again and check that it names the boulder and its dust, then time ten minutes. Then Din plays it and answers the [questions](reviews/phase-10.md#for-din-to-judge). New numbers go in `RunSettings.asset` and in `Challenge.cs` or `MoveSettings.cs`. `Build Phase 11` can start before that, in its own conversation.

## 2026-12-24 | Phases 9 and 10 on the iPhone

- **Asked.** Din is back and the phone may be used. Din also said: "Make sure to optimize so a fresh install for a new player doesn't get the freeze" and "longer Loading screen is fine! Players expect a loading screen for games".
- **Installed.** A normal build of `61be46e` over the old app, then the same one with a new shader list. Din's saved data was backed up first. The best was 849 m and survived. Din then ran 1,542 m.
- **Din said** "I played it! Looks amazing. No freeze this time. I'm done playing". Acceptance is still open.
- **The freeze.** The first boulder stopped the first run for 198.9 ms, because the shader list did not name the boulder, the faded boulder and the dust. With a new list the longest frame is 17.7 ms. Both were measured with nothing kept by iOS. The [review](reviews/phase-10.md#on-the-iphone) has the table and the method.
- **Not in the game yet.** Phase 11 is changing `Game/` and adds shaders, so it records the list as its last step. The list, a test that names missing shaders, a check for a new player's first run and the steps are in the shared notes, in `phase-10-first-launch`.
- **Ten minutes, first try.** Not finished. The phone was warm from play and seven runs. iOS reported "Serious" heat, Unity lowered the game to 30 frames a second, and Din left the game at 4:40. No times were saved.
- **Ten minutes, from a cool start.** 6,442 m, a median of 16.66 ms, one late frame of 29 ms and Nominal heat to the end. The [review](reviews/phase-10.md#the-ten-minutes) compares it with the film look.
- **Fresh install.** Measured with a test app that has its own ID. The old list froze the first run three times, at up to 198.5 ms. The new one never froze at a boulder, and loading takes as long as before.
- **Not explained.** One of five fresh installs with the new list had [two slow seconds](reviews/phase-10.md#two-slow-seconds) at the start. Three more tries did not bring it back. Low Power Mode is a likely cause, but no run recorded it at that time. Din could not see when it came on and estimates a few seconds to a minute before the phone locked at about 17:59. The ten minutes ended at 17:46.
- **Low Power Mode, tested.** With it on, every launch is less smooth for about seven seconds and then holds 60 frames a second. A fresh install loads in 8.1 to 8.6 s. No boulder froze it. The [review](reviews/phase-10.md#low-power-mode) has the numbers.
- **Din as a new player** said: "Game looks good! I do have one little request. The game feels too easy once you've played it a couple times like I did. I feel like we could make the game progressively harder every 500m. Maybe more obstacles or just faster. Around 5000m it should be playable but hard to keep up." They mentioned no freeze. Acceptance is still open. The harder pace is its own step after Phase 11, and it answers the question about the more open trail.
- **On the phone now.** The normal build of `61be46e` with the new list, installed fresh at 18:12 because Din asked to start as a new player. The best of 1,542 m is gone from the phone on purpose. Do not put it back. The test app is removed.

**Resume** when Phase 11 has its last shader. Record the list again, add the test for missing shaders and measure a fresh install with the steps in the shared notes. Din answers the [questions](reviews/phase-10.md#for-din-to-judge) and settles the Phase 9 numbers.

## 2026-12-24 | Phase 11, the plain logs

- **Asked.** Built under the same words as Phases 9 and 10: full creative freedom inside the approved plan, and nothing on the iPhone from this session.
- **Made.** Big logs with a ramp or a blunt end, as plain shapes. Ottie runs up, along the top and off, and Luna, the camera, the shadows and the tag follow. [The plain film](../Art/Review/BigLog/Plain.mp4) shows all 19 ways on and off, in sun and in shade.
- **Rules are 11.** Seeds 4, 17 and 23 are saved as replay tests. Trails of earlier phases are unchanged.
- **Checked.** 153 rule tests and 146 scene tests on the real project. 15 more only save films and replays.

**Resume** `Build Phase 11` with the model. `Art/Tools/big_log_assets.py` has the recipe. Then pack the grove again for the higher camera, have the work reviewed, make the last film and write `docs/reviews/phase-11.md`.

## 2026-12-24 | Phase 11, both ends modeled

- **The model.** `Art/World/Grove.blend` has the ramp, the blunt end and the middle piece, each with three levels of detail. Nothing else in the file changed, and both the [big log check](../Art/Tools/check_grove_big_log.py) and the [grove check](../Art/Tools/check_grove.py) pass on it.
- **The grove** is packed again for the camera that now rises to 3.10 m. No hole shows from the trail or from a log in 1,932 pictures.
- **Checked** in copies of the project: 7 grove, 4 scene and 61 big log checks pass. Every log stands out in every tile, and at least 55% of the near end looks different between a ramp and a blunt end, up to 44 m away.
- **Four reviewers read the work.** This commit fixes what they found in the pictures: a tag between two logs left both of them standing in the wood, Luna sank through a log on her way down to him, the wrong dodge played after a bump, and a few smaller ones. Three new ways to be tagged now run in the checks.
- **Still to fix, in the rules.** A jump swiped while he falls off the end of a log can use up the time for the next row. The checker missed it because it tries only every sixth moment. One row can also count twice, by its trunk and by the log beside it.

**Resume** `Build Phase 11` with those two rules, then the last film, `docs/reviews/phase-11.md`, the tracker and the whole test suite.

## 2026-12-24 | Phase 10 approved

- **Din said** "perfect! Phase 10 is approved." The words came through the session that coordinates Phases 9 to 13.
- **Values.** Din did not comment on the first seven [questions](reviews/phase-10.md#for-din-to-judge), so those values stay. The harder pace after Phase 11 answers the eighth.
- **Phase 9 is not approved.** Its pace will change.
- **Still open.** A build from this repository freezes at the first boulder until Phase 11 records the shader list.

**Resume** `Build Phase 11` as its [entry above](#2026-12-24--phase-11-both-ends-modeled) says.

## 2026-12-24 | Phase 11, reviewed and filmed

- **Both rules are fixed.** There are now 1.5 seconds after a big log, so a jump swiped while he falls off it still leaves time for the next row. The checker now also tries the last moments on a log and the first ones of the fall. A row and the logs that start in it count once. 3,000 trails to 1,100 m have none of these left. The old spacing had them in at least 105 of 300.
- **Rules stay at 11**, because no build with them has left this Mac. The fingerprint and the saved runs 4, 17 and 23 were made again, and now include a scramble and a bump.
- **More open than Phase 9, fuller than Phase 10.** At full speed 32% of rows have an empty lane. Phase 9 had 25% and Phase 10 had 34%.
- **One unfair case is open.** A swipe while he drops off the side of a log can leave no time for a small log or a branch beside it. The entry below closes it.
- **Review page.** [Phase 11](reviews/phase-11.md) has the film of all 22 ways, the finish checks and eight questions for Din.
- **Tests.** On the final code (f66ee7b) all 168 rule tests and 161 scene tests pass in one run on the real project. 15 more only save films and replays. Two earlier runs failed only because the join check ran out of time.
- **Simulator.** 1,030 m without a hit, and a run with a hit on a blunt end that ended in a tag at 1,099 m.
- **Not done.** Nothing ran on the iPhone. The shader list, a cold fresh install and ten minutes of frame times are open.
- **A slip.** One of the session's own scripts emptied its scratch folder, `.work/p11`. Films, logs and helper scripts from the day are gone. Git, the other `.work` folders and the committed film were not touched.

**Resume** on the iPhone, when the coordinating session gives the word. Follow the steps in the shared notes, `phase-10-first-launch`, with the run named in `phase-11-handoff.md` there. Before that, settle the unfair case, because its fix changes the trails and the saved runs. Then Din plays it and answers the [questions](reviews/phase-11.md#for-din-to-judge). The harder pace up to 5,000 m comes next, before `Build Phase 12`.

## 2026-12-24 | Phase 11, a swipe in the air works at once

- **Sent back.** The coordinating session did not accept Phase 11 with the unfair case beside a log, and asked for a fix in how he moves. It also found a pattern that hid a small log beside a big one.
- **The movement.** A swipe while he falls off a log no longer waits for the ground. Up is a jump from the air. Down drops him into the slide within 0.1 seconds. `BigLogSize.Late` in `MoveSettings.cs` holds that number, and from 0.13 on some trails are unfair again. Falls exist only beside big logs, so older rules are untouched.
- **The checker** now tries a side step off a log with one jump or slide before, during or after it. With the old movement it failed on all 40 trails tried. With the new one it finds nothing.
- **The pattern** "Over the top" has its branch and its small log the other way around. A check now also draws the rows on the way to top speed, where the old one was hidden.
- **Saved runs.** Seeds 4, 17 and 110 for rules 11. Seed 23 no longer ends in a tag, so 110 took its place. It hits every kind of obstacle and is also the run for recording the shader list.
- **Shader list check.** `ShaderListTests` is in, and it is red. It names the boulder, its faded version, the dust and the big log. Only the iPhone can record them.
- **Simulator.** Seed 110 ended in a tag at 1,080 m with all eight hits, as planned. After loading, no frame took longer than 31 ms.
- **The ten-minute run** of Phase 10 would end after 62 seconds on the new trails. Seed 4 with a hit on every eighth row lasts the whole time.
- **Tests.** On `3356891`, 187 of 188 rule tests pass on the real project. The red one is the shader list. In a copy of the same files at the same time, all 167 scene tests pass and 15 more only save films and replays. An earlier run hit the time limit in two rule tests, so those are split and shared out better now. No limit went up, and the number of cases is exactly the same.
- **Commits.** `70e5da8` has the movement, the checker and the pattern. `3356891` has the split checks.

**Resume** on the iPhone, when the coordinating session gives the word. The scripts are in `.work/p11/phone`, and `phase-11-handoff.md` in the shared notes has the steps. They use a test app of their own, so the game on the phone and its saved data stay as they are. Then Din plays it and answers the [questions](reviews/phase-11.md#for-din-to-judge). The harder pace up to 5,000 m comes next, before `Build Phase 12`.

## 2026-12-24 | Music, sounds, vibration and settings

- **Din said** "Could you take a look at the sound and vibrations. We need to wire those in as well. whenever you decide". The words came through the session that coordinates Phases 9 to 13. They chose the style and take B earlier, and left the other clips to Claude.
- **Made** on the branch `sound-and-settings`, from `2dcda4e`: everything in [sound.md](reviews/sound.md), the approved [settings button and sign](reviews/phase-8.md#settings), and new sounds and vibration for boulders and big logs. [The film](../Art/Review/Sound/Sound-and-settings.mp4) has the game's own sound.
- **Din approved the music and sounds** of the 44-second preview on 24 December 2026: "Love it", "I keep every sound as it is and only add the missing ones". It covers the tunes, the three short pieces, the first ten sounds and their balance.
- **Din watched the film** as it is in `a11c404` and wrote on 24 December 2026: "I watched the sound film and everything seems good". So the balance and the new boulder and big log sounds stay as they are. Open is what a film cannot show: vibration, the sound on the iPhone, a real call, and the light drums above 11 m/s, which are not in it.
- **The balance was wrong at first.** In commit `b588733` the small sounds were 3 dB too soft against the music, because Unity plays clips with one channel softer, and the tune when Luna gives up was 4 dB too loud. The opening was louder and clearer than the preview, and light drums played at today's speeds. All now match the [preview](reviews/sound.md#music), and a test measures it.
- **Runs are unchanged.** Sound only reads the simulation's events. The rules stay at 11 and every saved run ends the same.
- **A fresh reviewer** found seven faults, all fixed. The largest: leaving the app did not hold the sound and vibration at once, half a growl came back after Sounds was turned off, and the second of two close boulders was hardly heard.
- **A second review** found nothing that blocks a merge. Fixed from it: a call in a small banner now pauses the run, small sounds never cut the growl or a hit, and the switch rows are 44 points tall on the smallest iPhones too. The call is only tested with a pretend one.
- **A recheck of `a11c404`** passed. Five small things came from it: the settings sign is 17 points taller, so there is clear wood under the last switch as in the approved picture. The level test also covers the forest, the big log sounds and the hit on a boulder, but not the rolling boulder, which swells and fades. Another one checks the volumes the rules ask for. The other two are notes and film labels.
- **Found on the way.** `ActorPose.compute` does not compile while Unity targets the Mac, because `real` is a word of Unity's own shader library. The main folder targets iOS, so it never showed. A fresh copy needs `-buildTarget iOS`. Not changed here.
- **Tests.** On 24 December 2026, all 133 sound, screen, touch and loop tests pass. The rule tests were not run again, because the simulation is unchanged since they last passed. One clean run of everything comes when `main` is in this branch.
- **Not done.** Nothing ran on the iPhone, so no vibration has been felt. The terms for audio made by Codex are not checked.

- **With the harder runs, on 25 December 2026.** `main` with rules 12 is in the branch as `eba632b`. The light drums start at about 900 m and are all there at 5,000 m, and stay a proposal. An early swipe that does nothing is silent. His steps keep time at 13 m/s. All 150 sound, screen, touch and loop tests pass.
- **The film still fits.** Its run, seed 32, has the same rows and events under rules 12, because it ends at 428 m. It was not made again.
- **An independent review** of the branch found no fault in the code or the tests, only in the notes. The film shows the settings sign before its last change, so the [present one](reviews/sound.md#the-settings-sign-now) has its own picture, for Din to see.
- **The iPhone's shader list still fits.** No shader, material, mesh or prefab changed on either side. The scene was built again and has the same content, so it was not committed. The settings sign has not been opened on the phone.

**Resume** when the coordinating session has run every test and brought the branch into `main`. After that come the [phone checks](reviews/sound.md#only-the-iphone-can-show) and Din's [three questions](reviews/sound.md#for-din-to-judge).

## 2026-12-25 | Phase 11, the shader list from the iPhone

- **Recorded** by the coordinating session on Din's iPhone, with Din's approval, in the test app and with seed 110. The run ended as planned, in a tag at 1,080 m. The new `iPhone.graphicsstate` names all 20 shaders of the game. The boulder, its faded version, the dust and the big log were missing before.
- **Checked.** `ShaderListTests` passes outside Unity with the new list. The coordinating session runs the full tests on this commit.
- **Reviewed.** Its code review of `7b43a7f` to `3356891` found no faults.
- **Watch.** The graphics chip took 14.17 ms in half of the frames of the first minute and up to 16.05 ms in 95% of them. The limit is 16.67. That was the recording build with the old list.
- **Still open: two early swipes in a row.** Two jumps or slides, both before he can react, can leave no way past a row. That is older than big logs but more common beside them. A second reviewer found it at 46 of 46 rows beside a big log and at 21 of 139 others, on seeds 1 to 40 from 300 to 400 m. The case on seed 4 at 366 m was played again and is real. The [review](reviews/phase-11.md#still-open) called it a trap on the trail only, and now says this.
- **Din on the film.** "Looks good", through the coordinating session. That is about the new film only. Phase 11 is not accepted yet.
- **Three fresh installs.** No freeze. Loaded in 5.31 to 5.45 seconds, against 5.0 to 5.1 in Phase 10. The longest frame in a run was 28.8 ms, the only late one of the three.
- **Ten minutes.** No late frame, longest 21.3 ms. The graphics chip took at most 15.26 ms on average in a minute, against 15.29 in Phase 10, and 95% of its frames took up to 16.32 of 16.67 ms. Memory stayed flat. The heat went from Nominal to Fair, where Phase 10 stayed at Nominal. The [table](reviews/phase-11.md#on-the-iphone) has the rest.
- **On the phone now.** The test app is off, and Ottie Run there is the Phase 11 build.
- **Tests on `0419725`.** The coordinating session ran both sets in Unity on the final list. All 188 rule tests and all 167 scene tests pass, and 15 more only save films and replays.

**Resume** when Din has played it. Din answers the [questions](reviews/phase-11.md#for-din-to-judge), and only Din accepts the phase. The harder pace up to 5,000 m comes next, before `Build Phase 12`. The graphics chip has little room left, so measure both on the iPhone again.

## 2026-12-25 | Phase 11 approved

- **Din approved Phase 11** after the film and with the build on the phone. The word came through the session that coordinates Phases 9 to 13.
- **Not answered one by one.** The nine [questions](reviews/phase-11.md#for-din-to-judge) stay open for feedback, and the values stay as they are.
- **The slow swipe was tried.** A side step in the air toward another log and then a swipe down, about 1.2 million cases at 172 rows on seeds 1 to 33. The only hits nobody could avoid were bumps into the log he steered at.
- **Still open.** [Two early swipes in a row](reviews/phase-11.md#still-open) can leave no way past a row, more often beside big logs.

**Resume** with the harder pace up to 5,000 m, then `Build Phase 12`. Measure both on the iPhone, because the graphics chip has little room left.

## 2026-12-25 | Harder runs, a new step every 500 m

- **Asked for by Din** on 24 December: harder every 500 m, and around 5,000 m "playable but hard to keep up". Din then chose to start at 500 m and leave the first 500 m as they are. The coordinating session gave the go to build the plan.
- **Rules 12.** From 500 m on a run gets harder every 500 m up to 5,000 m, with ten new stretches, a breather, closer rows and 13 m/s at the end. The first 500 m are the same row for row. Rules 8 to 11 and their saved runs are unchanged. Rules 11 are on Din's iPhone, so they are frozen. Phase 12 will be rules 13.
- **Early swipes.** A jump or slide swiped during another one now waits only in the last 0.2 seconds of it. An earlier one does nothing. The coordinating session asked for this after a measurement, in the build and behind one setting, so that Din can judge it by feel. It is a proposal. It goes against what Phase 3 promised about waiting swipes and touches check B, and neither document was changed.
- **Why 0.2.** With every swipe waiting, 40.5% of all early pairs lose the next row late in a run. With 0.2 it is 0.15%. At 0.25 a slow double swipe still costs a hit in 5.3% of cases and at 0.15 someone who swipes ahead loses more.
- **Limits.** Luna's steps, the tip of the tail and one fast drop go a little past old limits at 13 m/s. Each was filmed and looked at first. The [review](reviews/harder-runs.md#changed-limits) has the reasons.
- **Two independent reviews** found no unfair row. They found gaps in the tests, and those are closed.
- **Din on the film.** The coordinating session reports that Din watched `Steps.mp4` on 25 December and said "film looks good!". That is about the film only.
- **No shader changed**, so the list recorded on the iPhone still fits.
- **Commits.** `95adae3` has the harder runs. After it come `3d80763` with the early swipe, `d896c5b` with the test fixes, `7168096` with the review and `c16d5d5`, which lets the newest waiting swipe win after a bump into a big log. `82a8456` has the faster checker and `951aa64` the tests that guard it.
- **Tests.** In Unity 182 scene tests pass, 17 more only save films and replays, and the ones that changed later pass again. All 267 rule tests pass in Unity on `82a8456` in 35 minutes, and all 277 pass in .NET on `951aa64`. The coordinating session then ran the 277 in Unity in its own copy, and all of them pass. All 36 tests of saved runs, whole runs and obstacles pass in Unity on `951aa64`. An earlier run of the rule tests was stopped after 1 hour and 47 minutes, because the tests had changed.
- **A faster checker.** The rule tests took too long in Unity. Courses that begin the same now share that part, and two ways that have become the same are played on only once. It tries the same cases. The old and the new checker gave the same answer on 181,546 joins and gaps, 80,277 of them refused, on 200 long runs and on 400 squeezed trails. The game's own movement is the same tick by tick in 200 runs each of rules 8 to 12. A review found that the tests would not notice if the shared part looked at nothing. A new test and exact totals notice it now.
- **Not done.** Nothing ran on the iPhone.

**Resume** on the iPhone, when the coordinating session gives the word. The [steps](reviews/harder-runs.md#on-the-iphone) take about 30 minutes. Then Din plays and answers the [questions](reviews/harder-runs.md#for-din-to-judge). `Build Phase 12` comes after that.

## 2026-12-25 | Sound joins the game

- **Merged.** `sound-and-settings` went into `main` as `38640ff`, with the music, sounds, vibration and settings sign. Before going to bed Din asked to keep going through Phase 13.
- **Tests.** All 300 scene tests pass in Unity on `9342c71` in 35 minutes, and 19 more only save films and replays. `main` differs from it only in rule tests and notes. All 267 rule tests pass in Unity on `82a8456`, whose rules are the same files. The 277 of `951aa64` are still running in Unity.
- **Independent reviews** of the harder runs, the sound, the swipe fix and the faster checker are done, and what they found is fixed.
- **Not done.** Neither the harder runs nor the sound has been on the iPhone, and Din has accepted neither.

**Resume** with `Build Phase 12`. On the iPhone, the [harder runs](reviews/harder-runs.md#on-the-iphone) and the [sound](reviews/sound.md#only-the-iphone-can-show) wait for Din.

## 2026-12-25 | Phase 12, strawberries and fireflies

- **Built.** The game has strawberries to collect, their count on both signs, the best count kept on the phone, and a jar of fireflies that fetch berries for 8 seconds. The [review](reviews/phase-12.md) has the film, the pictures and the checks.
- **Rules 13.** The trail is that of rules 12, row for row. Berries lie where a hidden Ottie runs who is never hit, so there is a safe way to each. Rules 8 to 12 and their saved runs are unchanged. Three new saved runs hold the counts of rules 13.
- **Kept apart.** What he picks up is worked out after each tick in `Basket`, with events of its own. It reads the run and changes nothing in it. The best count has its own key and never touches the best distance.
- **Proposals, not decisions.** Every number and sound is a starting value. The ten [questions](reviews/phase-12.md#for-din-to-judge) wait for Din.
- **Reviews.** The coordinating session and two independent reviewers read it. The worst they found was a berry that stayed on Ottie behind the result sign, the jar's light over a small log, and that no test looked at the picture. The full test run then showed that a jar could hide a log. All of it is fixed.
- **Two new shaders,** `Ottie Run/Grove Pickup` and `Ottie Run/Grove Glint`. `ShaderListTests` fails and names these two until the list is recorded on the iPhone again. That is on purpose, and nothing was loosened for it.
- **Commits.** `0443a5c` rules, `8cb9bb0` saved runs, `09c0db6` plain shapes and signs, `a96147a` models, `081adfa` sound, `96e8286` review fixes, `c706bdc` jars a second away from the next row, `4fbb97b` this review, then the wider test for hidden obstacles.
- **Tests.** The coordinating session ran both full sets on `4fbb97b`. All 319 PlayMode tests pass, with 21 recordings skipped as always. In EditMode 300 of 301 pass, and the one that fails is `ShaderListTests`, which names the two new shaders. After that only the test for hidden obstacles changed, and all 15 tests of `PickupViewTests` pass with it. The first full PlayMode run had seven failures in `GroveTests`, because berries stood in the pictures they compare. They run without berries now, with the same limits. All 300 rule tests pass in .NET too.
- **Limits changed.** The test for hidden obstacles first wanted more than half of each in every view, up to 1,000 m. Over whole runs 3 of 10,510 views missed that, with 33% the least. It now has five [other limits](reviews/phase-12.md#what-berries-cover), which are looser for a single view. The coordinating session agreed, and Din is asked in question 10. No berry moved.
- **Simulator.** iPhone 17 Pro with iOS 27, on `c706bdc`. Seed 209 went to its tag at 416 m with a jar on the way, and its counts at the same places are those from Unity. By hand: 21 and 26 berries in two runs, then the game closed and opened again, then a run with 17 that still showed 26 as the best. The best distance stayed at 71 m throughout.
- **Not done.** Nothing ran on the iPhone: no shader list, no timings, no feel. Nobody has listened to the new sounds. Din has accepted nothing.
- **For Phase 13.** It will be rules 14. A new powerup goes at the end of `Power` in `Pickups.cs`. `slots` there sets only the time between powerups, so the kind needs dice of its own, or the berries of rules 13 move. `PickupField` draws at most 160 of each shape and 512 soft ones. Effects have to go on with the time since the tag, because the clock stops there. `.work/phone/assets` and `.work/luna/rig` were left alone.

**Resume** on the iPhone, when the coordinating session gives the word. The [steps](reviews/phase-12.md#on-the-iphone) take about 30 minutes and go together with the harder runs and the sound. Then Din plays and answers the [questions](reviews/phase-12.md#for-din-to-judge). `Build Phase 13` comes after that.

## 2026-12-25 | Din approves Phase 9, the harder runs, the sound and Phase 12

- Din played the build of `4fbb97b` on the iPhone, freshly installed, and wrote: "I played the build on my phone! Game works amazing. No complaints". Asked what to mark as accepted, Din chose [Phase 9](reviews/phase-9.md), the [harder runs](reviews/harder-runs.md), the [sound, vibration and settings sign](reviews/sound.md) and [Phase 12](reviews/phase-12.md), "including the new rule for quick swipes".
- **The rule changes an earlier promise.** A jump or slide swiped too early during another one [does nothing](reviews/harder-runs.md#a-swipe-too-early). [Check B](PRD.md#what-the-build-needs-to-prove) and [Phase 3](PHASES.md#phase-3) now name that exception.
- Din did not answer the single questions in the reviews. The values stay as they are.
- **Still open on the iPhone:** the shader list for the new shaders, a first run after that without a freeze, ten minutes of frame times, a real call and headphones. That build still had the old shader list, and Din reported no freeze.

## 2026-12-25 | Phase 13, yarn ball and belly slide

- **Built.** A ball of yarn takes the next hit and keeps Luna busy. A dewdrop sends Ottie sliding on his belly, faster and safe, until just after a row. Both have their acting, look and sounds. The [review](reviews/phase-13.md) has the film, the pictures and the checks.
- **Rules 14.** Rules 8 to 13 and their saved runs are unchanged. In a slide the place on the trail runs ahead of the player's time, so `RunSim` has a clock for each, `TrailClock` and `PlayTime`. Anything that lasts for a while has to ask `PlayTime`. The kind of a powerup has dice of its own, so the times between powerups are those of rules 13.
- **Fairness.** A slide only ends where the checker finds a way past the next row from every lane. He is back at his usual speed 1.5 seconds before it.
- **Characters.** The new clips are added by motion-only exports. Every old frame of Ottie and Luna is the same, byte for byte, and no `.blend` file was changed. Do not run `build_ottie_film_animation.py` with `publish` after this. After a full export of Ottie, run the motion export again.
- **Proposals, not decisions.** Every number, sound and look is a starting value. The twelve [questions](reviews/phase-13.md#for-din-to-judge) wait for Din, with the four differences from the approved slide picture among them.
- **Reviews.** The coordinating session read the rules and asked for the slide's look to be built again. Independent reviewers read the rules, the drawing, the sound and the tests, and found no fault in the rules. The worst in the drawing was a ball that blinked out at almost every save. All of it is fixed. The final review by the coordinating session then found Luna running through a trunk in about one play in twenty, three fixes without a test and a film with the wrong sound. It also found that the ball jumped when a hit came in a duck. Those are fixed too. 13 faults in the rules and 14 in the drawing and sound were put in on purpose, and each fails a test.
- **Shaders.** `Ottie Run/Grove Water` is new and `Ottie Run/Grove Pickup` has changed. `ShaderListTests` fails and names Grove Glint, Grove Pickup and Grove Water until the list is recorded on the iPhone again. That is on purpose.
- **Limits changed.** The five limits for what pickups may hide are tighter than in Phase 12.
- **Also touched.** `RunSettings.asset` has the three slide values written out. In `Art/Sound/prompts.md` and `docs/reviews/sound.md` only the rows for the yarn and the slide changed.
- **Commits.** `50b3a53` two clocks, `6cbc792` yarn rules, `af3885b` slide rules, `7184ef8` plain shapes, `ebfe514` acting, `6205937` look, `f643d67` sound, `bf48527` the slide's look and the review fixes, `ce28f52` first film and pictures, `ef36e69` and `37236e6` the last fixes, `f04cb67` the film again, then this review.
- **Tests.** The coordinating session ran both full sets. PlayMode on `37236e6`: 354 of 354 pass, and the 8 that only run when asked for pass too. The 14 recordings were left out, because they save pictures and test nothing. Before that all 346 passed on `ce28f52` and all 351 on `ef36e69`. EditMode on `ce28f52`: 326 of 327 pass, and only `ShaderListTests` fails. The rules, their tests and the settings have not changed since.
- **Not done.** Nothing ran on the iPhone: no shader list, no timings, no feel. Nobody has listened to the new sounds. Din has the film and has not said anything about Phase 13 yet, so it stays pending.

**Resume** on the iPhone, when the coordinating session gives the word. The [steps](reviews/phase-13.md#on-the-iphone) take about 45 minutes and cover Phase 12 too. They have the seed and settings for each run. Then Din plays and answers the [questions](reviews/phase-13.md#for-din-to-judge). Phase 13 is the last phase of the build guide.

## 2026-12-25 | Phases 12 and 13 measured on the iPhone

- The coordinating session ran the [steps](reviews/phase-13.md#on-the-iphone) on Din's iPhone 17 Pro in the test app, on the code of `37236e6`. One round covers both phases.
- **Shader list.** Recorded on seed 1297 and in the game since `78585b8`. Grove Glint, Grove Pickup and Grove Water are new and nothing is gone. All 327 EditMode tests pass with it, so nothing is left red on purpose any more.
- **Fresh installs.** Five on seed 1347, and none froze at a first jar, yarn or slide. A sixth lost its connection and does not count. One frame of 65 ms in the second run of install 2 is [not explained](reviews/phase-13.md#fresh-installs) and did not come back.
- **Ten minutes** on seed 3, with seven slides: 7 late frames of 35,987, the longest 33 ms. Phase 11 had none. Seed 4 of the earlier phases has no slide in its last three minutes any more.
- **Memory** is 194 MB, against 141 MB in Phase 11. Most of the difference is probably the sound.
- **On the phone.** The finished game, `37236e6` with the list of `78585b8`, was installed over the Phase 12 build. Its saved file is still there. Din has yet to see whether the best distance and berry count show. The test app is removed.
- **Not done.** What a slide costs the graphics chip at full speed was not measured. Din has not played this phase on the iPhone. A real call and headphones are still to check.

**Resume** with Din: play the build on the iPhone and answer the [questions](reviews/phase-13.md#for-din-to-judge). Phase 13 is pending until Din accepts it.

## 2026-12-25 | Din approves Phase 13

- With the finished game on the iPhone, Din wrote: "Accept Phase 13! All looks good". That covers the [yarn ball and the belly slide](reviews/phase-13.md) with their look and sounds. The questions in the review were not answered one by one, so every value stays.
- **A second phone.** At Din's request the same game was signed for an iPhone 18 Pro Max on iOS 27.3 and installed fresh. It opens and plays there, and Din finds that it looks better than on the 17 Pro. The game has one quality level for all iPhones and draws at the full size of the screen, which has about 20% more pixels. Nothing was measured there.
- **Corrected.** The tracker showed Phase 9, the harder runs and Phase 12 as in progress. They are finished.
- **Still to check.** A real call and headphones, the frame times on the Pro Max, and what a slide costs the graphics chip at full speed. The one 65 ms frame is still [not explained](reviews/phase-13.md#fresh-installs).

**Phase 13 is the last phase of the build guide.** Nothing has been pushed. New work starts from a request by Din, for example the open questions in the reviews.

## 2026-12-25 | Version 0.1.0, the first complete and playable game

- Din wrote: "Mark everything as accepted! And close this off as the first complete and playable version of the game". With that the [plan](PLAN.md) and [Phase 8](reviews/phase-8.md) are accepted too, and nothing in the [tracker](TASKS.md) is pending.
- **What it is.** The code of `37236e6` with the shader list of `78585b8`. Later commits change documents only. The app has carried the version number 0.1.0 all along, so the tag is `v0.1.0`. The same build is on the iPhone 17 Pro and the iPhone 18 Pro Max.
- **Checks.** 354 of 354 PlayMode tests on `37236e6` and 327 of 327 EditMode tests on `78585b8`. The [iPhone results](reviews/phase-13.md#on-the-iphone) are in the Phase 13 review.
- **Backup.** At Din's request `main` was pushed to GitHub up to `d96025e`. The repository is public.
- **Work files.** At Din's request the old test copies, builds, film frames and drafts in `.work` were deleted, `.work/luna` and `.work/grove-game` among them. Git never held them. Commands in older reviews that read from there need the steps before them to run first.
- **Nobody has checked yet:** a real call and headphones, frame times on the Pro Max, what a slide costs the graphics chip at full speed, and whether the best scores survived the last install. One 65 ms frame is [not explained](reviews/phase-13.md#fresh-installs).
- **Open, for a next version:** the four differences from the slide picture, whether the MIT license should also cover the art and the music, and the terms for the sounds made with Codex before any release.

**Resume** only with a new request by Din.

## 2026-12-25 | Local TestFlight preparation for 0.1.0 (1)

- Din requested this outside the numbered phases. The game's C# sources and native iOS plugins showed no networking or custom encryption. Changed only the iPhone build number in ProjectSettings and used `PlistDocument` in `IosLaunch` to write a boolean false for `ITSAppUsesNonExemptEncryption`. Icon and splash processing stayed intact.
- With Unity closed, the device export succeeded. The keychain held a valid Apple Development identity for WWDLQL8W8W and a current matching provisioning profile included its certificate. Din approved omitting `-allowProvisioningUpdates` because Xcode can create credentials with that option. The local signed Release build succeeded.
- In `.work/ios-testflight/Build/Products/Release-iphoneos/OttieRun.app`, the processed plist had bundle ID `com.dind.ottierun`, version `0.1.0`, build `1`, non-exempt encryption boolean `false` and primary icon name `Ottie`. Deep strict signature verification passed for team WWDLQL8W8W. The embedded `Frameworks/UnityFramework.framework/PrivacyInfo.xcprivacy` passed `plutil -lint`.
- Unity warned about the .work directory name and logged a licensing token refresh error and an empty usbmuxd listener error. No sign-in prompt appeared. Xcode warnings included libc++ platform support, deprecated APIs and a script without declared outputs.

Reproduce from the repository root with Unity closed and existing local signing assets available.

```sh
mkdir -p .work
editor=/Applications/Unity/Hub/Editor/6000.7.1f1/Unity.app/Contents/MacOS/Unity
"$editor" -batchmode -quit -buildTarget iOS -projectPath "$PWD/Game" -executeMethod OttieRun.IosBuild.Device -logFile .work/ios-testflight.log
xcodebuild -project Game/Builds/Device/Unity-iPhone.xcodeproj -scheme Unity-iPhone -configuration Release -destination 'generic/platform=iOS' -derivedDataPath .work/ios-testflight DEVELOPMENT_TEAM=WWDLQL8W8W CODE_SIGN_STYLE=Automatic build > .work/ios-testflight-xcode.log 2>&1
"$editor" -batchmode -projectPath "$PWD/Game" -runTests -testPlatform EditMode -testResults "$PWD/.work/ios-testflight-editmode.xml" -logFile "$PWD/.work/ios-testflight-editmode.log"
```

**EditMode** passed 327 of 327 in 34 minutes 33 seconds, with zero failures, skips or inconclusive results. Report at `.work/ios-testflight-editmode.xml`. Git showed no unrelated Unity changes.

**Resume** with Din's next request. No archive, upload, submission, invitations, tag or push.

## 2026-12-25 | 0.1.0 (1) uploaded to App Store Connect

- Din asked for the archive and upload. The archive was made from the export of `fba65d6`, the entry above. App Store Connect took it at 16:00 and reported "Upload succeeded" and "Uploaded package is processing".
- **Profile.** The first export failed because this Mac had no App Store profile for `com.dind.ottierun`. Din then approved `-allowProvisioningUpdates` for the export and upload. Xcode made "iOS Team Store Provisioning Profile: com.dind.ottierun", valid until 25 September 2027. It used the Apple Distribution certificate already on this Mac and added none to the keychain.
- **Checked** in the App Store export made just before the upload: bundle ID, version 0.1.0, build 1, encryption answer `false`, distribution signature, `get-task-allow` false and `beta-reports-active` true. The upload signed the same archive again with the same settings.
- **Kept** in `.work/testflight`, which Git ignores: the archive with its debug symbols, the signed `.ipa` and the logs. Keep the archive to read crash reports for this build.
- **Not done.** Nobody has seen the build finish processing or installed it from TestFlight. No testers were invited, nothing was submitted for review and nothing was pushed. The terms for the sounds made with Codex are still not checked.

To repeat it, run the Unity export of the entry above first. Every new upload of 0.1.0 needs a higher iPhone build number. `export.plist` has method `app-store-connect`, team `WWDLQL8W8W`, automatic signing, `manageAppVersionAndBuildNumber` false and `uploadSymbols` true. Its destination is `export`, and `upload.plist` differs only in having `upload`.

```sh
mkdir -p .work/testflight
xcodebuild -project Game/Builds/Device/Unity-iPhone.xcodeproj -scheme Unity-iPhone -configuration Release -destination 'generic/platform=iOS' -derivedDataPath .work/ios-testflight -archivePath .work/testflight/OttieRun-0.1.0-1.xcarchive DEVELOPMENT_TEAM=WWDLQL8W8W CODE_SIGN_STYLE=Automatic archive
xcodebuild -exportArchive -archivePath .work/testflight/OttieRun-0.1.0-1.xcarchive -exportOptionsPlist .work/testflight/export.plist -exportPath .work/testflight/export -allowProvisioningUpdates
xcodebuild -exportArchive -archivePath .work/testflight/OttieRun-0.1.0-1.xcarchive -exportOptionsPlist .work/testflight/upload.plist -exportPath .work/testflight/upload -allowProvisioningUpdates
```

**Resume** with Din: when processing is done, install 0.1.0 (1) from TestFlight and play a run.

## 2026-12-25 | 0.1.0 (1) is in TestFlight

- App Store Connect finished processing the build. It can be tested for 90 days and is in the internal group "Family and me".
- At Din's request two testers were added to the group, Din first and then Carolina. Both show as invited. Their addresses stay out of this public repository.
- **Not done.** Nobody has installed the build from TestFlight yet. Nothing was submitted for review.

**Resume** with Din: install 0.1.0 (1) from TestFlight and play a run.
