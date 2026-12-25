# Ottie Run | Build guide

| Command | Assignment | Review deliverable | Prerequisites |
| --- | --- | --- | --- |
| [Build Phase 1](#phase-1) | Model, rig and animate Ottie in Blender | Neutral model, character sheet, rigged copy and motion previews | [Brief](PRD.md), [portrait](RESEARCH.md#source-portrait) |
| [Build Phase 2A](#phase-2a) | Blockout and camera | `Grove.blend`, five portrait views, lane comparisons and rough travel preview | [Ottie's scale](reviews/phase-1.md#measurements-for-the-grove), [five approved references](reviews/phase-2.md#approved-blender-references) |
| [Build Phase 2B](#phase-2b) | Ground and landscape | Joined trail sections, moss banks and ground studies | [2A](#phase-2a) layout and camera |
| [Build Phase 2C](#phase-2c) | Forest asset library | Editable scenery, asset sheet and sample glade and tunnel | [2B](#phase-2b) terrain and joins |
| [Build Phase 2D](#phase-2d) | Materials and lighting | Finished glade and tunnel studies with both transitions | [2C](#phase-2c) scenery and samples |
| [Build Phase 2E](#phase-2e) | Gameplay obstacles | Movable trunk, log and branch with measured sightlines | [2D](#phase-2d) lighting, [jump](reviews/ottie-jump.md#timing-for-integration) and [slide](reviews/ottie-slide.md#timing-for-integration) studies |
| [Build Phase 2F](#phase-2f) | Assembly and verification | Complete `Grove.blend`, overview, phone views, travel movie and measurements | [2A](#phase-2a) through [2E](#phase-2e) |
| [Build Phase 3](#phase-3) | Prototype movement in Unity | Playable obstacle sequence and input tests | [Phase 1](#phase-1) scale, [Phase 2F](#phase-2f) dimensions and framing |
| [Build Phase 4](#phase-4) | Complete the endless game loop | Repeatable runs, chase, scoring and retry | [Phase 3](#phase-3) controller and hazards |
| [Build Phase 5](#phase-5) | Model, rig and animate Luna, then integrate both characters | Blender rigs, Unity clips and motion review | [Phase 1](#phase-1) Ottie, [Phase 4](#phase-4) timing |
| [Build Phase 6](#phase-6) | Integrate the grove and verify on iPhone | Local iPhone build, video and device report | [Phase 2F](#phase-2f) grove, [Phase 4](#phase-4) loop, [Phase 5](#phase-5) actors |
| [Build Phase 7](#phase-7) | Build the approved design: every screen, the launch and the app icon | Finished screens, launch and icon on the iPhone, with captures | [Phase 4](#phase-4) screens, [Phase 6](#phase-6) iPhone build |
| [Build Phase 8](#phase-8) | Review the whole game with Din | Ranked list of improvements with his decisions | [Phase 7](#phase-7) build |
| [Build Phase 9](#phase-9) | Rising pace and tougher rows | A run that gets harder, on the iPhone | [Phase 8](#phase-8) decisions, [Phase 7](#phase-7) build |
| [Build Phase 10](#phase-10) | Rolling boulders | Boulders in the game, modeled from the chosen picture | [Phase 9](#phase-9) pace, [boulder](reviews/phase-8.md#the-chosen-boulder) |
| [Build Phase 11](#phase-11) | Big logs to run on | Ramped and blunt logs in the game | [Phase 10](#phase-10), approved [log pictures](reviews/phase-8.md#the-big-log) |
| [Build Phase 12](#phase-12) | Strawberries and fireflies | Berries to collect, their counts and the first powerup | [Phase 11](#phase-11), approved [powerup pictures](reviews/powerups.md) |
| [Build Phase 13](#phase-13) | Yarn ball and belly slide | Two powerups with new animation for Luna and Ottie | [Phase 12](#phase-12) pickups |

Run one requested phase or lettered milestone per chat. Stop after each for Din's review. Unity work begins in Phase 3.

Start at the repository root. Read the [tasks](TASKS.md) and latest [handoff](WORK_LEDGER.md). Check the listed inputs and rerun relevant [checks](#checks). Mark work in progress. Review the output, record evidence and limitations, then commit the verified checkpoint. Leave acceptance to Din.

## Phase 1

**Build Phase 1** is entirely about Ottie. Start with the [canonical portrait](RESEARCH.md#source-portrait), [likeness notes](RESEARCH.md#otties-likeness) and [Ottie brief](PLAN.md#ottie). Use Blender for the editable model. Leave the environment, Luna and Unity for later phases. The [playback guide](reviews/phase-1.md#motion-previews) lists all eleven actions, from the in-place run through the tag reaction.

1. Generate simplified design options from the portrait. Compare the face, glasses, proportions, coat and rear silhouette with Din. Refine the chosen direction before detailed modeling. Save the reference path, prompts and selected views in `Art/Concept/Ottie/`.
2. Make a consistent front, side, back and three-quarter sheet. Model the complete character in a neutral pose. Shape the face, paws, tail and frames as editable geometry. Finish the materials, UVs and textures. Leave joints and the tail base easy to deform later.
3. Render the model against a neutral background from all four angles. Include a close face view and a phone-size view from above and behind. Record height, width, foot position, forward axis and scene units for the forest.

**Review** the editable `Art/Characters/Ottie.blend`, sheet and renders together in `docs/reviews/phase-1.md`. Point out any departures from the portrait, especially the inferred back view.

**Model checks**. Confirm the saved file reopens with all textures, renders match the sheet, both feet meet the ground and the glasses sit cleanly without intersecting the eyes. Inspect the mesh and materials from all sides. Check that the ears, frames and tail remain recognizable in the small rear view. Keep the neutral file and renders available for comparison.

### Ottie in motion

Continue `Build Phase 1` from [Ottie-Animation.blend](../Art/Characters/Ottie-Animation.blend). Preserve the [unkeyed rig](../Art/Characters/Ottie-Rig.blend) and the [Storybook model](../Art/Characters/Ottie-Storybook.blend) they were built from. The [default Ottie](reviews/ottie-film.md) is newer. His [rig and actions](reviews/ottie-film-rig.md) are separate files, and new work belongs there. Rerun the [source checks](reviews/phase-1.md#verification), [rig checks](reviews/ottie-rig.md#verify-the-rig) and [all seven motion checks](reviews/ottie-tag.md#verification) before editing actions. Use the [opening sequence](PLAN.md#opening-sequence), [gait](PRD.md#dins-interview-decisions) and [proposed timings](PLAN.md#controls-before-animation).

1. Rig and skin a separate copy in `Art/Characters/Ottie-Rig.blend`. Test the shoulders, hips, paws, spine, tail and face in extreme poses. Check the [groom](reviews/phase-1.md#how-the-coat-works) follows the skin and the rigid glasses clear the eyes.
2. Start with an in-place run cycle. Check planted feet against moving ground from the side. Review the tail swing and heel visibility in the small rear view. Record stride length, frame rate and contact frames.
3. Save named Blender actions for idle, ready with a look back and glasses adjustment, run, left and right dodges, jump and landing, slide, trip and recovery, and the tag reaction. Keep gameplay timing adjustable for later Unity tests.

**Review** the rigged file and motion previews alongside the neutral model in [the Phase 1 review](reviews/phase-1.md). Record clip ranges, loop points and reproduction steps.

**Finish when** the rigged copy reopens with its textures and actions, all actions play, idle and run loops close cleanly, and planted feet hold contact. Inspect the coat, glasses and tail throughout the actions from the side and rear. Confirm the neutral source is unchanged. Stop for Din's review before the forest.

## Phase 2

Build one continuous Blender world in six milestones. Each command above stands alone in a fresh chat. For every letter, read the [grove brief](PLAN.md#grove), [readability notes](RESEARCH.md#making-a-magical-place-legible) and [Phase 2 review](reviews/phase-2.md). Follow the five approved images in trail order. Use the [grove checks](#grove-checks) before and after the requested work.

Create `Art/World/Grove.blend` in 2A and continue from that editable scene in each later chat. Preserve the Phase 1 sources. Save review media under `Art/Review/Grove/` by milestone and link it from [the review](reviews/phase-2.md) with reproduction commands, measurements and limitations. Update the [tracker](TASKS.md) and [ledger](WORK_LEDGER.md). Return the review, local commit ID and next command. If blocked, give the same command and identify the missing input and owning milestone.

### Phase 2A

**Build Phase 2A | Blockout and camera.** Start from [neutral Ottie](../Art/Characters/Ottie.blend), [his measurements](reviews/ottie-film.md#measurements) and the [five approved views](reviews/phase-2.md#approved-blender-references). Link only the static `Ottie` collection for scale. Exclude `Studio`.

1. Lay out a straight 6 m trail with lane centers at X = −2, 0 and +2 m. Start with 64 m of travel and scenery beyond. Mark the five camera positions on that path.
2. Block in the banks, mushroom groups, canopy and high roots with simple shapes and broad light and shade. Carry the same landmarks through the [transitions](reviews/phase-2.md#trail-transitions).
3. Set one 9:16 chase camera. Compare centered framing with gentle lateral follow in the outside lanes. Keep the lens and height consistent along the trail. Put a temporary marker in each lane 12 m ahead to check the view, especially at the bright exit.

**Review** five center-lane portraits, left and right lane comparisons and a rough camera pass at 8 m/s. Record the camera settings and distances along the path.

**Finish when** the scene reopens with Ottie at scale and all five views come from the same trail. From each lane, Ottie stays fully in frame and all three markers remain visible. Stop for Din's composition review before detailing.

### Phase 2B

**Build Phase 2B | Ground and landscape.** Use the [2A](#phase-2a) camera and layout. Divide the trail into reusable sections with measured origins and join points. Shape the rolling banks and distant terrain. Paint the honey earth and two subtle worn seams across section boundaries.

**Review** a top view with section lengths, close views of the joins and phone views of the ground in sun, shade and at the exit.

**Finish when** adjacent pieces align without gaps, steps or texture breaks, the three lanes keep their spacing and both worn seams can be followed through the joins. Keep the banks outside the playable surface.

### Phase 2C

**Build Phase 2C | Forest asset library.** Place editable scenery on the [2B](#phase-2b) ground. Start with a representative patch of Strawberry Glade, then build a Root Cathedral sample. Model trees, twisting root arches, spotted red caps, blue bells, moss, bushes, ferns, clover, daisies and background canopy. Vary the prominent silhouettes and instance reusable pieces.

**Review** an asset sheet with names, dimensions and origins, plus glade and tunnel views from the saved camera.

**Finish when** each family has an editable source, instances can be placed independently and the two sample layouts frame all three lanes without foliage intruding on the path. Keep the high decorative arches distinct from the low branch planned for 2E.

### Phase 2D

**Build Phase 2D | Materials and lighting.** Finish the [2C](#phase-2c) glade sample first. Use it to judge the tunnel and [both transitions](reviews/phase-2.md#trail-transitions). Paint bark, moss and foliage gradients. Balance warm earth and soft sunlight against jade shade. Keep Ottie's contact shadow small and the clearing visible through the arches.

#### Film look

Din asked on 21 December 2026 for surroundings that feel more like a film. Aim for a realistic animated film that suits Ottie, close to the [glade](../Art/Concept/Grove/01-strawberry-glade.png) and [cathedral](../Art/Concept/Grove/02-root-cathedral.png) images. Photorealism is not the goal.

1. **Light.** Use a low, warm sun from one side and cool shade opposite. Dapple the trail with leaf shadows and send a few sunbeams through the roots.
2. **Glow.** Let sunlight pass through leaves, petals and mushroom gills.
3. **Air.** Separate the rows of trees with soft blue-green haze. Replace the flat pale glow at the end of the trail.
4. **Surfaces.** Give moss real tufts, bark deeper grooves with brown under the blue, and red caps a fuzzy felt edge. Vary the leaf colors and add a few worn or curled leaves.
5. **Variety.** Loosen the treetops to show branches and sky. Add fallen leaves, twigs and small roots where plants meet the ground. Replace the blockout clouds.
6. **Camera.** Add a gentle glow on highlights and a color grade. Keep background blur very light so players can see what's ahead.

Show Din a glade before and after beside its concept image before carrying the look into the tunnel. Keep tufts and see-through leaves close to the trail. Record which effects can be baked for the iPhone and which need a device test.

**Review** matched color and grayscale phone views at the five saved positions alongside the approved images. Record supporting textures and lighting settings.

**Finish when** every texture resolves on reopen, Ottie's silhouette separates from the ground and both lane seams survive the darkest arch and brightest exit. Inspect the approach and first arch together for continuity of light and landmarks. The [2C checks](reviews/phase-2.md#verification-for-2c) for clearance, buried roots and sightlines still pass after any change to the plants.

### Phase 2E

**Build Phase 2E | Gameplay obstacles.** In the [2D](#phase-2d) scene, make a one-lane standing trunk, a fallen log with a pale cut end and a low branch with a leaf fringe and clear opening beneath. Start with the [42 cm jump bar height](reviews/ottie-jump.md#timing-for-integration) and [98 cm slide clearance](reviews/ottie-slide.md#timing-for-integration). Keep all three separate from the ground and scenery.

**Review** the measured shapes and gaps, plus the same hazard placements from all three lanes in sun and shade. Include the bright exit and compare color with grayscale at [12 m](PLAN.md#fair-endless-ground).

**Finish when** each hazard moves independently and a reviewer can identify the blocked lane or required move at the sight distance in each lighting condition. Record any uncertain clearances for [Phase 3](#phase-3), where timed movement and collision tests begin.

### Phase 2F

**Build Phase 2F | Assembly and verification.** Assemble the [2B ground](#phase-2b), [2C library](#phase-2c), [2D lighting](#phase-2d) and [2E obstacles](#phase-2e) along the [2A route](#phase-2a). Inspect every join from the trail and above. Replay the full approach, tunnel and return to daylight at 8 m/s.

**Review** the editable scene, overhead map, five matched portraits, color and grayscale hazard comparisons and continuous travel movie. Publish the asset list, dependencies, camera settings, section lengths, join points, lane spacing, obstacle dimensions and clearances in the [Phase 2 review](reviews/phase-2.md).

**Finish when** the scene reopens with all dependencies, both transitions play without visible seams and the 2E visibility and placement checks still pass in the full assembly. Record open movement questions and stop for Din's world review before creating a Unity project.

## Phase 3

**Build Phase 3** uses [the opening sequence](PLAN.md#opening-sequence), [control rules](PLAN.md#controls-before-animation) and the measured models and camera views from [Phase 1](#phase-1) and [Phase 2F](#phase-2f). This is the first Unity phase.

- Create a Unity Universal 3D project under `Game/` using the [selected versions](PLAN.md#toolchain-and-verification). Ignore generated caches, builds and local signing files. Track assets with metadata, settings and the package lock. Use offline play with no account dependency.
- Implement the chase camera, fixed forward speed, swipe and keyboard controls and three hazard shapes. Match simple stand-ins to the Blender dimensions and compare the camera with the Phase 2 renders. Keep obstacle sizes adjustable until tested in motion. Add a repeatable practice sequence. Record touch, recognized action and collision events for tests.
- Run [Unity tests](#checks) and check the portrait framing and swipes on a local iOS build as soon as a device is available.

**Review** the opening sequence in `Game/Assets/Scenes/Run.unity` and a short recording with test results in `docs/reviews/phase-3.md`.

**Finish when** [check B](PRD.md#what-the-build-needs-to-prove) passes, a standing or jumping Ottie hits a low branch, a sliding Ottie clears it, a timed jump clears a log and only a dodge clears a trunk, and no valid second swipe is lost to an unfinished pose. (Since the [harder runs](reviews/harder-runs.md#a-swipe-too-early), a jump or slide swiped too early during another one does nothing. Din approved that on 25 December 2026.) Record the same input trace at 30 and 60 fps. Note unavailable hardware separately.

## Phase 4

**Build Phase 4** uses [fairness rules](PLAN.md#fair-endless-ground), the Phase 3 test scene and the [chase decisions](PRD.md#dins-interview-decisions).

- Assemble reusable sections and a seeded chooser. Include the practice sequence as a test fixture. Verify every permitted join from all three lanes.
- Add Luna's chase states with a simple stand-in. Add ready, run, pause, catch and retry, the local best and app interruption handling. Keep scoring separate from animation.
- Run [Unity tests](#checks). Check first contact, lingering overlap, crossing two colliders in one row on successive frames, two distinct hits, expiry on the exact boundary, pause during recovery, relaunch and ten retries. Save a failing seed and its action trace if a route fails.

**Review** in `docs/reviews/phase-4.md` with a playable scene, a replay seed and a recording of both escape and tag.

**Finish when** [checks C and D](PRD.md#what-the-build-needs-to-prove) pass, every legal join passes the reachability check and 100 seeded runs of 100 sections each have a safe route. A ten-minute automated run must recycle scenery with bounded active counts. Confirm retries start on clear ground.

## Phase 5

**Build Phase 5** uses the film [posing rig](../Art/Characters/Ottie-Film-Rig.blend) and [animation copy](../Art/Characters/Ottie-Film-Animation.blend), the [Luna and animation brief](PLAN.md#luna-and-motion) and [Phase 4](#phase-4) speed and chase timings. See the [Tag handoff](reviews/ottie-tag.md#timing-for-integration) for the shoulder target and facial shapes.

- Design Luna in profile and from behind, then model and texture her in `Art/Characters/Luna.blend`. Rig Luna and use Ottie's existing rig and actions. Preserve both Phase 1 sources. Test one in-place stride on each Generic rig before importing the remaining clips. Inspect the contact foot and shadow at running speed in Unity.
- Match Ottie's clips to the tested gameplay timings. Give Luna a crouch, bound and tag. Integrate and compare the same input trace before and after the swap.

**Review** the rigs in `Art/Characters/`, exports in `Game/Assets/Characters/` and motion captures in `docs/reviews/phase-5.md`.

**Finish when** clean reimport preserves both rigs, scale and materials. The loops have no visible foot drift or snapping. Tail and glasses stay attached through the slide. The same replay produces identical contacts and score after replacing the stand-ins. Confirm Luna leaves the next hazard visible.

## Phase 6

**Build Phase 6** uses the [Phase 2F](#phase-2f) grove in `Art/World/Grove.blend`, [Phase 4](#phase-4) run scene, [Phase 5](#phase-5) characters and [iOS build steps](https://docs.unity.com/en-us/engine/6000.7/manual/platform-specific/iphone/ios-building-and-delivering/build-process).

- Export and integrate the existing grove sections, props and obstacles. Match the ground markings, materials, contact shadows and camera to the Phase 2 reference renders. Test every obstacle under roots and in full sun. Repeat at narrow and wide portrait aspect ratios and check the safe area.
- Run [the suite](#checks), build locally via Xcode and record the hardware and timing evidence specified in the [profiling plan](PLAN.md#toolchain-and-verification). Keep generated builds local and ignored.
- Ask a fresh player to start, avoid each obstacle, recover from a mistake, get tagged, retry and check the best after relaunch. Observe where the player hesitates. Test interruption and explicit resume.

**Review** in `docs/reviews/phase-6.md` with a local iPhone recording, test counts, frame-time and memory results, reproduction steps and unresolved issues.

**Finish when** [checks A through F](PRD.md#what-the-build-needs-to-prove) have recorded results on the intended hardware and pass. Keep any missed target visible. A simulator-only result leaves device verification open. Stop before distribution.

## Phase 7

**Build Phase 7** puts the approved design into the game. It covers the distance and pause signs, the opening, paused, game over and new best screens, the splash and loading screen, and the app icon. It replaces the simple [Phase 4 screens](reviews/phase-4.md#try-it). Use the finished grove and characters from [Phase 6](#phase-6) as the background, and follow the [first run](PRD.md#a-first-run).

Din approved [DESIGN.md](DESIGN.md) and every [picture](DESIGN.md#screens) on 24 December 2026, so make no new directions. Work in this order and commit each part once it is checked.

1. **Engraved words.** Start with the distance sign, because its numbers must look [cut into the wood](DESIGN.md#engraved-words) while they change. Check it on the iPhone in full sun and under the roots before building the other signs.
2. **Screens.** Build them in the existing UI Toolkit files in `Game/Assets/UI`. The screens only show the game's state, so leave the chase, scoring and controls alone. The two agreed changes are resuming from a tap anywhere after a 3, 2, 1 count, and ignoring a tap made just as Luna catches Ottie. Show Din how the count looks before finishing it.
3. **Launch.** Time a cold launch on the iPhone first. Build the approved [splash and loading screen](DESIGN.md#launch), with no jump on the way to the opening screen. Show the loading screen on every launch, even when the game is ready sooner. Din decided this because it feels better than being dropped straight into the game.
4. **App icon.** Build the grin from [Ottie.icon](DESIGN.md#app-icon) in every style. Find out early whether Unity's iOS export accepts it, or whether it has to be added to the Xcode project after each build.

Add motion only where it explains a change, such as pausing, a new best or the tag. Respect Reduce Motion. Keep retry as quick as it is now.

**Review** in `docs/reviews/phase-7.md` with each screen beside its approved picture, before and after pictures, an iPhone recording from the icon through a full run and retry, launch times and the test results.

**Finish when** every screen matches its approved picture and every word on wood looks engraved. Text reads clearly in full sun and under the roots, at the narrowest and widest iPhone sizes, with nothing under the Dynamic Island or home indicator. Every button is at least 44 points across. Nothing covers Ottie, Luna's approach or the next obstacle during a run. Launch goes from icon to opening screen with no blank or flashing frame. The icon is right in the default, dark, clear and tinted styles. The [Unity checks](#unity-checks) pass, the same replay gives the same distance and tag, and frame times on the iPhone stay within the Phase 6 result.

## Phase 8

**Build Phase 8** reviews the whole game with Din and turns what he finds into a ranked list of improvements. Work through it with him in the chat. It has no fixed answer.

- Play the finished game together on the iPhone. Write down what feels slow, unclear, dull or especially good, from the icon to the retry.
- Bring a few ideas for each, with quick pictures or small prototypes where words are not enough. The features saved for later in the [brief](PRD.md) are fair to discuss.
- Talk through **settings and sound**, which are not designed. Possible settings are vibration, reduced motion and resetting the best distance, which must ask first. Keep them one tap from the opening and paused screens.
- Rank the ideas with Din by how much they help the player and how much work they take. Build small ones he picks here. Give larger ones their own phase, and change the brief only if he agrees.

**Review** in `docs/reviews/phase-8.md` with what was noticed, the ideas compared and the ranked list with his decisions.

**Finish when** every idea is marked built, planned or dropped, and Din has decided on settings and sound. Anything built here passes the [Unity checks](#unity-checks). Stop before distribution.

## Phase 9

**Build Phase 9** makes the run harder with the obstacles it already has. Start from the [Phase 8 decisions](reviews/phase-8.md#what-din-decided) and [starting values](reviews/phase-8.md#starting-values).

1. **Pace.** Let speed rise with distance, then hold. Fixed speed is assumed in `RunSim`, `Reach`, `Pilot`, `OttieView`, `LunaView` and the braking in `OttieMoves`. Give them one shared source. Keep the practice sequence and saved replays at a steady 8 m/s, so they still prove that nothing else changed.
2. **Rows.** Set the space between rows by time, and bring it down as the run goes on. Add patterns with fewer empty lanes. Bring the hardest ones in later.
3. **Fairness.** Teach the checker about the changing speed. Every join must pass at the slowest and fastest speeds and in between, with the same half second to react. If a row cannot pass, give it more room. Do not loosen the check.
4. **Animation.** Match both runs to the ground at every speed. Look for sliding feet and a stride that is too quick at the top speed.

Before finishing, ask Din whether his 849 m best stays, since it was set on the easy trail.

**Review** in `docs/reviews/phase-9.md` with a film of an early and a late stretch, a table of speed and row time by distance, test results and the build on Din's iPhone.

**Finish when** every join and 100 long seeded runs have a safe route, the old replays end at the same distance, feet hold the ground at the lowest and highest speeds, and the [Unity checks](#unity-checks) pass. Ten minutes on the iPhone stay within the [film look timings](reviews/film-look.md#ten-minutes). Din plays it and settles the numbers.

## Phase 10

**Build Phase 10** adds boulders that roll toward Ottie. Model the [chosen boulder](reviews/phase-8.md#the-chosen-boulder) and use the pace from [Phase 9](#phase-9).

1. **Rules first.** Use a plain ball in Unity. Its place must follow only from the game's own clock, so replays stay exact. It can only be dodged, and hitting it counts like any other hit.
2. **A clear lane.** The boulder's lane stays empty for as far as it rolls in view, worked out for the speed at that point. It never touches an obstacle, not even in the distance. Add this to the fairness check and test it on long seeded runs.
3. **Teach it.** The first boulder of a run comes alone, in plain sight.
4. **Model.** Build it in `Art/World/Grove.blend` with the other obstacles, with three levels of detail. Turn it by the distance it rolls. Add its shadow and a little dust, then record the iPhone's shader list again.

**Review** in `docs/reviews/phase-10.md` with a film in sun and shade, the boulder beside its picture and the test results.

**Finish when** no boulder passes through anything on 100 long seeded runs, each one has a safe answer from every lane, it rolls without sliding, and Din can tell at speed that it is coming toward him. The [Unity checks](#unity-checks) pass and iPhone timings stay within Phase 9.

## Phase 11

**Build Phase 11** adds [big logs](../Art/Concept/BigLog/01-big-log.png) that Ottie can run on. It is the largest of the three, because the ground is no longer flat. Build it in this order and show Din the plain version before modeling.

1. **Height.** Give the simulation a ground height for each lane and distance. Ottie runs up a ramp, along the top and off the far end, and can jump, slide and change lanes up there. Settle what happens when he steps off the side, steers into the side from the ground or meets the blunt end. The [starting idea](reviews/phase-8.md#starting-values) for the blunt end is a scramble up that counts as a hit.
2. **Routes.** Make the log worth taking. Trunks, small logs and boulders fill the lanes beside it. The checker must follow both heights.
3. **View.** Let the camera rise part of the way with him. Then run [see_grove_game.swift](../Art/Tools/see_grove_game.swift) for the new heights and pack the grove again, because it was trimmed to the present view. Keep Luna, both shadows and the tag right on top of a log.
4. **Model.** Build both ends from the picture, with green moss for the way up and a ringed face for the wall. Add levels of detail and record the shader list again.

**Review** in `docs/reviews/phase-11.md` with a film of every way on and off a log, in sun and shade, and the test results.

**Finish when** every route on both heights is fair, feet stay on the ramp and the top, no holes show in the grove from up there, and Din can tell the two ends apart at speed. The [Unity checks](#unity-checks) pass and iPhone timings stay within Phase 10.

## Phase 12

**Build Phase 12** gives Ottie something to collect. Start from the [approved pictures](reviews/powerups.md) and their [starting values](reviews/powerups.md#starting-values).

1. **Strawberries.** Use plain shapes first. Which ones he picks up must follow only from the game's own clock and his place, so replays stay exact. Berries never decide whether a trail is fair.
2. **Lines.** Place berries by row pattern. They arc over a small log, run low under a branch and lie along the top of a big log. Some mark an easy way and some reward a harder one, but a line never leads into something he cannot answer.
3. **Count.** Add the small sign under "Best". Show the run's berries and the best count on the result sign, and keep the best count on the phone. Nothing is unlocked or bought.
4. **Fireflies.** Add the jar, the rule that spaces powerups and the swarm. It fetches berries from all three lanes for a set time, and he can see when it is about to end.
5. **Models.** Build the berry and the jar from their pictures. Many berries show at once, so draw them together and make them cheap. Record the iPhone's shader list again.

**Review** in `docs/reviews/phase-12.md` with a film in sun and shade, the pickups beside their pictures and the test results.

**Finish when** every berry on 100 long seeded runs can be reached without a forced hit, replays give the same count each time, both counts are right after a restart, and Din finds the berries easy to see and fun to follow. The [Unity checks](#unity-checks) pass and iPhone timings stay within Phase 11.

## Phase 13

**Build Phase 13** adds the two powerups that need new acting: the [yarn ball](../Art/Concept/Powerups/06-game-yarn.png) and the [belly slide](../Art/Concept/Powerups/08-game-slide.png). Use the pickup rules from [Phase 12](#phase-12). Show Din each one with plain shapes before animating.

1. **Yarn rules.** Ottie carries one ball, and it is clear on screen that he has it. The next hit uses it up. Luna drops back, even if she was already close, and the hit does not count toward the tag.
2. **Slide rules.** For a set time he goes faster, nothing can hurt him and what he meets is knocked aside. He can still change lanes. It ends only just after a row, with the whole gap ahead to get up in. The checker must cover the row that follows.
3. **Acting.** In Blender, animate Luna batting the yarn, and Ottie diving down, sliding and getting up. Join them to the run and the stumble without a jump in the pose.
4. **Look.** Build the yarn and the dewdrop from their pictures. Add the water, a small splash and the logs, trunks and branches that fly aside. Record the shader list again.

**Review** in `docs/reviews/phase-13.md` with a film of both powerups in sun and shade, including the yarn while Luna is close, and the test results.

**Finish when** both rules hold on 100 long seeded runs with powerups, no slide ends in a hit he could not avoid, the poses join cleanly, and Din can say what each pickup does after seeing it once. The [Unity checks](#unity-checks) pass and iPhone timings stay within Phase 12.

## Checks

Run these checks from the repository root when resuming. Use the commands for inputs that should already exist.

```sh
git status --short --branch
git log -1 --oneline
cat docs/{PRD,PLAN,PHASES,TASKS,WORK_LEDGER,RESEARCH}.md
# Original portrait for Phase 1 likeness checks
test -r ../image-assets/ottie/IMG_2310.JPG
```

Open each saved Blender source for inspection when its phase produces it and again when using it as an input. Review the saved cameras and check for missing external files in Blender. Record exact render commands or scene settings in the phase review.

```sh
# Inspect Ottie after Phase 1
open -a Blender Art/Characters/Ottie.blend
# Inspect the rig once saved
open -a Blender Art/Characters/Ottie-Film-Rig.blend
# Press Space for the Tag preview at 928 through 1107
# Play Trip and Recovery at 831 through 926 or Slide at 734 through 829
# Play Jump and Landing at 627 through 732 or the dodges at 506 through 625
# Play Idle and Ready at 25 through 504 or Run at 1 through 24
open -a Blender Art/Characters/Ottie-Film-Animation.blend
# Inspect the grove from Phase 2A onward
open -a Blender Art/World/Grove.blend
# Inspect Luna after Phase 5
open -a Blender Art/Characters/Luna.blend
```

### Grove checks

Run from the repository root. Verify the [approved inputs](reviews/phase-2.md#approved-blender-references) in trail order. For 2A, also run the [neutral Blender source check](reviews/ottie-film.md#verification) with `Art/Tools/check_ottie.py`. The first 2A build creates the grove. On later runs, reopen the saved scene and repeat the previous milestone's checks from the [review](reviews/phase-2.md) before editing.

```sh
(
  set -e
  test -r Art/Characters/Ottie.blend
  git diff --exit-code ed51b95 -- Art/Characters/Ottie.blend
  for view in 01-strawberry-glade 04-approach 05-first-arch 02-root-cathedral 06-daylight
  do
    test -r "Art/Concept/Grove/$view.png"
    git diff --exit-code 37ba881 -- "Art/Concept/Grove/$view.png"
  done
)
```

After each milestone, reopen `Art/World/Grove.blend` in Blender. Check the linked collection and missing files, inspect the saved camera views and repeat the milestone's finish checks. Confirm the Phase 1 source and approved images are unchanged. Record which checks were automatic and which need Din's judgment.

### Unity checks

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
