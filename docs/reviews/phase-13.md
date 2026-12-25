# Phase 13 | Yarn ball and belly slide

**Ready for Din to look at. Phase 13 is not accepted yet.** Two more things lie on the trail now. A ball of yarn takes the next hit for Ottie and gives Luna something to play with. A dewdrop sends him sliding on his belly, faster than he runs, and nothing can hurt him until he is up again. Nothing has run on the iPhone.

[**Watch the film, with sound**](../../Art/Review/Powerups/Yarn-and-slide.mp4). It takes 45 seconds and has seven parts:

| From | What happens | Light |
| --- | --- | --- |
| 0:00 | He gets the yarn while Luna is right behind him, and hits a trunk | Sun, then roots |
| 0:06 | The yarn at about 10 m/s, with Luna far behind | Roots, then sun |
| 0:11 | The yarn at almost 12 m/s. A second hit at the end brings Luna close | Sun, then roots |
| 0:16 | A slide with logs and a branch flying aside | Sun, then roots |
| 0:23 | A slide with the yarn beside him and boulders around him | Roots, then sun |
| 0:31 | The same later in a run, at 12 to 15 m/s | Sun, then roots |
| 0:38 | A slide into the blunt end of a big log and over the top | Sun, then roots |

The mistakes are made on purpose by the pilot, and the best distance on the sign is made up. An [earlier film](../../Art/Review/Powerups/Plain-shapes.mp4) shows the same rules with plain shapes.

![The approved slide beside the game, in the open and under roots, straight and in a lane change](../../Art/Review/Powerups/Slide-and-picture.jpg)

The [approved slide](../../Art/Concept/Powerups/08-game-slide.png) and four moments of the game. Four things still differ, and all four are open for Din:

- His arms go out to the sides instead of up beside his head.
- The white glitter on the water is wavier.
- The splash has fewer and plainer drops.
- No leaves or drops fly off a log he knocks aside.

![The approved yarn picture beside three moments of the game, and the yarn and the dewdrop beside their pictures](../../Art/Review/Powerups/Yarn-and-picture.jpg)

The [approved yarn moment](../../Art/Concept/Powerups/06-game-yarn.png), then Luna with the ball in the game. In the picture she has stopped. In the game she runs along and bats it, because at this speed she would be out of view at once. Below are the [yarn](../../Art/Concept/Powerups/02-yarn-ball.png) and the [dewdrop](../../Art/Concept/Powerups/04-dewdrop.png) on the trail.

The dive and the way up are in [ten moments](../../Art/Review/Powerups/Dive-and-get-up.jpg).

## How it works

