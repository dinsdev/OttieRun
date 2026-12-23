# Phase 2 | From glade to tunnel and back

## Phase 2F | The finished grove

**Approved by Din on 22 December 2026, completing Phase 2.** The ground, forest, light and obstacles now make one trail in [Grove.blend](../../Art/World/Grove.blend). The clearing past the tunnel is fully planted, and the obstacles change order along the way.

[**Watch the eight-second pass**](../../Art/Review/Grove/2F/Travel.mp4). Ottie moves around the obstacles and back to the center for each stop.

![Five views along the finished trail with obstacles in changing lanes](../../Art/Review/Grove/2F/Run.png)

![The grove from above, then cut below the canopy to show the sections, stops and obstacles](../../Art/Review/Grove/2F/Map.png)

| View | Look for |
| --- | --- |
| [Travel movie](../../Art/Review/Grove/2F/Travel.mp4) | Entry into shade from 2 to 4 seconds and return to daylight from 6. Watch for flicker, sudden pops or a break in the ruts. |
| [Clear trail beside the concepts](../../Art/Review/Grove/2F/Concepts.png) | The same five stops without obstacles, under the approved images. |
| [Joins from above](../../Art/Review/Grove/2F/Joins.png) and [from the trail](../../Art/Review/Grove/2F/Joins-ahead.png) | No line, step or change of color where sections meet. |
| [Light test in color](../../Art/Review/Grove/2F/Lights.png) and [grayscale](../../Art/Review/Grove/2F/Lights-gray.png) | Can you name each move at a glance? |
| [Glade](../../Art/Review/Grove/2F/Glade-lanes.png), [Cathedral](../../Art/Review/Grove/2F/Cathedral-lanes.png) and [Daylight](../../Art/Review/Grove/2F/Daylight-lanes.png) lanes | The same test from all three lanes. |

### What changed in 2F

- **Clearing.** 191 more plants between 65 and 122 m, and moss tufts on two more sections. These use the approved 2C sources.
- **Varied run.** Five rows at 20, 34, 50, 68 and 84 m. No two share an order. The gaps are 14, 16, 18 and 16 m.
- **Light test.** The nine approved 2E copies are hidden in `11 | Light test rows`. Hide `10 | Obstacles` and show that collection to repeat the test.
- **Unchanged.** All 733 objects from the approved 2E scene kept their shape, position, materials and light.

| Distance | Left | Center | Right |
| ---: | --- | --- | --- |
| 20 m | Trunk | Log | Open |
| 34 m | Open | Branch | Log |
| 50 m | Trunk | Open | Branch |
| 68 m | Branch | Log | Trunk |
| 84 m | Open | Branch | Trunk |

### Measurements for Unity

One Blender unit is one meter. Travel follows −Y, up is +Z, and screen left is +X.

| Item | Value |
| --- | --- |
| Lanes | Centers at X = +2, 0 and −2 m from screen left. The flat trail is 6 m wide at Z = 0. |
| Sections | Glade, Approach, Cathedral and Daylight, 16 m each. The clearing repeats beyond. Two seconds per section at 8 m/s. |
| Join points | Y = 0, −16, −32, −48 and −64 m, at X = Z = 0. The next piece starts at local (0, −16, 0). |
| Camera | 30 mm lens on a 36 mm vertical sensor, 9:16, 5.5° down. 2.89 m up and 5.30 m behind Ottie. |
| Side follow | 62.5% of Ottie's sideways move, or 1.25 m in an outer lane |
| Headroom | Nearest plant 3.05 m from the center below 3 m. Arches at least 4.17 m up, sunbeams 3.12 m. |
| Trunk | 1.70 x 1.60 x 2.60 m. Dodge only. |
| Log | 1.80 x 0.42 x 0.42 m. Ottie clears it by 26.6 cm. |
| Branch | 2.00 x 1.03 x 2.30 m, with an opening 1.59 m wide and 1.00 m high. Ottie clears it by 13.1 cm. |
| Row spacing | 14, 16 or 18 m, with 16 m or more after a center trunk |

**Center trunks need more room.** With a 14 m gap, a center trunk Ottie has just passed hides up to 99% of a center log 12 m ahead when he returns to the middle. At 16 m it hides nothing. The [scene check](../../Art/Tools/check_grove_run.py) now rejects the short gap.

### Assets and dependencies

| Family | Placed | Family | Placed | Family | Placed |
| --- | ---: | --- | ---: | --- | ---: |
| Broadleaf | 17 | Red cap | 8 | Daisy | 124 |
| Shade tree | 12 | Blue bells | 10 | Bush | 76 |
| Root arch | 6 | Fern | 87 | Moss | 104 |
| Root | 4 | Clover | 208 | Canopy | 150 |

