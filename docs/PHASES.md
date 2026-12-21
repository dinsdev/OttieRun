# Ottie Run | Build guide

| Command | Assignment | Review deliverable | Prerequisites |
| --- | --- | --- | --- |
| [Build Phase 1](#phase-1) | Model, rig and animate Ottie in Blender | Neutral model, character sheet, rigged copy and motion previews | [Brief](PRD.md), [portrait](RESEARCH.md#source-portrait) |
| [Build Phase 2](#phase-2) | Design and model the forest in Blender | Editable `Grove.blend`, modular scenery, obstacles and trail views | [Phase 1](#phase-1) model and scale |
| [Build Phase 3](#phase-3) | Prototype movement in Unity | Playable obstacle sequence and input tests | [Phase 1](#phase-1) scale, [Phase 2](#phase-2) dimensions and framing |
| [Build Phase 4](#phase-4) | Complete the endless game loop | Repeatable runs, chase, scoring and retry | [Phase 3](#phase-3) controller and hazards |
| [Build Phase 5](#phase-5) | Model, rig and animate Luna, then integrate both characters | Blender rigs, Unity clips and motion review | [Phase 1](#phase-1) Ottie, [Phase 4](#phase-4) timing |
| [Build Phase 6](#phase-6) | Integrate the grove and verify on iPhone | Local iPhone build, video and device report | [Phase 2](#phase-2) grove, [Phase 4](#phase-4) loop, [Phase 5](#phase-5) actors |

Run one requested phase at a time. Give Phases 1 and 2 separate conversations. Stop after each for Din's review. Unity work begins in Phase 3.

Start at the repository root. Read the [tasks](TASKS.md) and latest [handoff](WORK_LEDGER.md). Check the listed inputs and rerun relevant [checks](#checks). Mark work in progress. Review the output, record evidence and limitations, then commit the verified checkpoint. Leave acceptance to Din.

## Phase 1

**Build Phase 1** is entirely about Ottie. Start with the [canonical portrait](RESEARCH.md#source-portrait), [likeness notes](RESEARCH.md#otties-likeness) and [Ottie brief](PLAN.md#ottie). Use Blender for the editable model. Leave the environment, Luna and Unity for later phases. Review the [in-place run](reviews/ottie-run.md), [Idle and Ready](reviews/ottie-ready.md), [left and right dodges](reviews/ottie-dodge.md), [Jump and Landing](reviews/ottie-jump.md), the [feet-first slide](reviews/ottie-slide.md) and [Trip and Recovery](reviews/ottie-trip.md) when continuing step 3 of [Ottie in motion](#ottie-in-motion).

1. Generate simplified design options from the portrait. Compare the face, glasses, proportions, coat and rear silhouette with Din. Refine the chosen direction before detailed modeling. Save the reference path, prompts and selected views in `Art/Concept/Ottie/`.
2. Make a consistent front, side, back and three-quarter sheet. Model the complete character in a neutral pose. Shape the face, paws, tail and frames as editable geometry. Finish the materials, UVs and textures. Leave joints and the tail base easy to deform later.
3. Render the model against a neutral background from all four angles. Include a close face view and a phone-size view from above and behind. Record height, width, foot position, forward axis and scene units for the forest.

**Review** the editable `Art/Characters/Ottie.blend`, sheet and renders together in `docs/reviews/phase-1.md`. Point out any departures from the portrait, especially the inferred back view.

**Model checks**. Confirm the saved file reopens with all textures, renders match the sheet, both feet meet the ground and the glasses sit cleanly without intersecting the eyes. Inspect the mesh and materials from all sides. Check that the ears, frames and tail remain recognizable in the small rear view. Keep the neutral file and renders available for comparison.

### Ottie in motion

Continue `Build Phase 1` from [Ottie-Animation.blend](../Art/Characters/Ottie-Animation.blend). Preserve the [unkeyed rig](../Art/Characters/Ottie-Rig.blend) and [neutral model](../Art/Characters/Ottie.blend). Rerun the [source checks](reviews/phase-1.md#verification), [rig checks](reviews/ottie-rig.md#verify-the-rig), [run checks](reviews/ottie-run.md#reproduce-the-review), [Idle and Ready checks](reviews/ottie-ready.md#verification), [dodge checks](reviews/ottie-dodge.md#verification), [jump checks](reviews/ottie-jump.md#verification), [slide checks](reviews/ottie-slide.md#verification) and [trip checks](reviews/ottie-trip.md#verification) before adding actions. Use the [opening sequence](PLAN.md#opening-sequence), [gait](PRD.md#dins-interview-decisions) and [proposed timings](PLAN.md#controls-before-animation).

1. Rig and skin a separate copy in `Art/Characters/Ottie-Rig.blend`. Test the shoulders, hips, paws, spine, tail and face in extreme poses. Check the [groom](reviews/phase-1.md#how-the-coat-works) follows the skin and the rigid glasses clear the eyes.
2. Start with an in-place run cycle. Check planted feet against moving ground from the side. Review the tail swing and heel visibility in the small rear view. Record stride length, frame rate and contact frames.
3. Save named Blender actions for idle, ready with a look back and glasses adjustment, run, left and right dodges, jump and landing, slide, trip and recovery, and the tag reaction. Keep gameplay timing adjustable for later Unity tests.

**Review** the rigged file and motion previews alongside the neutral model in [the Phase 1 review](reviews/phase-1.md). Record clip ranges, loop points and reproduction steps.

**Finish when** the rigged copy reopens with its textures and actions, all actions play, idle and run loops close cleanly, and planted feet hold contact. Inspect the coat, glasses and tail throughout the actions from the side and rear. Confirm the neutral source is unchanged. Stop for Din's review before the forest.

## Phase 2

**Build Phase 2** is a separate Blender conversation for the world. Use [the grove brief](PLAN.md#grove), [path readability notes](RESEARCH.md#making-a-magical-place-legible), the Phase 1 measurements and `Art/Characters/Ottie.blend`. Link Ottie into a preview collection as a scale reference only. Keep the character source unchanged.

1. Block out a three-lane trail at Ottie's scale. Compare open glade and shaded root tunnel compositions with Din from a portrait camera before detailing. Check the view from all three lanes.
2. Model and texture reusable ground sections, trees, arching roots, mushrooms, bushes and background canopy. Make the standing trunk, fallen log and low branch independently placeable. Keep decorative foliage out of the playable corridor.
3. Assemble a continuous glade, tunnel and return to daylight. Save the modular pieces and assembled scene with consistent origins, dimensions and join points. Render an overview and phone-size trail views in sun and shade, including grayscale comparisons. Record camera settings, section lengths, lane spacing, obstacle heights and clearances.

**Review** the editable `Art/World/Grove.blend`, modular asset list and renders together in `docs/reviews/phase-2.md`. Include the linked source path and any supporting texture files.

**Finish when** the scene reopens with all dependencies, both transitions meet without visible seams and each hazard can be moved independently. Confirm that the three routes and required moves read from the intended camera in both lighting conditions. Check the proposed [sight distance](PLAN.md#fair-endless-ground) in the static scene. Save any unresolved movement questions for Phase 3. Stop for Din's world review before creating a Unity project.

## Phase 3

**Build Phase 3** uses [the opening sequence](PLAN.md#opening-sequence), [control rules](PLAN.md#controls-before-animation) and the measured models and camera views from [Phase 1](#phase-1) and [Phase 2](#phase-2). This is the first Unity phase.

- Create a Unity Universal 3D project under `Game/` using the [selected versions](PLAN.md#toolchain-and-verification). Ignore generated caches, builds and local signing files. Track assets with metadata, settings and the package lock. Use offline play with no account dependency.
- Implement the chase camera, fixed forward speed, swipe and keyboard controls and three hazard shapes. Match simple stand-ins to the Blender dimensions and compare the camera with the Phase 2 renders. Keep obstacle sizes adjustable until tested in motion. Add a repeatable practice sequence. Record touch, recognized action and collision events for tests.
- Run [Unity tests](#checks) and check the portrait framing and swipes on a local iOS build as soon as a device is available.

**Review** the opening sequence in `Game/Assets/Scenes/Run.unity` and a short recording with test results in `docs/reviews/phase-3.md`.

**Finish when** [check B](PRD.md#what-the-build-needs-to-prove) passes, a standing or jumping Ottie hits a low branch, a sliding Ottie clears it, a timed jump clears a log and only a dodge clears a trunk, and no valid second swipe is lost to an unfinished pose. Record the same input trace at 30 and 60 fps. Note unavailable hardware separately.

## Phase 4

**Build Phase 4** uses [fairness rules](PLAN.md#fair-endless-ground), the Phase 3 test scene and the [chase decisions](PRD.md#dins-interview-decisions).

- Assemble reusable sections and a seeded chooser. Include the practice sequence as a test fixture. Verify every permitted join from all three lanes.
- Add Luna's chase states with a simple stand-in. Add ready, run, pause, catch and retry, the local best and app interruption handling. Keep scoring separate from animation.
- Run [Unity tests](#checks). Check first contact, lingering overlap, crossing two colliders in one row on successive frames, two distinct hits, expiry on the exact boundary, pause during recovery, relaunch and ten retries. Save a failing seed and its action trace if a route fails.

**Review** in `docs/reviews/phase-4.md` with a playable scene, a replay seed and a recording of both escape and tag.

**Finish when** [checks C and D](PRD.md#what-the-build-needs-to-prove) pass, every legal join passes the reachability check and 100 seeded runs of 100 sections each have a safe route. A ten-minute automated run must recycle scenery with bounded active counts. Confirm retries start on clear ground.

## Phase 5

**Build Phase 5** uses [Phase 1](#ottie-in-motion) `Art/Characters/Ottie-Rig.blend`, the [Luna and animation brief](PLAN.md#luna-and-motion) and [Phase 4](#phase-4) speed and chase timings.

- Design Luna in profile and from behind, then model and texture her in `Art/Characters/Luna.blend`. Rig Luna and use Ottie's existing rig and actions. Preserve both Phase 1 sources. Test one in-place stride on each Generic rig before importing the remaining clips. Inspect the contact foot and shadow at running speed in Unity.
- Match Ottie's clips to the tested gameplay timings. Give Luna a crouch, bound and tag. Integrate and compare the same input trace before and after the swap.

**Review** the rigs in `Art/Characters/`, exports in `Game/Assets/Characters/` and motion captures in `docs/reviews/phase-5.md`.

**Finish when** clean reimport preserves both rigs, scale and materials. The loops have no visible foot drift or snapping. Tail and glasses stay attached through the slide. The same replay produces identical contacts and score after replacing the stand-ins. Confirm Luna leaves the next hazard visible.

## Phase 6

**Build Phase 6** uses the [Phase 2](#phase-2) grove in `Art/World/Grove.blend`, [Phase 4](#phase-4) run scene, [Phase 5](#phase-5) characters and [iOS build steps](https://docs.unity.com/en-us/engine/6000.7/manual/platform-specific/iphone/ios-building-and-delivering/build-process).

- Export and integrate the existing grove sections, props and obstacles. Match the ground markings, materials, contact shadows and camera to the Phase 2 reference renders. Test every obstacle under roots and in full sun. Repeat at narrow and wide portrait aspect ratios and check the safe area.
- Run [the suite](#checks), build locally via Xcode and record the hardware and timing evidence specified in the [profiling plan](PLAN.md#toolchain-and-verification). Keep generated builds local and ignored.
- Ask a fresh player to start, avoid each obstacle, recover from a mistake, get tagged, retry and check the best after relaunch. Observe where the player hesitates. Test interruption and explicit resume.

**Review** in `docs/reviews/phase-6.md` with a local iPhone recording, test counts, frame-time and memory results, reproduction steps and unresolved issues.

**Finish when** [checks A through F](PRD.md#what-the-build-needs-to-prove) have recorded results on the intended hardware and pass. Keep any missed target visible. A simulator-only result leaves device verification open. Stop before distribution.

## Checks

Run these checks from the repository root when resuming. Use the commands for inputs that should already exist.

```sh
git status --short --branch
git log -1 --oneline
test -r ../image-assets/ottie/IMG_2310.JPG
cat docs/{PRD,PLAN,PHASES,TASKS,WORK_LEDGER,RESEARCH}.md
```

Open each saved Blender source for inspection when its phase produces it and again when using it as an input. Review the saved cameras and check for missing external files in Blender. Record exact render commands or scene settings in the phase review.

```sh
# Inspect Ottie after Phase 1
open -a Blender Art/Characters/Ottie.blend
# Inspect the rig once saved
open -a Blender Art/Characters/Ottie-Rig.blend
# Play Trip and Recovery at 831 through 926 or Slide at 734 through 829
# Play Jump and Landing at 627 through 732 or the dodges at 506 through 625
# Play Idle and Ready at 25 through 504 or Run at 1 through 24
open -a Blender Art/Characters/Ottie-Animation.blend
# Inspect the grove after Phase 2
open -a Blender Art/World/Grove.blend
# Inspect Luna after Phase 5
open -a Blender Art/Characters/Luna.blend
```

From Phase 3, close the project in the Editor and run the [Unity Test Framework](https://docs.unity.com/en-us/engine/6000.7/manual/programming-environment/test-framework-introduction/running-tests/run-tests-from-command-line) from the repository root. Check the result counts and failures in both XML reports.

```sh
editor="/Applications/Unity/Hub/Editor/6000.7.1f1/Unity.app/Contents/MacOS/Unity"
results="$(mktemp -d)"
printf 'Test reports in %s\n' "$results"
for mode in EditMode PlayMode
do
  "$editor" -batchmode -projectPath "$PWD/Game" -runTests -testPlatform "$mode" \
    -testResults "$results/$mode.xml" -logFile "$results/$mode.log" || break
done
```

To reopen the Unity project from Phase 3 onward, use the project window to select `Assets/Scenes/Run.unity` after launch.

```sh
open -a "/Applications/Unity/Hub/Editor/6000.7.1f1/Unity.app" --args -projectPath "$PWD/Game"
```