| What | How |
| --- | --- |
| Getting the yarn | He carries it on his back, small, until he needs it. When he ducks or slides it is beside his hip. He can only carry one. A second stays where it is |
| The next hit | He stumbles and flashes as always, but the ball goes to Luna. The hit does not count toward the tag. If she was close, she is not after him any more |
| Luna and the ball | She comes up beside him, bats the ball for about 1.5 seconds and then drops back |
| Getting the dewdrop | He dives forward and slides at 1.25 times his speed, for at least 4 seconds |
| In the slide | He can change lanes. Jumping and ducking wait until he is up. Logs, trunks, branches and boulders in his lane fly aside. A blunt end lifts him onto the big log, and its side sends him back to his lane |
| The end | Only just after a row, never on or beside a big log. He is back at his usual speed 1.5 seconds before the next row, so it comes at the pace he knows |
| How the end shows | The water gets thinner, the splash smaller and the sound softer |
| Berries in a slide | All in his own lane come to him, at any height. Those in other lanes stay |
| With each other | He keeps the yarn through a slide, floating beside him. Fireflies go on for their full 8 seconds |
| Where they lie | Where the jars of Phase 12 lay. The first three are a jar, a yarn and a dewdrop, and the dewdrop can come later if its place does not suit a slide. After that they are mixed, each about as often |
| Sound and vibration | [Seven new sounds](sound.md#sound-and-vibration) and one light tap for each powerup. Knocking something aside is heard but not felt, so it is never taken for a hit |

This is **rules 14**. Runs saved under rules 8 to 13 play as before.

## Try it

In Unity, open `Assets/Scenes/Run.unity` and press Play.

| Do this | Expect | Why it matters |
| --- | --- | --- |
| Run over a pink ball | It hangs on his back | You should see at any moment that he has it |
| Run into something | The ball flies to Luna, she plays and drops back | It should be clear that the yarn saved him |
| Do the same with Luna close | No tag, and her ears leave the sign | This is when the yarn is worth the most |
| Run over a blue drop and do nothing | He slides through everything in his lane | It should feel strong and safe |
| Change lanes in the slide | He and the water swing over | He has to be easy to steer |
| Wait for the end | The water thins, he gets up, then the next row comes | Nobody should be caught out by it |
| Pause in the slide | He, the water, the drops and the sound all stop | |

How long and how fast he slides is in `Assets/Settings/RunSettings` as **Belly Time**, **Belly Faster** and **Belly Most**. How long Luna plays is `Plays` in [LunaView.cs](../../Game/Assets/Scripts/Game/LunaView.cs). A change to the first three moves what lies on the trail, so the tests need new numbers then.

## Finish checks

| Check | Result |
| --- | --- |
| The yarn keeps its rules on 100 long runs | Yes. On 100 full runs and 74 more that ended in a tag, the ball took 464 hits from every kind of obstacle, 104 of them with Luna close. None of those 104 was on a ramp. None of the 464 counted toward a tag |
| The slide keeps its rules on 100 long trails | Yes. 99,686 slides on 100 trails, begun while running, jumping, falling, climbing, changing lanes and just after a hit. He was never hit in one |
| No slide ends in a hit he could not avoid | Yes. Every one of those slides ends with a way past the next row, and at least 0.78 seconds until he can touch it. Another check tried 565,966 lanes and moves at the 7,563 rows where a slide may end, from 8 to 13 m/s, and found no bad one. It does find them when a slide ends 0.05 seconds late |
| The slides a player gets | 198 real dewdrops gave slides of 4.00 to 5.85 seconds, and the next powerup is at least 19 seconds away |
| The poses join cleanly | Yes. No joint changes its speed by more than 154 mm from one frame to the next when he dives, slides and gets up. The limit is 200 mm |
| His other movements are unchanged | Yes. Every old frame of Ottie and Luna is the same, byte for byte |
| Older saved runs end the same | Yes, all under rules 8 to 13 |
| Replays with powerups | Three new saved runs, seeds 46, 204 and 405, end the same at any frame rate |
| Nothing stays after a tag | Yes, also when the tag comes 1.8 seconds after the ball was used |
| Berries and powerups do not hide an obstacle | Better than in Phase 12. In the better of two views every obstacle shows at least 73%, up from 56%. See [below](#what-pickups-cover) |
| Cost of a frame | Up to three more draws in a slide: the water, the drops and the ball. The water covers at most 2.2% of the screen and the drops 0.9%. Nothing covers the whole screen |
| Garbage | 2,743 bytes a frame with pickups and 2,653 without, measured in Unity on this Mac |
| [Unity checks](../PHASES.md#unity-checks) | The coordinating session ran both full sets. PlayMode on `37236e6`, the last change to the game: 354 of 354 pass, and the 8 that only run when asked for pass too. The 14 recordings were left out, because they save pictures and test nothing. Before that all 346 passed on `ce28f52` and all 351 on `ef36e69`. EditMode on `ce28f52`: 326 of 327 pass, and the one that fails is `ShaderListTests`. The rules, their tests and the settings have not changed since |
| Shaders | **One is new, `Ottie Run/Grove Water`, and `Ottie Run/Grove Pickup` has changed.** Neither is in the list from the iPhone. `ShaderListTests` fails and names Grove Glint, Grove Pickup and Grove Water. That is left red on purpose until the list is recorded |
| iPhone timings within Phase 12 | **Not done.** See [below](#on-the-iphone) |
| Din can say what each pickup does after seeing it once | **Only Din can say** |

### What pickups cover

The same six whole runs and the same test as in [Phase 12](phase-12.md#what-berries-cover), 10,510 views of 5,255 obstacles. The limits are tighter now, so it cannot get worse again without a test failing.

| | Phase 12 | Now | Limit before | Limit now |
| --- | --- | --- | --- | --- |
| Least in the better view of an obstacle | 56% | 73% | 50% | 65% |
| Obstacles with less than 75% in their better view | 6 | 2 | 12 | 5 |
| Views with less than 75% | 99 | 61 | 130 | 80 |
| Views with less than 50% | 3 | 1 | 5 | 3 |
| Least in a single view | 33% | 49% | 25% | 40% |

The likely reason is that yarn and dewdrops bring no swarm of flying berries, and before this phase every powerup was a jar. He slides for only about 4% of the time in these runs, so a test of its own measures how much the water covers.

## What the reviews found

The coordinating session read the rules, and independent reviewers read the rules, the drawing, the sound and the tests. Nobody found a fault in the rules. Everything they did find is fixed, and the tests that were missing exist now:

- **The ball blinked out for a tenth of a second** at the hit, at almost every save where Luna was far behind. The film with Luna close did not show it.
- **At the blunt end of a big log** the water, the splash and the ball ran on ahead while he was held up. They wait with him now.
- **Beside a big log** the ball jumped up a meter. It stays at his height.
- **Luna jumped into big logs and ran through trunks** while she played with the ball. The first fix only looked at the ball. In about one play in twenty she still went through a trunk, when he had crossed to the other side of the trail since the hit. She now stays on his path when anything stands between it and her place.
- **The ball went through his head** on its way to his back and looked like a cap. It swings around his side now.
- **His tail came through the ball** when he ducked under a branch. It slips beside his hip there, as in the belly slide.
- **The ball jumped when he ducked.** A hit in a duck threw it from his back while it was at his hip, half a meter in one frame, and a ball he took in a duck appeared at his hip at once. The pilot never ducks there, but a player does. It comes to his hip and leaves from there now, and a test ducks by hand to check it.
- **The tune got quiet after the yarn** as if a flourish was coming, and he scratched at bark while sliding up a log.
- **The slide did not look like its picture.** He sat up with his tail over his back, the water was wide and milky, and the drops were angular. All three were built again.
- **Tests that could not fail.** Seven ways to break the drawing and the sound went unnoticed. A later review found three fixes without a test of their own: the tune after the yarn, the scratching on bark and the trunk. All of these were then broken on purpose, one after the other or together, and a test fails for each now. The same was done with 13 faults in the rules.
- **The film had the wrong sound.** The sound of its first part ran under all seven. It is joined again, and each part was compared with its own recording.

### Known and left as it is

- **A hop into the slide.** If he takes a dewdrop in the middle of a duck, he hops up about 30 cm before he lies down. It takes about five frames and a badly timed duck.
- **Water across a gap.** When he changes lanes between two big logs in a slide, the water spans the gap like a ribbon for about 0.3 seconds.

## For Din to judge

Each has a value in the game now, which is what I recommend.

1. **What does each pickup do?** Watch the film once and say it in your own words, before reading the table above. This is a finish check that no test can answer.
2. **The ball on his back.** Small and pink. No approved picture shows how he carries it.
3. **Luna and the yarn.** She runs along and bats it for 1.5 seconds. In the picture she stops.
4. **The speed of the slide.** 1.25 times. More looks wilder and leaves less time to steer.
5. **The end of the slide.** Thinner water, a smaller splash and a softer sound. There is no sign or timer.
6. **Berries in a slide.** All in his lane come to him. Otherwise he would miss every arc, because he cannot jump.
7. **The first three powerups** are a jar, a yarn and a dewdrop, so each is met alone once.
8. **Where a dewdrop may lie.** Never where the slide would take over 6 seconds, or take the first boulder or the first big log away from a new player.
9. **Luna close when a slide begins.** Her 6 seconds go on, so a slide often shakes her off.
10. **How close is the slide to its picture?** There are [four differences](../../Art/Review/Powerups/Slide-and-picture.jpg): his arms, the glitter, the splash and the missing leaves. I would leave all four until you have seen it in motion. Then the arms first, because they need no more from the graphics chip. More drops and leaves do.
11. **The sounds.** Seven new ones, made without Codex by a [script](../../Art/Tools/build_pickup_sounds.py). The dewdrop and the running water are notes and noise only, and the others mix those with clips you know. Nobody has listened to them, only measured them.
12. **No vibration** when he knocks something aside. One thud would feel like a hit.

## On the iPhone

Nothing here ran on the phone. One round covers Phases 12 and 13. The first three steps replace the first three in [Phase 12](phase-12.md#on-the-iphone). They use the test app beside the game, with Low Power Mode off.

| Step | Minutes with the phone |
| --- | --- |
| **Shader list.** Record it once on [seed 1297](#the-shader-list) for both phases. Building takes about 10 more on the Mac. `ShaderListTests` should pass with the new list | 5 |
| **Three fresh installs** with the new list and the whole first run on [seed 1347](#three-fresh-installs). Look for a late frame at the first jar, the first yarn, Luna with the ball and the first slide | 12 |
| **Ten minutes** on [seed 3](#ten-minutes-with-slides), which has seven slides. Compare with the [table of Phase 11](phase-11.md#on-the-iphone) | 11 |
| Install the game over the last build. The best distance and the best berry count are still there | 3 |
| Din plays until each powerup came at least twice, with sound and vibration on | 10 to 15 |

That is about 45 minutes. The runs below were worked out with the game's own rules on the Mac. Both short runs come out the same at 30, 60 and 120 frames a second and with uneven frames. None of the three has run on the phone.

### The shader list

The recording check that is in the game can do all of it in one run, so no code has to change. Use a build from `OttieRun.IosBuild.Recorder` and these settings:

```sh
xcrun devicectl device process launch --console --terminate-existing --environment-variables '{"OTTIE_PILOT":"130","OTTIE_SEED":"1297","OTTIE_WAIT":"8","OTTIE_TRIPS":"4 12 20 26 35 43 53 54 55 56","OTTIE_STATES":"1"}' --device "$PHONE" com.dind.ottierun.fresh
```

The run ends by itself with a tag. With loading, the opening and the result sign it takes about two minutes. Do not stop it early, because the list is only saved at the end.

| Second of the run | What it shows |
| --- | --- |
| 27 to 35 | The jar and its fireflies |
| 43 | He runs on top of a big log |
| 55 | The yarn, then the ball on his back |
| 71 | The yarn takes a hit, and Luna plays with it |
| 85 to 90 | A slide with its water. A branch and a log fly aside |
| 101 | The tag, at 976 m |

He also runs into a trunk, a log, a branch, a boulder, a ramp and the blunt end of a big log. `PILOT DONE` should say 976 m and 8 hits. If it says anything else, the run was a different one and the list may lack something.

Copy `iPhone.graphicsstate` from the phone into `Game/Assets/Settings`, [as in Phase 6](phase-6.md#rebuild-it).

### Three fresh installs

They play another seed than the list was recorded on. So a shader that the list lacks can show up as a late frame. This run has all the same things in it and ends in a tag after 103 seconds, at 994 m. Each install takes about two and a half minutes to play.

```sh
'{"OTTIE_FIRST":"1","OTTIE_SEED":"1347","OTTIE_TRIPS":"3 9 18 27 37 44 56 57 58 59"}'
```

The jar comes at 27 seconds, the yarn at 54, the hit it takes at 56 and the slide at 89 to 93.

### Ten minutes with slides

Seed 4 of the earlier phases has only four slides now, and none in the last three minutes, when the game is fastest. Seed 3 has seven, 33 seconds in all, with a mistake on every eighth row:

```sh
trips=$(seq -s ' ' 4 8 399 | sed 's/ $//')
"{\"OTTIE_PILOT\":\"600\",\"OTTIE_SEED\":\"3\",\"OTTIE_WAIT\":\"5\",\"OTTIE_TRIPS\":\"$trips\"}"
```

It should last the whole time, with 7,249 m and 47 hits. The slides begin after 89, 147, 205, 295, 452, 506 and 592 seconds.

The check gives one line a minute and does not time the slides on their own. But minutes 1, 6 and 7 have no slide, and each of the others has 4 to 5.5 seconds of one. That is more than 5% of the minute. So if slides cost more, it shows in the time that 95% of frames stay under, and in the longest frame. Compare minutes 8 to 10 with 6 and 7, not with minute 1, because the pace also rises.

The graphics chip took up to 16.32 of 16.67 ms in Phase 11, and Phase 12 has not been measured yet. If it gets too tight, the drops go first (`Wing` in [SlideWater.cs](../../Game/Assets/Scripts/Game/SlideWater.cs)) and then the length of the water (`Behind`).

## Reproduce

Run the [Unity checks](../PHASES.md#unity-checks) first. Most numbers here are printed by `PowerupTests`, `BellyTests`, `PowerupViewTests` and `PickupViewTests`.

The new movements are made in Blender from code. The character files are only read, and only the movements are written:

```sh
blender=/Applications/Blender.app/Contents/MacOS/Blender
"$blender" --factory-startup -b Art/Characters/Ottie-Film-Animation.blend --python-exit-code 1 -P Art/Tools/export_ottie_game.py -- motion
"$blender" --factory-startup -b --python-exit-code 1 -P Art/Tools/export_pickups_game.py
uv run Art/Tools/build_pickup_sounds.py
```

[luna_yarn.py](../../Art/Tools/luna_yarn.py) makes Luna's movement. This writes it into the game:

```sh
"$blender" --factory-startup -b Art/Characters/Luna.blend --python-exit-code 1 -P Art/Tools/export_luna_game.py -- motion
```

Open the project once after that, so Unity takes in the new files. After new sounds choose **Ottie Run > Rebuild Sound Book**.

The film. Each part is one run of this, with the values from the table:

```sh
editor="/Applications/Unity/Hub/Editor/6000.7.1f1/Unity.app/Contents/MacOS/Unity"
mkdir -p .work/yarn
OTTIE_SOUND=1 OTTIE_STEP=2 OTTIE_SEED=204 OTTIE_FROM=53.5 OTTIE_TO=59.5 OTTIE_WRONG=26,28,45,46,47,83,140,141,170,171 OTTIE_OUT="$PWD/.work/yarn" "$editor" -batchmode -buildTarget iOS -projectPath "$PWD/Game" -runTests -testPlatform PlayMode -testFilter OttieRun.Tests.Recording.Save_a_stretch -logFile .work/yarn.log
uv run Art/Tools/sound_film.py .work/yarn .work/yarn.mp4
```

| Part | Seed | From | To | Wrong rows |
| --- | --- | --- | --- | --- |
| 1 | 204 | 53.5 | 59.5 | 26,28,45,46,47,83,140,141,170,171 |
| 2 | 405 | 59 | 64 | 30,46,47,102,141,142,224,300,301,302,303 |
| 3 | 381 | 197.5 | 203 | 120,121,122 |
| 4 | 46 | 83 | 90 | 29,46,47,54,55 |
| 5 | 204 | 81.5 | 89.3 | -1 |
| 6 | 405 | 235 | 242 | 30,46,47,102,141,142,224,300,301,302,303 |
| 7 | 49 | 90 | 97 | 48,49 |

The parts are then joined with `ffmpeg`.