The [asset sheet](#asset-sheet) lists all 30 plants with sizes and origins. The scene also holds 13 ground sections, 13 grass verges, eight stretches of moss, ten sunbeams and the three obstacle sources.

The only external file is [Ottie.blend](../../Art/Characters/Ottie.blend), linked by a relative path. All textures are packed. It needs Blender 5.2.2 LTS.

### Verification for 2F

Checked on the saved scene, 22 December 2026.

| Check | Result |
| --- | --- |
| Reopen | The scene opens with its Ottie link and packed textures. The approved 2E objects are unchanged. |
| Sight | Every obstacle is at least 98% clear at 12 m from all three lanes. Nothing Ottie passes hides him from the camera. |
| Clearance | 38,961 sightline checks passed. Jump clears the log by 26.6 cm. Slide clears the branch by 13.1 cm. |
| Light test | The 2E contrast test passes again in the finished grove, from every lane. The weakest reading is 71.5 of 255, on trunk bark in the Cathedral. |
| Joins from above | Both ruts run unbroken through all six joins. The step at a join is never larger than a normal row. |
| Joins in motion | The three joins in the movie change 1.00 to 1.02 times as much as the frames around them. |
| Movie | 480 frames at 60 fps, none missing or repeated. Brightness never jumps by more than 0.33 of 255 in one frame. |
| Ruts in motion | 41,904 samples. Ten read no darker than the soil, all within the 0.1% limit. |

Three tests changed during this phase:

- **Shadow edges.** The older rut test averages the soil on both sides. That fails where a tree shadow ends exactly on a rut. The new test uses the sunny side there.
- **Lane changes.** The first flash test tripped when the camera slid sideways. Those frames are now compared with each other, and every frame gets a direct brightness test.
- **Movie against stills.** The limit rose from 3 to 3.5 because the lighter movie setting makes leaves about 1.4 of 255 brighter. The frame at 16 m reads 3.20. In return, each still must now match its own frame better than any other nearby. The next best is at least three times further off.

**Movie render setting.** Plants glow faintly, and Blender was treating every leaf as a lamp. The movie skips that, which halves the render time. The glow still shows. The stills use the full setting.

**Limits.** Ottie holds his neutral pose and glides past obstacles, so this shows the route and framing, not gameplay. Placed plants rose from 11.88 to 13.86 million triangles, still far too heavy for a phone. Nothing here has run on an iPhone.

### Movement questions for Phase 3

- Timed swipes, steering in the air or while low, and simplified collision shapes. The [2E questions](#open-for-phase-3) still stand.
- Whether the branch stems count as a hit when Ottie drifts sideways.
- How fast the camera should follow a lane change. The movie moves with Ottie and adds no delay.
- What to do when Ottie steps in behind something he just passed. It then stands between him and the camera. The first route hid him for up to 14 frames at the 34 m branch, so the movie waits until 38 m. A player will not wait, so the game needs to fade the obstacle or adjust the camera.
- Whether a player can name each move in time. No fresh reviewer has tried.

### Reopen and reproduce 2F

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
G=Art/World/Grove.blend
"$B" --factory-startup -b "$G" --python-exit-code 1 -P Art/Tools/check_grove.py
"$B" --factory-startup -b "$G" --python-exit-code 1 -P Art/Tools/review_grove_run.py -- check
for move in jump slide
do
  "$B" --factory-startup -b Art/Characters/Ottie-Film-Animation.blend --python-exit-code 1 -P Art/Tools/check_obstacle_moves.py -- "$move" || break
done
```

To rebuild from the approved 2E scene, restore it in scratch space. The [builder](../../Art/Tools/build_grove_run.py) saves a draft in `.work/grove-2f/`. Run the [renders](../../Art/Tools/render_grove_run.py) one at a time. Two at once fill 16 GB of memory and are no faster.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
BASE=.work/grove-2f/base
D=.work/grove-2f/Grove.blend
mkdir -p "$BASE/World"
git show 6e1be2a:Art/World/Grove.blend | git lfs smudge > "$BASE/World/Grove.blend"
ln -sfn "$PWD/Art/Characters" "$BASE/Characters"
"$B" --factory-startup -b "$BASE/World/Grove.blend" --python-exit-code 1 -P Art/Tools/build_grove_run.py
for pass in portraits lanes above travel
do
  "$B" --factory-startup -b "$D" --python-exit-code 1 -P Art/Tools/render_grove_run.py -- "$pass" || break
done
"$B" --factory-startup -b "$D" --python-exit-code 1 -P Art/Tools/review_grove_run.py -- stills
"$B" --factory-startup -b "$D" --python-exit-code 1 -P Art/Tools/review_grove_run.py -- travel
```

The camera pass takes about 40 minutes on an M5. To resume it, add `--frames FIRST 480` with the first missing frame.

## Phase 2E | Gameplay obstacles

**Approved by Din on 22 December 2026.** A trunk to dodge, a log to jump and a branch to slide under now stand in the [grove](../../Art/World/Grove.blend).

![The three obstacles 12 m ahead in the glade, the tunnel and the exit](../../Art/Review/Grove/2E/Lights.png)

![Each obstacle from the trail, the side and above, with its measured size](../../Art/Review/Grove/2E/Shapes.png)

| View | Look for |
| --- | --- |
| [Glade](../../Art/Review/Grove/2E/Glade-lanes.png), [Cathedral](../../Art/Review/Grove/2E/Cathedral-lanes.png) and [Daylight](../../Art/Review/Grove/2E/Daylight-lanes.png) lanes | Can you name the move for each lane at a glance? |
| [Grayscale](../../Art/Review/Grove/2E/Lights-gray.png) | The shapes still read without color. |
| [Mixed layout](../../Art/Review/Grove/2E/Mixed.png) | The same pieces in changing lanes, pairs and gaps. |

**The matching rows are a test.** They keep the order fixed so only the light changes. Din wants real runs to vary the order, lanes and combinations so they never feel repetitive. The [run patterns](../PLAN.md#fair-endless-ground) belong to Phases 3 and 4.

### Measured sizes

| Obstacle | Width x depth x height | Triangles | Room for Ottie |
| --- | --- | --- | --- |
| Trunk | 1.70 x 1.60 x 2.60 m | 35,920 | None. Dodge it. |
| Log | 1.80 x 0.42 x 0.42 m | 22,448 | Matches the 42 cm [jump limit](ottie-jump.md#timing-for-integration). |
| Branch | 2.00 x 1.03 x 2.30 m | 15,710 | Opening 1.59 m wide and 1.00 m high, above the 98 cm [slide limit](ottie-slide.md#timing-for-integration). |

The branch grew from the proposed 2.1 m to 2.3 m because the flatter crown looked like a garden bench. Its opening narrowed from 1.65 m to make room for twisted stems.

### Edit and move obstacles

- The sources are in the `Library | Obstacles` scene. Every copy follows an edit there.
- The nine copies are in `10 | Obstacles`. Each moves alone. Use Alt+D for another copy, or hide the collection for a clear trail.
- The origin is the lane center on the ground, and local +Y faces the player.

### Verification for 2E

- The [scene check](../../Art/Tools/check_grove.py) passed with every earlier test and the new [obstacle checks](../../Art/Tools/check_grove_obstacles.py) for size, opening, grounding and independent movement.
- The [contrast check](../../Art/Tools/review_grove_obstacles.py) measured all nine views at 324 x 576. Bark is at least 71 of 255 levels darker than the trail beside it. Cut wood is at least 116 levels lighter than the bark. The trail shows through the slide opening in every view.
- The [movement check](../../Art/Tools/check_obstacle_moves.py) played the film Ottie, hair included, against the real shapes at 8 m/s, sampled at whole frames.

| Move | Gap at the planned timing | Timing that still clears |
| --- | --- | --- |
| Jump over the log | 26.6 cm | 208 ms one way, 210 ms the other |
| Slide under the branch | 13.1 cm | 138 ms one way, 275 ms the other |

### Open for Phase 3

- The timing above uses fixed Blender poses in the lane center. Swipe input, steering in the air or while low, and the simplified collision shapes are untested.
- The opening leaves about 30 cm on each side of Ottie at his widest. Decide whether the stems count as a hit when he drifts sideways.
- A trunk hides what stands behind it in the same lane. Check patterns for a hidden second hazard.
- No fresh reviewer has tried to name the moves, and nothing has run on an iPhone.

### Reopen and reproduce 2E

The current scene also holds the 2F run. For these checks, use the scene from Git at `6e1be2a` as `G`.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
G=Art/World/Grove.blend
"$B" --factory-startup -b "$G" --python-exit-code 1 -P Art/Tools/check_grove.py
"$B" --factory-startup -b "$G" --python-exit-code 1 -P Art/Tools/review_grove_obstacles.py -- check
for move in jump slide
do
  "$B" --factory-startup -b Art/Characters/Ottie-Film-Animation.blend --python-exit-code 1 -P Art/Tools/check_obstacle_moves.py -- "$move" || break
done
```

To rebuild from the approved 2D scene, restore it in scratch space. The [builder](../../Art/Tools/build_grove_obstacles.py) saves a draft in `.work/grove-2e/`.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
BASE=.work/grove-2e/base
D=.work/grove-2e/Grove.blend
R=Art/Tools/render_grove_obstacles.py
mkdir -p "$BASE/World"
git show cf6727c:Art/World/Grove.blend | git lfs smudge > "$BASE/World/Grove.blend"
ln -sfn "$PWD/Art/Characters" "$BASE/Characters"
"$B" --factory-startup -b "$BASE/World/Grove.blend" --python-exit-code 1 -P Art/Tools/build_grove_obstacles.py
"$B" --factory-startup -b "$D" --python-exit-code 1 -P "$R" -- studies
"$B" --factory-startup -b "$D" --python-exit-code 1 -P "$R" -- mixed
"$B" --factory-startup -b "$D" --python-exit-code 1 -P "$R" -- lanes
"$B" --factory-startup -b "$D" --python-exit-code 1 -P Art/Tools/review_grove_obstacles.py -- stills
```

The saved scene is 95 MiB in Git LFS.

### Obstacle references

**Din chose these to model on 21 December 2026.** Codex made them from the finished grove with [these prompts](../../Art/Concept/Obstacles/prompts.md).

| Sun | Shade |
| --- | --- |
| ![Trunk, log and branch across three lanes in the sunny glade](../../Art/Concept/Obstacles/06-sun.png) | ![The same three obstacles in the shaded root tunnel](../../Art/Concept/Obstacles/07-shade.png) |

| Obstacle | Move | Follow for the model |
| --- | --- | --- |
| [Trunk](../../Art/Concept/Obstacles/01-trunk.png) | Dodge | Pale splintered crown, dark ridged bark and moss on one shoulder. Turn or trim the side knot so it stays inside the lane. |
| [Log](../../Art/Concept/Obstacles/02-log.png) | Jump | Pale ringed ends turned slightly toward the player. The [slim version](../../Art/Concept/Obstacles/03-log-slim.png) has the flatter moss. |
| [Branch](../../Art/Concept/Obstacles/05-branch-tall.png) | Slide | The tall opening from this sheet with the gnarled stems from the [first version](../../Art/Concept/Obstacles/04-branch.png). |

### Starting sizes

These were the proposals before modeling. The [measured sizes](#measured-sizes) replace them. Only the 42 cm and 98 cm limits come from the [jump](ottie-jump.md#timing-for-integration) and [slide](ottie-slide.md#timing-for-integration) studies.

| Obstacle | Width | Height | Opening |
| --- | --- | --- | --- |
| Trunk | 1.7 m at the roots, 1.3 m at the shaft | 2.6 m | None |
| Log | 1.8 m | 0.42 m including moss | None |
| Branch | 2.0 m | 2.1 m | 1.65 m wide with every leaf at least 0.98 m above the ground |

### What the pictures show

- Scaled to the proposed widths, the first log is about 0.56 m tall and the slim one about 0.30 m. The target sits between them.
- On the same basis, the first branch opening is about 0.7 m high and the taller one about 1.1 m. Both grove views show it too low.
- In the [grayscale pair](../../Art/Concept/Obstacles/08-grayscale.png), the pale leaf fringe nearly matches the trail. Keep the dark bough visible just above it, or deepen the fringe.
- The grove views are painted edits. They do not measure the 12 m sight distance or cover the outside lanes and the bright exit. The [2E checks](#verification-for-2e) do.

## Phase 2D | Materials and lighting

**Approved by Din on 21 December 2026.** The same light and materials now run through both transitions, the tunnel and the exit. The [ground](#phase-2b--ground-and-landscape), [camera and lanes](#phase-2a--blockout-and-camera) are unchanged.

![Five views of the finished grove from Strawberry Glade through Root Cathedral and back into daylight](../../Art/Review/Grove/2D/Film.png)

![The five approved concepts in the same order](../../Art/Review/Grove/2D/Concepts.png)

| View | Look for |
| --- | --- |
| [Cathedral before and after](../../Art/Review/Grove/2D/Cathedral-before-after.png) | Brown over blue bark, sunlit moss and soft beams between the arches. |
| [Glade before and after](../../Art/Review/Grove/2D/Glade-before-after.png) | The approved look. |
| [Into the tunnel](../../Art/Review/Grove/2D/Into-tunnel.png) and [back out](../../Art/Review/Grove/2D/Out-of-tunnel.png) | Light and landmarks change gradually over each four-view sequence. |
| [Five views in grayscale](../../Art/Review/Grove/2D/Film-gray.png) | Ottie and both seams stay readable without color. |
| [Glade](../../Art/Review/Grove/2D/Glade-lanes.png), [Cathedral](../../Art/Review/Grove/2D/Cathedral-lanes.png) and [Daylight](../../Art/Review/Grove/2D/Daylight-lanes.png) lanes | The trail ahead stays open from every lane. |

### Materials and light settings

| Part | Setting |
| --- | --- |
| Sun | 54° high, ahead of Ottie and 37° to screen left, 1.7° wide, strength 6. It was 65° high. The approach, cathedral and daylight concepts share this side. The glade concept has its sun on the right, so its shadows fall the other way. |
| Glow | Leaves, petals, bell linings, moss, gills and wool let sunlight through. |
| Haze | Starts at 11 m and shifts from soft green to pale blue-green by 112 m, warmer toward the sun. |
| Tunnel | Four golden spots on the trail, cool washes on the roots and five warm lights on the moss. Ten sunbeams follow the sun and end 3.12 m above the trail. |
| Surfaces | Moss sprigs on the banks, pads and arches. Deeper bark, brown over blue. Short red wool on the caps. |
| Variety | Open treetops, mixed leaf colors, fallen leaves, twigs, small roots and new clouds. |
| Camera | Bloom at 0.22 strength and a warm grade. No background blur. |
| Textures | The [bark, felt, moss and soil swatches](../../Art/Textures/Grove/prompts.md) from 2B and 2C, all packed. No new images. |

### Verification for 2D

- The [scene check](../../Art/Tools/check_grove.py) passed on the saved scene, with every earlier test and the new [film checks](../../Art/Tools/check_grove_light.py). All textures resolve on reopen.
- The nearest plant below 3 m is 3.051 m from the center. The bank moss stops at 3.008 m. All 38,961 sightline rays reached their markers and all 24,481 root vertices stay buried.
- Fuller plants would have crossed the trail edge, so 13 stepped back. The bells at 41.1 m and the last curl moved by up to 20 cm to clear the roots.
- Both seams stay darker than the trail in all 11 checked views. The faintest is the center lane at the exit, 6.51 of 255 levels darker. Ottie's back is at least 75 levels darker than the trail beside it in all five center views.
- All 30 comparison panels match their sources.
- The documented rebuild from the 2C commit completed, and both the rebuilt draft and the restored 2C scene passed the scene check.
- One extra tree stands out of frame at 1 m to shade the foreground.

### Phone cost

Nothing here has run on an iPhone. The placed plants rose from 6.70 to 11.88 million triangles, plus 0.56 million for the bank moss. This scene is the visual target. It is too heavy for the game as it stands.

| Can be baked or painted | Needs a device test |
| --- | --- |
| Tree and arch shadows on the trail, tunnel lights, bark and moss shading, sky, clouds, color grade | See-through leaves, moss and wool sprigs near the trail, sunbeam sheets, distance haze, bloom, Ottie's moving shadow |

**Limits.** Ferns, clover, daisies and the thin runner roots keep their 2C shapes. Planting past the exit stays light until [2F](../PHASES.md#phase-2f). The transitions were judged from still frames. No travel movie was rendered, so flicker in motion is untested until 2F.

### Reopen and reproduce 2D

Run the [grove input checks](../PHASES.md#grove-checks), then check the saved scene and review.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
G=Art/World/Grove.blend
"$B" --factory-startup -b "$G" --python-exit-code 1 -P Art/Tools/check_grove.py
"$B" --factory-startup -b --python-exit-code 1 -P Art/Tools/review_grove_light.py -- check
```

To rebuild from the approved 2C scene, restore it in scratch space. The [builder](../../Art/Tools/build_grove_light.py) saves a separate draft in `.work/grove-2d/`.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
BASE=.work/grove-2d/base
mkdir -p "$BASE/World"
git show 2e7c1a2:Art/World/Grove.blend | git lfs smudge > "$BASE/World/Grove.blend"
ln -sfn "$PWD/Art/Characters" "$BASE/Characters"
"$B" --factory-startup -b "$BASE/World/Grove.blend" --python-exit-code 1 -P Art/Tools/build_grove_light.py
"$B" --factory-startup -b .work/grove-2d/Grove.blend --python-exit-code 1 -P Art/Tools/check_grove.py
```

The current scene also holds the 2E obstacles and the 2F run. For the 2D images, use the scene from Git at `cf6727c` as `G` below. To regenerate the images, run each pass of the [renderer](../../Art/Tools/render_grove_light.py), then the [review script](../../Art/Tools/review_grove_light.py). It writes to `.work/grove-2d/review/`.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
G=Art/World/Grove.blend
R=Art/Tools/render_grove_light.py
"$B" --factory-startup -b "$G" --python-exit-code 1 -P "$R"
"$B" --factory-startup -b "$G" --python-exit-code 1 -P "$R" -- --stops Glade Cathedral Daylight --lanes Left Right
"$B" --factory-startup -b "$G" --python-exit-code 1 -P "$R" -- --metres 18 21 24 27 50 54 59 62
"$B" --factory-startup -b --python-exit-code 1 -P Art/Tools/review_grove_light.py -- stills
```

The saved scene is 93 MiB and lives in Git LFS. Run `git lfs install --local` and `git lfs pull` after a fresh clone.

## Phase 2C | Forest asset library

**Din approved the forest asset library on 21 December 2026** and asked for a more film-like forest. That [look](../PHASES.md#film-look) is part of 2D. The blockout trees, mushrooms, bells and arches are now modeled plants. Thirty editable sources in 12 families fill the grove as 614 linked copies. The approved [ground](#phase-2b--ground-and-landscape), [camera and lanes](#phase-2a--blockout-and-camera) are unchanged. The lights are still the 2A blockout. Final painting and light belong to [2D](../PHASES.md#phase-2d).

![Five views of the planted grove from Strawberry Glade through Root Cathedral and back into daylight](../../Art/Review/Grove/2C/Forest.png)

Judge the shapes and the framing first. [Strawberry Glade](../../Art/Review/Grove/2C/Glade.png) and the [Root Cathedral](../../Art/Review/Grove/2C/Cathedral.png) are the two dressed samples. Compare them with the [glade](../../Art/Concept/Grove/01-strawberry-glade.png) and [cathedral](../../Art/Concept/Grove/02-root-cathedral.png) references.

| View | Look for |
| --- | --- |
| [Glade lanes](../../Art/Review/Grove/2C/Glade-lanes.png) | The big cap frames the left side without covering the trail in any lane. |
| [Cathedral lanes](../../Art/Review/Grove/2C/Cathedral-lanes.png) | Bells and curls stand clear of the roots, and the exit stays open. |
| [Approach](../../Art/Review/Grove/2C/Approach.png) | A thin root loops over the first arch. Clover grows on top. |
| [First arch](../../Art/Review/Grove/2C/First-arch.png) | The first bells and curl sit at the left edge. A sliver of the last red cap stays on the right, as in the [reference](../../Art/Concept/Grove/05-first-arch.png). |
| [Daylight](../../Art/Review/Grove/2C/Daylight.png) | The last arch opens onto the red caps. Planting here is lighter until [2F](../PHASES.md#phase-2f). |

### Asset sheet

![Thirty plants with their names, dimensions, triangle counts, origins and scale bars](../../Art/Review/Grove/2C/Assets.png)

Dimensions are above the origin, which sits where the plant meets the ground. Stems and roots continue below it to stay buried on a slope.

| Family | Asset | Width × depth × height | Triangles |
| --- | --- | ---: | ---: |
| Broadleaf | Broad | 9.67 × 6.68 × 12.27 m | 70,604 |
|  | Leaning | 9.54 × 5.58 × 11.70 m | 54,300 |
|  | Tall | 8.00 × 5.49 × 15.02 m | 55,418 |
| Shade tree | Buttress | 10.71 × 6.43 × 12.15 m | 58,866 |
|  | Twist | 10.69 × 6.71 × 12.21 m | 58,866 |
| Root arch | Entrance | 17.82 × 13.08 × 9.71 m | 37,778 |
|  | Crossing | 17.53 × 10.39 × 10.98 m | 37,778 |
|  | Bow | 17.59 × 10.27 × 10.26 m | 37,778 |
| Root | Runner | 1.36 × 4.08 × 1.16 m | 5,928 |
| Red cap | Parasol | 6.35 × 6.33 × 8.82 m | 37,436 |
|  | Dome | 3.67 × 3.64 × 4.52 m | 36,464 |
|  | Button | 1.90 × 1.90 × 2.60 m | 35,492 |
| Blue bells | Trio | 2.32 × 2.66 × 4.53 m | 14,610 |
|  | Pair | 1.89 × 1.65 × 2.79 m | 9,788 |
| Fern | Curl | 1.26 × 1.23 × 2.37 m | 5,797 |
|  | Curl pair | 1.32 × 1.24 × 2.37 m | 9,959 |
|  | Crown | 2.97 × 3.11 × 0.85 m | 5,314 |
|  | Low | 1.76 × 1.76 × 0.43 m | 2,401 |
| Clover | Tall | 1.45 × 1.64 × 1.22 m | 1,490 |
|  | Patch | 1.16 × 1.60 × 0.40 m | 3,544 |
| Daisy | Trio | 0.76 × 1.09 × 0.84 m | 2,238 |
|  | Pair | 0.69 × 1.12 × 0.67 m | 1,556 |
| Bush | Sun | 2.09 × 2.18 × 1.30 m | 12,168 |
|  | Shade | 2.14 × 2.23 × 1.30 m | 12,168 |
| Moss | Cushion | 1.54 × 2.49 × 0.66 m | 12,588 |
|  | Jade cushion | 1.54 × 2.49 × 0.65 m | 12,588 |
|  | Knoll | 1.52 × 2.64 × 1.07 m | 9,698 |
| Canopy | Rounded | 8.41 × 6.40 × 11.28 m | 16,418 |
|  | Layered | 8.42 × 4.75 × 14.59 m | 16,114 |
|  | Thicket | 7.82 × 4.18 × 2.98 m | 7,976 |

### Edit and place plants

Open [Grove.blend](../../Art/World/Grove.blend) and choose `Library | Forest` from the scene menu. Edit a source there and every copy in the grove changes with it. In the `Grove | Phase 2C` scene, use Alt+D to add another copy. Move, turn or scale it without affecting the rest. Each source is also marked as an asset for the Asset Browser.

- Copies use one uniform scale and turn only around Z. Plants on the opposite bank face the trail with a half turn, so nothing is mirrored with a negative scale.
- The `Roots` vertex group marks the points that must stay underground.
- Color is painted into the `Forest wash` attribute. Its alpha blends bark into moss.
- Bark, felt and moss grain come from three packed swatches. Din approved Codex for generated textures, and it made the [bark and felt](../../Art/Textures/Grove/prompts.md#forest-swatches). The moss is the 2B swatch.

The mossy arches are the only wood over the trail. Their undersides are at least 4.18 m up, against the [98 cm slide clearance](ottie-slide.md#timing-for-integration) planned for the 2E branch. None carries a hanging leaf fringe, which is reserved for that branch.

### Landmarks that moved

All six arches, all seven red caps and three of the six bell groups kept their 2A distances. The new roots are thicker than the blockout, so the other three bell groups moved 1, 1.6 and 2 m farther along the trail, near 41, 65 and 52 m. The six curls moved by 0.2 to 1.8 m. No landmark moved more than 60 cm sideways. One small red cap at 15.9 m is new.

### Verification for 2C

The [scene check](../../Art/Tools/check_grove.py) now runs the [forest checks](../../Art/Tools/check_grove_forest.py) along with every earlier ground and camera test.

- All 30 sources are used in the grove. Both samples contain the families their references call for. Moving one of 94 copies of the same clover left the others and the source in place.
- Below 3 m, the nearest plant is 3.060 m from the center. The trail edge is at 3 m and the outer lane centers are at 2 m.
- All 38,961 sightline rays from the three lanes reached their 12 m markers.
- All 23,169 marked root vertices are buried, by at least 2 cm.
- The 20 caps, bells and curls clear the six arches and one another.
- The 60 kept objects, including the ground, camera, lights, clouds and packed maps, match the approved 2B file exactly.
- The media check found all 30 plants on the asset sheet. Both lane seams stay darker than the trail in all nine views at phone size, by at least 12.07 levels out of 255.

**Limits.** The placed plants total 6.70 million triangles, on top of the ground. That is a Blender figure and too heavy for an iPhone as it stands. The trees need lighter versions and the far rows need simple stand-ins before Unity. Nothing here has run on a phone. No travel movie was rendered for this milestone. The clouds are still blockout shapes. The cathedral is bluer and brighter than its reference until 2D.

### Reopen and reproduce 2C

The working scene has moved on to [2D](#phase-2d--materials-and-lighting). Use the restored 2C file from its [rebuild steps](#reopen-and-reproduce-2d) as `G` below.

Run the [grove input checks](../PHASES.md#grove-checks), then check the saved scene and review.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
G=.work/grove-2d/base/World/Grove.blend
"$B" --factory-startup -b "$G" --python-exit-code 1 -P Art/Tools/check_grove.py
"$B" --factory-startup -b --python-exit-code 1 -P Art/Tools/review_grove_forest.py -- check
```

To rebuild from the approved 2B scene, restore it in scratch space. The [builder](../../Art/Tools/build_grove_forest.py) saves a separate draft in `.work/grove-2c/`. Continue manual edits in the working scene.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
BASE=.work/grove-2c/base
mkdir -p "$BASE/World"
git show 78a664b:Art/World/Grove.blend | git lfs smudge > "$BASE/World/Grove.blend"
ln -sfn "$PWD/Art/Characters" "$BASE/Characters"
"$B" --factory-startup -b "$BASE/World/Grove.blend" --python-exit-code 1 -P Art/Tools/build_grove_forest.py
"$B" --factory-startup -b .work/grove-2c/Grove.blend --python-exit-code 1 -P Art/Tools/check_grove.py
```

To regenerate the images, run both passes of the [renderer](../../Art/Tools/render_grove_forest.py), then the [review script](../../Art/Tools/review_grove_forest.py). It writes to `.work/grove-2c/review/` and leaves the saved review untouched.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
G=.work/grove-2d/base/World/Grove.blend
"$B" --factory-startup -b "$G" --python-exit-code 1 -P Art/Tools/render_grove_forest.py -- portraits
"$B" --factory-startup -b "$G" --python-exit-code 1 -P Art/Tools/render_grove_forest.py -- assets
"$B" --factory-startup -b --python-exit-code 1 -P Art/Tools/review_grove_forest.py -- stills
```

## Phase 2B | Ground and landscape

**Din approved the ground and landscape on 21 December 2026.** Din had asked for ground that looks as good as the film Ottie. The trail is now sandy earth with two worn ruts, pebbles, plush moss banks and a short grass verge. Follow the ruts from the glade through the cool shade and out into daylight. The six-meter trail runs between low, rolling banks. The [camera and landmarks](#phase-2a--blockout-and-camera) stay where Din approved them.

![Five views of the painted trail in sun, under the roots and at the exit](../../Art/Review/Grove/2B/Ground.png)

[Watch the eight-second pass](../../Art/Review/Grove/2B/Travel.mp4). At 2, 4 and 6 seconds Ottie crosses a section boundary. Watch for a sideways shift in the two lines or a flash across the trail. The final two seconds take him out from under the roots.

Open [Grove.blend](../../Art/World/Grove.blend) and scrub the five Timeline markers. Solid mode shows the vertex colors for playback. Press F12 for the textured surface in Cycles. The links below open the full 1080 × 1920 renders.

| Camera stop | Frame | Ground to inspect |
| --- | ---: | --- |
| [Strawberry Glade](../../Art/Review/Grove/2B/Glade.png) | 1 | Follow both seams out of the sunlight and across the first shadow. |
| [Approach](../../Art/Review/Grove/2B/Approach.png) | 121 | The 16 m join runs under Ottie's feet. The banks turn cooler toward the first bells. |
| [First arch](../../Art/Review/Grove/2B/First-arch.png) | 211 | The next section starts 4 m ahead, just inside the tunnel. |
| [Root Cathedral](../../Art/Review/Grove/2B/Cathedral.png) | 301 | Look 8 m ahead where the ground changes from Cathedral to Daylight. |
| [Daylight](../../Art/Review/Grove/2B/Daylight.png) | 436 | Look for both seams where the trail meets the clearing 6 m ahead. |

[Compare all three lanes at the exit](../../Art/Review/Grove/2B/Exit-lanes.png). In the [left](../../Art/Review/Grove/2B/Daylight-Left.png) and [right](../../Art/Review/Grove/2B/Daylight-Right.png) views the camera moves 1.25 m with Ottie. The opposite rut leaves the frame in the near foreground. Both lines remain visible ahead of him, including in the brightest stretch.

### Sections and joins

The [measured plan](../../Art/Review/Grove/2B/Plan.png) shows four 16 m pieces on the 64 m camera pass and all 13 placements below. Travel follows −Y, to the right on the plan. At 8 m/s each section takes two seconds. The join points sit at the center of the path, X = Z = 0.

| Section in `02 \| Trail` | Distance | Origin Y | End Y | Frame at entry |
| --- | ---: | ---: | ---: | ---: |
| Clearing behind the start | −16 to 0 m | +16 m | 0 m | Before playback |
| Glade | 0 to 16 m | 0 m | −16 m | 1 |
| Approach | 16 to 32 m | −16 m | −32 m | 121 |
| Cathedral | 32 to 48 m | −32 m | −48 m | 241 |
| Daylight | 48 to 64 m | −48 m | −64 m | 361 |
| Clearing and Glade, four pairs | 64 to 192 m | −64 m, then every −16 m | −192 m | 481, the end key |

![Six pairs of ground sections viewed straight down with gold ticks beside each boundary](../../Art/Review/Grove/2B/Joins.png)

On the [close-ups](../../Art/Review/Grove/2B/Joins.png), travel runs upward. Each view covers 9 × 3.75 m. Trace the two seams past the gold ticks at the sides, then check both verges for a step or a change in paint. These are the first occurrences of the six different joins. The 0 m pair repeats at 80, 112, 144 and 176 m. The 96 m pair repeats at 128 and 160 m.

In the Outliner, select a section by its starting distance. Each is one mesh with `Start`, `End` and `Trail` vertex groups. The origin is the center of the near edge. The next piece starts at local (0, −16, 0). In a working copy, use Alt+D, Y, −16, Enter to repeat a section into an empty space. Linked duplicates share mesh edits. The five shapes can meet in any order on the ground. Scenery placement and gameplay patterns have separate checks in later milestones.

The trail stays level at Z = 0 between X = −3 and +3 m. From screen left to right, the lane centers are +2, 0 and −2 m. The banks share the edge vertices with the trail and start to rise just outside it. The banks reach X = ±10 m. The two long slopes continue to ±48 m, with a distant ridge from 192 to 224 m beyond the section run. These three background meshes stay in place when a section moves.

[See the hills with the trees and arches hidden](../../Art/Review/Grove/2B/Hills.png). The landscape, plan and join views use the same meshes and paint as the portraits. They keep the morning sun and sky and hide the local lights to make the surface easier to read.

### Ground surface

Pebbles, ruts and grit are shading on a flat trail, so they cannot affect Ottie's feet or the gameplay.

| Part | How it is made |
| --- | --- |
| Soil | The [paint script](../../Art/Tools/grove_paint.py) paints `Honey earth`, 6 × 16 m at 1536 × 4096. It holds the pale packed lanes, dust, 620 pebbles and damp edges. |
| Relief | `Trail relief` stores the matching heights, moss cover and stones. The ruts read 2.4 cm deep and wander by up to 1.6 cm around X = ±1 m. |
| Fine grain | `Soil grain` repeats every 2 m and `Moss pile` every 1.33 m, both at 1024 × 1024. They multiply the paint around middle gray. |
| Moss banks | Round pads up to 27 cm high, lime on top and blue-green in the creases. Tufts soften from 9 to 40 m away so their repeat does not show. |
| Border | Soil gives way to moss along an uneven line 2.71 to 3 m from the center. |
| Verge | Grass and small stones in `02 \| Verge`, one mesh per section type. Hide or replace it without touching the ground. |

Din asked for Codex to make any generated textures. The [soil](../../Art/Textures/Grove/Soil.png) and [moss](../../Art/Textures/Grove/Moss.png) swatches came from its imagegen tool with [these prompts](../../Art/Textures/Grove/prompts.md). Codex also declined a pebble sheet at its own approval gate, so the pebbles are painted in code.

The soil used to glow at 0.29, which hid its shading. It is now 0.10. The `Ground wash` color attribute still carries the larger patches of lime and jade.

### Verification for 2B

The [scene check](../../Art/Tools/check_grove.py) runs the [ground checks](../../Art/Tools/check_grove_ground.py) before repeating the camera and visibility tests. Blender 5.2.2 LTS reopened the scene from a separate folder with only [Ottie.blend](../../Art/Characters/Ottie.blend) as an external asset. All 23 linked character maps and both new local maps resolved.

- All 12 placed joins and 25 ordered combinations of the five ground meshes matched at every vertex across each end, including positions, normals, colors and UVs modulo the repeat. Both long edges meet the hills, and all three surfaces meet the skyline at 192 m.
- All 4,096 rows of the soil paint are darker in both ruts than the soil 13 to 21 cm to either side. The trail mesh is flat with no holes or duplicate faces.
- No moss is painted within 2.71 m of the center. The nearest grass blade is 2.72 m out and the tallest stands 24 cm above the ground below it. The outer lane centers are at 2 m.
- The 31 stem bases sit in the banks, at least 18 cm below the surface. The 19 landmarks still clear each other and the six vaults. All 38,961 sightline rays passed from the three lanes with the grass in place.
- All 123 objects outside the ground collections have the same transforms, shapes, materials and lights as before the revision.
- The [media check](../../Art/Tools/review_grove_ground.py) found both ruts on every row of the 12 rendered joins and no line across any join. Each join matched its own place on the plan better than a shift of 25 cm or any different pair.
- At 324 × 576 both ruts were darker on every sampled row from 2 to 12 m ahead of Ottie in all seven portraits. The smallest difference was 11.68 out of 255, in the glade.
- The 720 × 1280 H.264 pass has 480 frames in order at 60 fps, and its five stops match the portraits. Both ruts were darker on every sampled row in every frame. The smallest difference was 8.17 out of 255 at frame 229, compared with 12.67 before the revision.

**Changed checks.** The earlier join test compared colors between two render scales and allowed 2 out of 255. Real relief shades more softly in the smaller render, by about 11, so the test now compares pattern and position. The scene check gained limits for the grass, moss cover, rut depth, glow and texture repeats.

**Ottie.** All 2B media shows the [film character](ottie-film.md). The saved 2A stills and movie still show the Storybook model.

**Limits.** The pebble and rut layout repeats every 16 m. Scenery and lighting still use the 2A blockout, including its smooth, rounded shadows. Ottie stands in his neutral pose. Each section has up to 26,305 triangles of grass and stones on top of 28,160 for the ground. These are Blender renders. The materials have not run on an iPhone, so their cost, obstacle recognition and lane changes still need device tests.

### Reopen and reproduce 2B

The working scene has moved on to [2C](#phase-2c--forest-asset-library). For the renders below, use the 2B file from its [rebuild steps](#reopen-and-reproduce-2c) as `G`.

From the project root, run the [grove input checks](../PHASES.md#grove-checks) and then check the saved scene and review. The checks use Blender 5.2.2 LTS, FFmpeg and ffprobe. They work without the temporary render files.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
G=Art/World/Grove.blend
"$B" --factory-startup -b "$G" --python-exit-code 1 -P Art/Tools/check_grove.py
"$B" --factory-startup -b --python-exit-code 1 -P Art/Tools/review_grove_ground.py -- check
```

For a clean rebuild, [restore the approved 2A file](#reopen-and-reproduce-2a) in scratch space first. The [ground builder](../../Art/Tools/build_grove_ground.py) reads that file and saves a separate draft. Continue manual edits in the working scene.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
"$B" --factory-startup -b .work/grove-2b/base/World/Grove.blend --python-exit-code 1 -P Art/Tools/build_grove_ground.py
"$B" --factory-startup -b .work/grove-2b/Grove.blend --python-exit-code 1 -P Art/Tools/check_grove.py
```

To regenerate the [stills](../../Art/Review/Grove/2B/), run the [renderer](../../Art/Tools/render_grove_ground.py) in a fresh session for each pass. It takes the isolated landscape views at 32 samples and the seven portraits at 48 samples. The [review script](../../Art/Tools/review_grove_ground.py) writes to `.work/grove-2b/review/` and leaves the saved review untouched.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
G=Art/World/Grove.blend
"$B" --factory-startup -b "$G" --python-exit-code 1 -P Art/Tools/render_grove_ground.py -- terrain
"$B" --factory-startup -b "$G" --python-exit-code 1 -P Art/Tools/render_grove_ground.py -- portraits
"$B" --factory-startup -b --python-exit-code 1 -P Art/Tools/review_grove_ground.py -- stills
```

For the camera pass, keep the seven raw portraits from the previous step. The [travel renderer](../../Art/Tools/render_grove.py) uses the saved camera at 720 × 1280 with 24 samples per frame. To resume, append `--frames FIRST 480` to the render command, replacing `FIRST` with the first missing frame in `.work/grove-2b/travel/`. The second command requires all 480 images. It encodes the movie, checks the timing and compares each frame with its source.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
G=Art/World/Grove.blend
"$B" --factory-startup -b "$G" --python-exit-code 1 -P Art/Tools/render_grove.py -- travel
"$B" --factory-startup -b --python-exit-code 1 -P Art/Tools/review_grove_ground.py -- travel
```

## Phase 2A | Blockout and camera

**Din approved the camera and layout on 21 December 2026.** This 3D prototype establishes the framing, lane spacing and route through the grove. The [five approved illustrations](#approved-blender-references) remain the visual target. The flat ground, simple scenery and broad lighting are temporary.

![Ottie on the same trail at the glade, approach, first arch, cathedral and exit](../../Art/Review/Grove/2A/Trail.png)

[Watch the eight-second blockout pass](../../Art/Review/Grove/2A/Travel.mp4) or [restore the approved 2A file](#reopen-and-reproduce-2a) and press Space. One chase camera and the [neutral Ottie collection](phase-1.md#measurements-for-the-grove) travel 64 m along −Y at 8 m/s. The saved viewport uses solid colors for scrubbing. Press F12 for the Cycles light and shade.

[Compare the five approved views above their Blender counterparts](../../Art/Review/Grove/2A/Comparison.png). Ottie holds his standing pose for scale while the references show a running stride. In the blockout, the wider opening through the roots reveals the next clearing earlier. Look for the red cap beyond the last arch while the bells still frame the trail.

Compare [Phase 2B](#phase-2b--ground-and-landscape) with the entrance from 2 to 3.5 seconds, the tunnel at 5 seconds and [all three lanes at the exit](#camera-and-sightlines) in this study.

### Five stops

The Timeline markers give Ottie's distance from the start. If the labels are hidden, drag the Timeline's top edge upward or switch to the Animation workspace. Enter a frame number to jump to a view. The camera stays 5.30 m behind his origin, starting at Y = +5.30 m.

| Center portrait | Lane comparison | Distance | Time | Frame | Camera Y | What to look for |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| [Strawberry Glade](../../Art/Review/Grove/2A/Glade.png) | [Glade lanes](../../Art/Review/Grove/2A/Glade-lanes.png) | 0 m | 0 s | 1 | +5.30 m | The large cap on the left sets the scale. |
| [Approach](../../Art/Review/Grove/2A/Approach.png) | [Approach lanes](../../Art/Review/Grove/2A/Approach-lanes.png) | 16 m | 2 s | 121 | −10.70 m | The first blue bells and fern appear on the left, opposite the last red pair. |
| [First arch](../../Art/Review/Grove/2A/First-arch.png) | [Arch lanes](../../Art/Review/Grove/2A/First-arch-lanes.png) | 28 m | 3.5 s | 211 | −22.70 m | The same curl and caps reach opposite edges as the roof crosses overhead. |
| [Root Cathedral](../../Art/Review/Grove/2A/Cathedral.png) | [Cathedral lanes](../../Art/Review/Grove/2A/Cathedral-lanes.png) | 40 m | 5 s | 301 | −34.70 m | Overlapping roots frame a patch of daylight beyond the shade. |
| [Daylight](../../Art/Review/Grove/2A/Daylight.png) | [Exit lanes](../../Art/Review/Grove/2A/Daylight-lanes.png) | 58 m | 7.25 s | 436 | −52.70 m | Blue bells remain on the right as the next red cap and open sky appear. |

The last six meters carry the view out of the tunnel. At 60 fps, frames 1 through 480 fill eight seconds. Frame 480 starts at 63.867 m. The end key at 481 reaches exactly 64 m. Trees and banks continue past the last marker, and the trail extends to 185 m.

### Camera and sightlines

The approved camera uses **62.5% lateral follow**. A fixed camera at X = 0 crops most of Ottie when he moves two meters to either side. Moving the camera 1.25 m keeps his tail in the frame and leaves the vanishing point steady. There is no yaw or change of lens.

![The three saved lane positions at the exit sit between the two fixed-camera comparisons](../../Art/Review/Grove/2A/Daylight-lanes.png)

Read the middle three views from left to right to see the saved camera in each lane. The two outer views hold the camera at X = 0 for comparison. Count the three striped posts against the bright trail. At 8 m/s, it takes 1.5 seconds to cover the 12 m to their current positions.

| Setting | Saved value |
| --- | --- |
| Camera | Perspective, 30 mm lens, 36 mm vertical sensor, 5.5° down, 2.89 m above the path |
| Portrait | 1080 × 1920 (9:16), square pixels, vertical field of view 61.93° |
| Trail | 6 m wide at Z = 0. Screen left is X = +2 m, center 0 and right −2 m. |
| Scale | One Blender unit per meter. Neutral Ottie stands 1.195 m tall including the coat. |
| Framing | Silhouette 20.29% of picture height. The rearmost sole reaches 86.23% down. |
| Markers | 0.40 m across and 0.90 m tall. Their centers stay 12 m ahead of Ottie, one per lane. |

To try the comparison, enable the eye and camera beside `12 m | Sight markers` in the Outliner. Expand `01 | Chase` and `Travel | 8 m per second`. Select `Ottie | Lane` and set Location X to 2 or −2 m. Set the influence of the `Side follow` constraint on `Chase` to zero to see the fixed view. Reopen without saving to return to center with the markers hidden.

### Verification for 2A

The [scene check](../../Art/Tools/check_grove.py) reopened the file with only `//../Characters/Ottie.blend` linked. All 23 packed maps resolved. The 74 meshes and 36 hair objects belong to the static collection. Studio and the rig are excluded. Both soles touch Z = 0.

- The checker projected 1,792,804 mesh vertices and hair control points. Using a larger box that also covers strand thickness and interpolation, the smallest frame margin was 7.92% on the left. The smallest vertical gap from that box to the markers was 10.57% of picture height.
- The camera, Ottie and markers held their relative transforms at all 481 frame positions in each lane. No scenery triangle entered the 6 m wide, 3 m high space from the starting camera through the far edges of the final markers. The lowest overhead triangle bound there was 3.435 m.
- Six bell groups, six curled ferns and seven red caps clear all six root vaults and one another.
- From every lane, nine rays per marker hit the intended post first at each of the 481 frame positions. All 38,961 passed, including the 81 at the Daylight stop. These checks use temporary posts. Identifying a log, trunk or low branch belongs to [2E](../PHASES.md#phase-2e).
- The [media check](../../Art/Tools/review_grove.py) sampled the dark base and bright stripe on each of the 75 visible posts across 25 views reduced to 324 × 576. The smallest difference between the two patches was 143.60 on a 0 to 255 luma scale. I also checked the exit in grayscale. The lane seams fade into the distance, but all three posts remain distinct.
- The 720 × 1280 H.264 pass has 480 distinct frames at 60 fps. Every timestamp matched and every decoded frame was closer to its own render than to either adjacent render. At 108 × 192, the largest root mean square luma difference was 0.8008 out of 255. The five matching movie frames differed from the higher-resolution portraits by at most 1.3834 on the same scale.

**Limits.** The two narrow bands at X = ±1 m are temporary lane guides on one flat strip. The banks, crowns, mushrooms and interlocking roots are simple volumes. The lighting includes two soft fills on Ottie. Ground joins, worn seams, prop detail and final lighting remain open. The static tail overlaps part of one heel. The movie stays in the center lane. The outside views test lateral position only. Dodge timing, jumps and camera damping still need a gameplay test.

### Reopen and reproduce 2A

Run the [grove checks](../PHASES.md#grove-checks) first, including the [neutral source check](phase-1.md#verification). Restore 2A alongside the current working scene in ignored scratch space. The relative link needs its sibling `Characters` directory. Run from the project root with Blender 5.2.2 LTS, `ffmpeg` and `ffprobe` available. The media check uses Blender's bundled Python modules.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
BASE=.work/grove-2b/base
mkdir -p "$BASE/World"
test -d "$BASE/Characters" || ln -s "$PWD/Art/Characters" "$BASE/Characters"
G="$BASE/World/Grove.blend"
git show 87d520d:Art/World/Grove.blend | git lfs smudge > "$G"
"$B" --factory-startup -b "$G" --python-exit-code 1 -P Art/Tools/check_grove.py
"$B" --factory-startup -b --python-exit-code 1 -P Art/Tools/review_grove.py -- check
```

For an optional clean rebuild, the [builder](../../Art/Tools/build_grove.py) writes only `.work/grove-2a/Grove.blend`. The saved scene also has a taller Timeline. To match it on a rebuild, drag the Timeline's top edge up by about its original height. Continue future work from `Art/World/Grove.blend` to retain edits.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
"$B" --factory-startup -b --python-exit-code 1 -P Art/Tools/build_grove.py
"$B" --factory-startup -b .work/grove-2a/Grove.blend --python-exit-code 1 -P Art/Tools/check_grove.py
```

To regenerate the media, open the saved scene for each [render pass](../../Art/Tools/render_grove.py). The five clean portraits use 1080 × 1920 at 48 samples. The 25 marked views use 540 × 960 at 24 samples. The center-lane pass uses 720 × 1280 at 24 samples with one render per frame. The [review script](../../Art/Tools/review_grove.py) writes to `.work/grove-2a/review/`, leaving the [saved review](../../Art/Review/Grove/2A/) alone.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
G=.work/grove-2b/base/World/Grove.blend
"$B" --factory-startup -b "$G" --python-exit-code 1 -P Art/Tools/render_grove.py -- portraits
"$B" --factory-startup -b "$G" --python-exit-code 1 -P Art/Tools/render_grove.py -- lanes
"$B" --factory-startup -b --python-exit-code 1 -P Art/Tools/review_grove.py -- stills
"$B" --factory-startup -b "$G" --python-exit-code 1 -P Art/Tools/render_grove.py -- travel
"$B" --factory-startup -b --python-exit-code 1 -P Art/Tools/review_grove.py -- travel
```

Append `--frames 211 480` to the travel **render** command to resume at frame 211, replacing 211 with the first missing frame. The travel **review** command needs all 480 renders and the five clean portraits. It compares the decoded movie with those inputs.

## Approved Blender references

Din approved these five images on 21 December 2026. Follow them in trail order when building the grove. Keep the honey trail continuous as the canopy closes overhead and opens again.

| Trail section | Approved reference |
| --- | --- |
| Open glade | [01 Strawberry Glade](../../Art/Concept/Grove/01-strawberry-glade.png) |
| Tunnel entrance | [04 The approach](../../Art/Concept/Grove/04-approach.png) |
| First steps into shade | [05 Under the first arch](../../Art/Concept/Grove/05-first-arch.png) |
| Tunnel interior | [02 The Root Cathedral](../../Art/Concept/Grove/02-root-cathedral.png) |
| Return to the glade | [06 Back into daylight](../../Art/Concept/Grove/06-daylight.png) |

Cloudtop Crossing remains an unused concept. The six [Blender milestones](../PHASES.md#phase-2) start with [2A, blockout and camera](../PHASES.md#phase-2a). Track Din's approval of each milestone [separately from the reference images](../TASKS.md).

## Trail transitions

| [The approach](../../Art/Concept/Grove/04-approach.png) | [Under the first arch](../../Art/Concept/Grove/05-first-arch.png) | [Back into daylight](../../Art/Concept/Grove/06-daylight.png) |
| --- | --- | --- |
| ![Blue bells on the left and red caps on the right frame the entrance](../../Art/Concept/Grove/04-approach.png) | ![The same bells and last red cap pass the camera beneath the roots](../../Art/Concept/Grove/05-first-arch.png) | ![The last root frames red mushrooms and open sky beyond the shade](../../Art/Concept/Grove/06-daylight.png) |
| Blue bells and a curled fern appear in the shade while Ottie is still in sunlight. | The fern moves to the left edge. A sliver of red cap remains on the right. Light ahead shows where the tunnel leads. | The next clearing comes into view before Ottie leaves the shade. Blue bells still line the right bank. |

At phone width, follow the two lane seams through the patches of sunlight. Both remain visible near Ottie. They fade in the brightest part of the exit. Check that stretch from all three lanes with temporary markers in [2A](../PHASES.md#phase-2a), then with the actual obstacles in [2E](../PHASES.md#phase-2e) and the assembled scene in [2F](../PHASES.md#phase-2f).

These [transition studies](../../Art/Concept/Grove/prompts.md#transition-prompts) use the previous view as a reference. The camera and Ottie's size vary a little. Use [his measured size](phase-1.md#measurements-for-the-grove) for layout.

## Original directions

The [initial concepts](../../Art/Concept/Grove/prompts.md) use [Ottie's running pose](../../Art/Review/Ottie/Run-chase.png) for comparison.

| [1. Strawberry Glade](../../Art/Concept/Grove/01-strawberry-glade.png) | [2. The Root Cathedral](../../Art/Concept/Grove/02-root-cathedral.png) | [3. Cloudtop Crossing](../../Art/Concept/Grove/03-cloudtop-crossing.png) |
| --- | --- | --- |
| ![Ottie passes giant red mushrooms on a sunny trail](../../Art/Concept/Grove/01-strawberry-glade.png) | ![Mossy roots arch over the path to a bright clearing](../../Art/Concept/Grove/02-root-cathedral.png) | ![Ottie runs along a high root above the treetops](../../Art/Concept/Grove/03-cloudtop-crossing.png) |
| The pale ground gives Ottie's tail and raised heel the clearest outline. Spotted caps make the grove feel enormous. | Each arch frames the next. The cool shade sets off the trail. The blue caps look more like flowers than mushrooms. | A single tree fills the skyline. The high trail takes the biggest step away from the [forest brief](../PLAN.md#grove). Its orange soil is close to Ottie's coat color. |
