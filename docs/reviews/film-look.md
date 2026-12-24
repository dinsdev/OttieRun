# Film look | Closer to the Blender renders

**Waiting for Din's review.** Built overnight on 24 December 2026, on the branch `film-look`. It is not merged into `main` or pushed.

Din asked to "get Ottie, Luna and the Grove as close to the film as possible". The film here means the approved Blender renders. Ottie, Luna, the forest and the obstacles all look closer to them now, and the iPhone does less work than before.

[**Watch the game in 32 seconds**](../../Art/Review/Film-Look/Game.mp4), filmed from Unity.

![The film above, Phase 7 in the middle and the game now below, at five places on the trail](../../Art/Review/Film-Look/Stops.png)

The film is on top, Phase 7 is in the middle and the game now is at the bottom.

## On the iPhone

![The opening, a run and a tag in Phase 7 above and now below](../../Art/Review/Film-Look/iPhone.png)

These are the iPhone's own screenshots, Phase 7 above and now below. They use a pretend best of 240 m.

## Ottie

![The film, Phase 7 and the game now, in the sun and under the roots](../../Art/Review/Film-Look/Ottie.png)

From left to right: the film, Phase 7 and now.

- **Coat.** Every hair of the film character is painted onto his body, so color, streaks and strand length come from the film. The leathery patches on his back are gone.
- **Neck.** The orange band and spikes became the film's soft cream bib.
- **Light.** It is matched to the film, in the sun and under the roots. The opening is matched to his portrait: deep red-brown with cream cheeks, where he used to be pink.
- **Outline.** It fades softly and catches the light, without wiry loose hairs.
- **Shadow.** Under the roots he now has the film's long soft shadow.

## Luna

She has the same kind of painted coat, in deep indigo with combed strands and pale ear rims. In the film's forest shade she is almost black, so she is **a little lighter than the film on purpose**. Otherwise she was one dark shape on the result screen.

## The grove

![The film, Phase 7 and the game now: arch moss, bark, obstacles and a mushroom cap](../../Art/Review/Film-Look/Grove.png)

From left to right: the film, Phase 7 and now.

- **Arches.** Small folded leaves grow in the film's own clusters on calm moss. The scattered large shards are gone.
- **Bark.** Fine grain that catches the sun, where it had thick pale waves.
- **Mushrooms.** Deep red felt with a short fuzzy rim and raised spots.
- **Banks, grass and trees.** Leaf clumps with shade between them, darker border grass and rounder leaves.
- **Trail.** The film's full soil color and grain. The corners of the picture are no longer darkened, because the film never did that.
- **Obstacles.** Dense moss, clear rings on the cut wood and pale trunk crowns that stand out under the roots.

## Two older flaws fixed

![Ottie after a low branch, before above and now below](../../Art/Review/Film-Look/Branch.png)

