# Ottie Run | Build guide

| Command | Assignment | Review deliverable | Prerequisites |
| --- | --- | --- | --- |
| [Build Phase 1](#phase-1) | Establish the look and camera | Ottie turnaround and a portrait chase frame | [Brief](PRD.md), [portrait](../../image-assets/ottie/IMG_2310.JPG) |
| [Build Phase 2](#phase-2) | Test movement with simple shapes | Playable obstacle sequence and input tests | [Phase 1](#phase-1) scale and silhouette |
| [Build Phase 3](#phase-3) | Complete the endless game loop | Repeatable runs, Luna chase, scoring and retry | [Phase 2](#phase-2) controller and hazards |
| [Build Phase 4](#phase-4) | Model and animate both characters | Blender sources and Unity motion review | [Phase 1](#phase-1) designs, [Phase 3](#phase-3) timing |
| [Build Phase 5](#phase-5) | Assemble and verify the grove | Local iPhone build, video and device report | [Phase 3](#phase-3) loop, [Phase 4](#phase-4) actors |

Run one requested phase per chat command. Start in the repository root. Read the [tasks](TASKS.md) and latest [handoff](WORK_LEDGER.md). Check the listed inputs and rerun relevant [checks](#checks). Mark work in progress. Review the output, record evidence and limitations, then commit the verified checkpoint. Leave acceptance to Din.

## Phase 1

**Build Phase 1** uses [Ottie's likeness](RESEARCH.md#otties-likeness), the [source picture](../../image-assets/ottie/IMG_2310.JPG) and [art direction](PLAN.md#art-direction-for-blender).

- Generate a simplified, consistent Ottie sheet directly from the supplied portrait. Draw the rear silhouette at gameplay size and include a springy running pose. Record the prompt and reference path.
- Compose a portrait view with an actual playable opening, a near and distant obstacle, and a low silhouette for Luna. Include a small companion study of Luna in profile and from behind. Show the light and shaded ground together.
- Settle scale and the difference between a high decorative root and a low branch. Reserve the top corners for pause and meters. Include a grayscale check.

**Review** in `Art/Concept/` with the source notes and phone-size images.

**Finish when** front, side and back agree on proportions, the frames and tail stay recognizable from behind, and a reviewer can identify the clear lane and motion for each hazard at phone size. Record the observed result and leave any outstanding human review open. No modeling or Unity work in this phase.

## Phase 2

**Build Phase 2** uses [the opening sequence](PLAN.md#opening-sequence), [control rules](PLAN.md#controls-before-animation) and Phase 1 frames.

- Create a Unity Universal 3D project under `Game/` using the [selected versions](PLAN.md#toolchain-and-verification). Ignore generated caches, builds and local signing files. Track assets with metadata, settings and the package lock. Use offline play with no account dependency.
- Implement the chase camera, fixed forward speed, swipe and keyboard controls and three hazard shapes. Use simple stand-ins at the intended scale. Add a repeatable practice sequence. Record touch, recognized action and collision events for tests.
- Run [Unity tests](#checks) and check the portrait framing and swipes on a local iOS build as soon as a device is available.

**Review** the opening sequence in `Game/Assets/Scenes/Run.unity` and a short recording with test results in `docs/reviews/phase-2.md`.

**Finish when** [check B](PRD.md#what-the-build-needs-to-prove) passes, a standing or jumping Ottie hits a low branch, a sliding Ottie clears it, a timed jump clears a log and only a dodge clears a trunk, and no valid second swipe is lost to an unfinished pose. Record the same input trace at 30 and 60 fps. Note unavailable hardware separately.

## Phase 3

**Build Phase 3** uses [fairness rules](PLAN.md#fair-endless-ground), the Phase 2 test scene and the [chase decisions](PRD.md#dins-interview-decisions).

- Assemble reusable sections and a seeded chooser. Include the practice sequence as a test fixture. Verify every permitted join from all three lanes.
- Add Luna's chase states with a simple stand-in. Add ready, run, pause, catch and retry, the local best and app interruption handling. Keep scoring separate from animation.
- Run [Unity tests](#checks). Check first contact, lingering overlap, crossing two colliders in one row on successive frames, two distinct hits, expiry on the exact boundary, pause during recovery, relaunch and ten retries. Save a failing seed and its action trace if a route fails.

**Review** in `docs/reviews/phase-3.md` with a playable scene, a replay seed and a recording of both escape and tag.

**Finish when** [checks C and D](PRD.md#what-the-build-needs-to-prove) pass, every legal join passes the reachability check and 100 seeded runs of 100 sections each have a safe route. A ten-minute automated run must recycle scenery with bounded active counts. Confirm retries start on clear ground.

## Phase 4

**Build Phase 4** uses `Art/Concept/`, the [animation and export plan](PLAN.md#art-direction-for-blender) and Phase 3 speed and chase timings.

- Build original Blender meshes and simple materials. Test one in-place stride on each Generic rig before completing clips. Inspect the contact foot and shadow at running speed in Unity.
- Finish Ottie's ready, run, dodge, jump, slide, stumble and tag reactions. Give Luna a crouch, bound and tag. Integrate and compare the same input trace before and after the swap.

**Review** the scenes in `Art/Characters/`, exports in `Game/Assets/Characters/` and motion captures in `docs/reviews/phase-4.md`.

**Finish when** clean reimport preserves both rigs, scale and materials. The loops have no visible foot drift or snapping. Tail and glasses stay attached through the slide. The same replay produces identical contacts and score after replacing the stand-ins. Confirm Luna leaves the next hazard visible.

## Phase 5

**Build Phase 5** uses the [grove direction](PLAN.md#art-direction-for-blender), Phase 3 run scene, Phase 4 characters and [iOS build steps](https://docs.unity.com/en-us/engine/6000.7/manual/platform-specific/iphone/ios-building-and-delivering/build-process).

- Integrate one modular grove kit, ground markings, materials, contact shadows and final character framing. Test every obstacle under roots and in full sun. Repeat at narrow and wide portrait aspect ratios and check the safe area.
- Run [the suite](#checks), build locally via Xcode and record the hardware and timing evidence specified in the [profiling plan](PLAN.md#toolchain-and-verification). Keep generated builds local and ignored.
- Ask a fresh player to start, avoid each obstacle, recover from a mistake, get tagged, retry and check the best after relaunch. Observe where the player hesitates. Test interruption and explicit resume.

**Review** in `docs/reviews/phase-5.md` with a local iPhone recording, test counts, frame-time and memory results, reproduction steps and unresolved issues.

**Finish when** [checks A through F](PRD.md#what-the-build-needs-to-prove) have recorded results on the intended hardware and pass. Keep any missed target visible. A simulator-only result leaves device verification open. Stop before distribution.

## Checks

The repository currently contains planning documents. Run the first block now or when resuming. The other commands become useful when their phase creates the inputs.

```sh
git status --short --branch
git log -1 --oneline
test -r ../image-assets/ottie/IMG_2310.JPG
cat docs/{PRD,PLAN,PHASES,TASKS,WORK_LEDGER,RESEARCH}.md
```

From Phase 2, close the project in the Editor and run the [Unity Test Framework](https://docs.unity.com/en-us/engine/6000.7/manual/programming-environment/test-framework-introduction/running-tests/run-tests-from-command-line) from the repository root. Check the result counts and failures in both XML reports.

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

For Phase 4, inspect the editable character scenes and reopen the integrated test scene from the Unity project window.

```sh
open -a Blender Art/Characters/Ottie.blend
open -a Blender Art/Characters/Luna.blend
open -a "/Applications/Unity/Hub/Editor/6000.7.1f1/Unity.app" --args -projectPath "$PWD/Game"
```
