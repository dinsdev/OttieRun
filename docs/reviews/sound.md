# Music, sound and vibration

**Built, not yet heard by Din.** On 24 December 2026 Din said the game is "just running and boring" without music. He asked for music that follows the chase, vibration for the tap to run and for hits, and small sounds for jumps and slides. All of it is in the game on the branch `sound-and-settings`, with the [settings sign](phase-8.md#settings).

**[Watch the film with sound](../../Art/Review/Sound/Sound-and-settings.mp4)** (74 seconds). It is one real run, with the sound that Unity plays. A small label names each vibration, because a film cannot shake.

| Seconds | What to listen for |
| --- | --- |
| 0 to 13 | The opening. The settings open, Music goes off and on, then Vibration |
| 13 to 32 | The calm tune, a jump and a pause that muffles everything |
| 32 to 39 | A hit in the leaves. Luna growls and the chase starts. Then she gives up |
| 38 to 42 | The first boulder rolls closer and past |
| 57 to 60 | Paws on the moss of a big log, and the drop at its end |
| 64 to 70 | A hit on wood, a boulder, the tag and a new best |

## What Din decided

| Idea | Decision | State |
| --- | --- | --- |
| Music style | **Woodland caper**: plucked strings, marimba and clarinet | Chosen |
| Tune | **Take B**, with take A's drums in the [chase](../../Art/Sound/prompts.md#the-finished-loops) | Take B is Din's pick. The drums are Claude's change |
| Short pieces and sounds | [Three pieces and ten sounds](../../Art/Sound/prompts.md#picks) | Picked by Claude at his request. He has not heard them |
| Boulder and big log | [Made from those clips](../../Art/Sound/prompts.md#boulders-and-big-logs), at no cost | Claude's proposal |
| Settings sign | [Pictures approved](phase-8.md#settings) | Built |

## Music

Three loops of the same length always run side by side: the calm tune, the chase tune and light drums. The game only changes how loud each one is.

| Moment | Event | Music |
| --- | --- | --- |
| Opening | None | The calm tune, soft and muffled, under the forest |
| Running | None | The calm tune |
| Faster | None | The light drums join from 8.5 m/s and are all there at 14 m/s |
| First hit | `Chased` | The chase at once, hidden under the thud and Luna's growl |
| She gives up | `Safe` | A short relieved flourish, then the calm tune on the next beat |
| Tag | `Tagged` | The music stops. The sting lands with her paw, 0.35 seconds later |
| New best | None | A proud flourish with the paw stamp on the sign |
| Pause, or leaving the app | None | Muffled |
| Retry | None | The tune starts eight bars further on, so the start does not wear out |

**The pace.** The tempo stays at 150 beats a minute, because speeding up a recording would raise its pitch. At the present top speed of 11 m/s a little under half of the light drums are heard. The harder runs reach 14 m/s, and there they are all in. The two speeds are `DrumsFrom` and `DrumsAt` in [RunSound](../../Game/Assets/Scripts/Game/Sound/RunSound.cs).

## Sound and vibration

| Action | Event | Sound | Vibration |
| --- | --- | --- | --- |
| Tap to run, keep running or run again | None | Soft wooden knock | Light tap |
| Other buttons | None | The knock, or a peg click for a switch | None, but a light tap when Vibration goes on |
| Jump | `Jump` | Small whoosh | None |
| Landing | `Land` after a jump or a drop | Soft thump, or a mossy one on a big log | None |
| Slide | `Slide` | Leafy swish | None |
| Lane change | `Dodge` | Very faint swish | None |
| Hit a trunk or small log | `Hit` | Wood | Strong thud |
| Hit a branch | `Hit` | Leaves | Strong thud |
| Boulder comes closer | None | A rolling rumble that swells for 3 seconds, from its own side | A faint rumble as it passes |
| Hit a boulder | `Hit` | Stone and rubble | A longer, heavier thud |
| Hit a big log | `Hit` | Hollow wood | Strong thud |
| Bump that does not count | `Bump`, `Climb` | Hollow wood, half as loud | None |
| Scramble up | `Climb` | Paws on bark | None of its own |
| Running on a big log | None | Soft steps on moss | None |
| Off a big log | `Fall` | A soft swoop | None |
| Luna closes in | `Chased` | Growl | A purr that fades in about 1.5 seconds |
| Tag | `Tagged` | Paw pat | Two soft pats |

Jumps and slides have no vibration. They happen all the time, and hits feel stronger when vibration is rare. His steps on the plain trail are silent for the same reason. On moss they tell the player that he is up there.

## The phone

- The silent switch silences everything but vibration.
- If the player already plays music, theirs goes on. Our tune and flourishes stay quiet, and the sounds stay.
- A call or the app switcher pauses the run without a sound. Only a tap goes on.
- Every clip loads behind the loading picture. If one cannot load, the game starts without it.

## How to add a sound

1. Put the finished clip in `Art/Sound/Effects`, for example `berry.wav`. For clips that take turns, use `berry-1.wav`, `berry-2.wav` and so on. Make it mono at 48 kHz. `save` in [build_trail_sounds.py](../../Art/Tools/build_trail_sounds.py) sets its level for a small speaker: about -34 dB for something constant, -25 for a move and -17 for a hit.
2. Add the same name to `Noise` in [Noise.cs](../../Game/Assets/Scripts/Game/Sound/Noise.cs), here `Berry`. `HitWood` belongs to `hit-wood`. Names after `GivesUp` are music and follow the Music switch.
3. Say when it plays in `Use` in [RunCues.cs](../../Game/Assets/Scripts/Game/Sound/RunCues.cs): `case EventKind.Berry: into.Add(new Cue(Noise.Berry)); break;`
4. Run **Ottie Run > Rebuild Sound Book** in Unity, or build the scene. It stops with a message if a name has no clip.

For a vibration, add a name to `Shake` and its pattern in the same place in [Buzz.mm](../../Game/Assets/Plugins/iOS/Buzz.mm). Only read the simulation's events. Never let a sound decide anything.

## Checks

[SoundTests](../../Game/Assets/Tests/PlayMode/SoundTests.cs) covers every event, all 22 ways on and off a big log at three speeds, the switches, a pause, a retry, leaving the app in the middle of a growl, and the player's own music. One run gives the same events and distance with everything on and everything off. [ScreenTests](../../Game/Assets/Tests/PlayMode/ScreenTests.cs) checks the gear and the sign on six iPhone sizes. On 24 December 2026, 250 of 250 scene tests and 168 of 168 rule tests pass on this branch, over three rounds. The full scene round had one failure: a tap in an older test landed on the new gear in the small test window, so the test now taps beside it. The long join check ran out of time while the Mac was busy, and passed alone in 18 minutes. In the iPhone 17 Pro simulator the gear, a switch and its memory work, and the run of the film ends at the same 428 m.

The sound of the film never clips. Its highest peak is 0.71 of 1. Codex listened to the new clips without their names and heard a heavy rolling rumble, a thump with rubble, hollow wood and soft pops.

Make the film again:

```sh
editor="/Applications/Unity/Hub/Editor/6000.7.1f1/Unity.app/Contents/MacOS/Unity"
mkdir -p .work/film
OTTIE_RUN=32:6,22,23 OTTIE_OUT="$PWD/.work/film" "$editor" -batchmode -buildTarget iOS -projectPath "$PWD/Game" -runTests -testPlatform PlayMode -testFilter OttieRun.Tests.Recording.Save_the_sound -logFile .work/film.log
uv run Art/Tools/sound_film.py .work/film Art/Review/Sound/Sound-and-settings.mp4
```

## Only the iPhone can show

About ten minutes in one go, with sound up and the silent switch off. Nothing here has run on an iPhone yet.

| Step | Expected |
| --- | --- |
| Fresh install, then the first run | No freeze at the first tap, jump or hit |
| Jump and slide a few times | The sound comes with the swipe. It uses a short buffer, about 5 thousandths of a second at a time |
| Hit a trunk, then a boulder, then get tagged | Thud, then purr. The boulder is longer and heavier. Two soft pats at the tag |
| Let a boulder roll past | It can be heard coming. The faint rumble is not annoying |
| Silent switch on | No sound at all. Vibration stays |
| Play a song in Music, then open the game | The song goes on, with our sounds and without our tune |
| Get a call in the middle of a run, also as a small banner, then end it | The run is paused. After a tap, tune, sounds and vibration are all back |
| Take headphones out while running | The tune comes back by itself |
| Turn each switch off and on, then end the app and open it | Each one works at once and is remembered |
| Two minutes with OTTIE_FPS in [DeviceCheck](../../Game/Assets/Scripts/Game/DeviceCheck.cs) | Frame times stay within Phase 11 |

## For Din to judge

1. Does the music fit, and is it loud enough against the sounds?
2. Do the boulder and big log sounds belong with the rest? They are made from the other clips. Codex can make new ones if he prefers.
3. Is any vibration too strong, too weak or too much?

Before release, check the terms for using audio made by Codex.