- **Green patches after a branch.** For about a third of a second, see-through leaves lay over Ottie after every slide. This was open since [Phase 5](phase-5.md#limits). The branch now clears away completely once he is past it.
- **Trunks changed shape at 32 m.** Their crowns jumped as they came closer. They no longer do.

## Try it

The final build is on the iPhone 17 Pro. In Unity, open `Assets/Scenes/Run.unity` in this branch and press Play.

| Do this | Expect | Why it matters |
| --- | --- | --- |
| Look at Ottie on the opening screen | Red-brown with cream cheeks and belly, no pink | It is the biggest change of color |
| Get caught by Luna in the shade | You can tell her head, back and legs apart | I made her lighter than the film here |
| Slide under a few branches | Ottie stays clean, with no green over him | The branch now disappears behind him |
| Run through the arches | Leaves and bark stay calm, without flicker | I checked frames, not a hand-held phone |
| Watch trunks, logs and branches come closer | They are as easy to read as before | Looks must not cost you a run |
| Play for ten minutes | It stays smooth | Your grip and the room warm the phone in ways the test cannot |

## Checks

| Check | Result |
| --- | --- |
| Closer to the film | Yes at all five places, [measured](#how-close) |
| All tests | 70 rule tests and 69 scene tests pass. One is skipped because it only records replays. No check was changed |
| Same replay, same distance and tag | Yes. The chase log is identical before and after the last fixes, and still ends at 131 m |
| iPhone frame times | [Ten minutes at 60 fps](#ten-minutes) match Phase 7, with two late frames instead of four |
| Independent review | Four fresh reviewers, and a second one to doubt each of their findings. The [rest](#what-still-differs) is below |

### How close

This is the average color distance from the film, measured on blocks of 12 pixels. Lower is closer, and about 2 is hard to see.

| Place | Whole picture before | Now | Around Ottie before | Now |
| --- | --- | --- | --- | --- |
| Glade | 6.6 | 5.5 | 6.5 | 4.3 |
| Approach | 7.3 | 5.3 | 6.2 | 3.8 |
| First arch | 6.9 | 4.7 | 5.5 | 4.1 |
| Cathedral | 6.3 | 4.4 | 6.2 | 4.4 |
| Daylight | 7.2 | 5.6 | 6.0 | 5.0 |

Part of what is left cannot go away. The film's trail ends after the last stop and the game's goes on, and the clouds sit elsewhere.

### Speed

With the iPhone allowed to run at 120 fps, its graphics chip works at full speed and shows the true cost of a frame:

| Graphics chip, average | Phase 7 | Now |
| --- | --- | --- |
| Opening | 15.5 ms | 12.3 ms |
| Chase, one minute | 6.0 ms | 5.75 ms |
| Late frames | 0 | 0 |

The time came from the coat's own shadow. It is now worked out once per hair and point, where it used to be done for every layer of fur.

### Ten minutes

The final build played itself for ten minutes, the same run as in Phases 6 and 7. It again ran 4,800 m and took 42 hits on purpose.

| Measure | Phase 7 | Now |
| --- | --- | --- |
| Median frame, minute 10 | 16.67 ms | 16.66 ms |
| 95th percentile, minute 10 | 17.04 ms | 17.04 ms |
| Graphics chip, average in minute 10 | 15.26 ms | 15.30 ms |
| Memory | 139 MB | 139 MB |
| Late frames in ten minutes | 4, at up to 29 ms | 2, at 29 ms |

At 60 fps the phone slows its graphics chip until the work just fits, so that row says little about the real cost. The [full speed table](#speed) does. The two late frames came in minutes 4 and 7, and their cause was not found. There were no errors, and the phone's log shows no heat warning.

## What still differs

- **Ottie.** His ears are too dark under the roots, and his back is a little plainer than in the film. A thin line shows above a raised foot in the sun.
- **Arches.** The film has more and slightly larger leaves.
- **Low branch.** Under the first arch, the film has a dark band on the trail behind it. The one I tried looked like a smudge, so I took it out.
- **Distance.** The next mushrooms and arch show faintly where the film has open sky, because this trail never ends.
- **No glow over bright areas.** The film has a faint one. I tested it on saved pictures: it was barely visible and moved the colors away from the film.

## Not checked

- Moving pictures were judged frame by frame, not by eye on the phone.
- Other iPhones. The coat pictures and denser moss were only timed on the iPhone 17 Pro.

## Rebuild it

The [Phase 5](phase-5.md#rebuild-it) and [Phase 6](phase-6.md#rebuild-it) commands still rebuild everything. `pack_grove_game.py` has a new step, `hazards`, for the obstacles. Before the film pictures, run the [Unity checks](../PHASES.md#unity-checks).

```sh
editor="/Applications/Unity/Hub/Editor/6000.7.1f1/Unity.app/Contents/MacOS/Unity"
mkdir -p .work/stops
# The five places, with Ottie standing as in the film
OTTIE_OUT="$PWD/.work/stops" "$editor" -batchmode -projectPath "$PWD/Game" -runTests -testPlatform PlayMode -testFilter OttieRun.Tests.Recording.Save_the_five_Blender_stops -logFile .work/stops.log
# An iPhone project that may run at 120 fps, for true graphics times. It goes to Game/Builds/Timing
"$editor" -batchmode -quit -buildTarget iOS -projectPath "$PWD/Game" -executeMethod OttieRun.IosBuild.Timing -logFile .work/timing.log
```

Build and install that project with the [Phase 3 commands](phase-3.md#reproduce). Then this plays one minute and saves `frames.txt`:

```sh
trips=$(seq -s ' ' 2 7 320 | sed 's/ $//')
xcrun devicectl device process launch --console --terminate-existing --environment-variables "{\"OTTIE_PILOT\":\"60\",\"OTTIE_SEED\":\"2\",\"OTTIE_WAIT\":\"8\",\"OTTIE_TRIPS\":\"$trips\",\"OTTIE_FPS\":\"120\"}" --device "$PHONE" com.dind.ottierun
```

Install a normal build again afterwards.
