# Music, sound and vibration

**Din approved the music and sounds of the 44-second preview on 24 December 2026.** Their words were "Love it" and "I keep every sound as it is and only add the missing ones". That covers the calm and chase tunes, the three short pieces, the first ten sounds and how loud each is against the rest.

**Din then watched the film with sound**, as it is in commit `a11c404`, and wrote on 24 December 2026: "I watched the sound film and everything seems good". That covers the balance in the game and the new boulder and big log sounds, as heard in the film.

**Din approved the sound, the vibration and the settings sign on 25 December 2026**, after playing on the iPhone: "I played the build on my phone! Game works amazing. No complaints". The sounds of [Phase 13](phase-13.md) came later, and Din approved them with that phase on the same day.

**Still open:** a real call, headphones and the other [checks on the iPhone](#only-the-iphone-can-show) that nobody has reported on.

Din had said the game is "just running and boring" without music. They asked for music that follows the chase, vibration for the tap to run and for hits, and small sounds for jumps and slides. All of it is in the game, with the [settings sign](phase-8.md#settings).

**[Watch the film with sound](../../Art/Review/Sound/Sound-and-settings.mp4)** (99 seconds). It has the sound that Unity plays. A small label names each vibration, because a film cannot shake. It shows the settings sign as it was before a small change, see [below](#the-settings-sign-now).

| Seconds | What to listen for |
| --- | --- |
| 0 to 13 | The opening. The settings open, Music goes off and on, then Vibration |
| 13 to 32 | The calm tune, a jump and a pause that muffles everything |
| 32 to 39 | A hit in the leaves. Luna growls and the chase starts. Then she gives up |
| 38 to 42 | The first boulder rolls closer and past |
| 57 to 60 | Paws on the moss of a big log, and the drop at its end |
| 64 to 70 | A hit on wood, a boulder, the tag and a new best |
| **74 to 99** | **Every boulder and big log sound alone**, with its name and without music or forest |

### The settings sign now

![The settings sign on the opening screen, with clear wood under the Vibration switch](../../Art/Review/Sound/Settings-sign.jpg)

In the film the sign is 258 points tall, and the Vibration switch sits against the rope at the bottom. Since `05015f6` it is 275 points tall, with clear wood under that switch as in the [approved picture](phase-8.md#settings). Din's words about the film came before this change, so they do not cover it. Din has the picture and has not said anything about it yet.

## What Din decided

| Idea | Decision | State |
| --- | --- | --- |
| Music style | **Woodland caper**: plucked strings, marimba and clarinet | Chosen |
| Tune | **Take B**, with take A's drums in the [chase](../../Art/Sound/prompts.md#the-finished-loops) | Take B is Din's pick. Approved with the drums in the preview |
| Short pieces and sounds | [Three pieces and ten sounds](../../Art/Sound/prompts.md#picks) | Picked by Claude at Din's request. Approved by Din in the preview |
| Boulder and big log | [Made from those clips](../../Art/Sound/prompts.md#boulders-and-big-logs), at no cost | Claude's proposal. Approved by Din in the film |
| Settings sign | [Pictures approved](phase-8.md#settings) | Built |

## Music

Three loops of the same length always run side by side: the calm tune, the chase tune and light drums. The game only changes how loud each one is.

| Moment | Event | Music |
| --- | --- | --- |
| Opening | None | The calm tune, soft and muffled, under the forest |
| Running | None | The calm tune |
| Faster than 11 m/s | None | The light drums join, up to the run's top speed. None in a chase. A proposal |
| First hit | `Chased` | The chase at once, hidden under the thud and Luna's growl |
| She gives up | `Safe` | A short relieved flourish, then the calm tune on the next beat |
| Tag | `Tagged` | The music stops. The sting lands with her paw, 0.35 seconds later |
| The yarn saves him while she is close | `Fooled` | The calm tune on the next beat, with no flourish. A proposal |
| New best | None | A proud flourish with the paw stamp on the sign |
| Pause, or leaving the app | None | Muffled |
| Retry | None | The tune starts eight bars further on, so the start does not wear out |

**The pace.** The tempo stays at 150 beats a minute, because speeding up a recording would raise its pitch. The light drums were not in the preview, so they are a proposal. They come in above 11 m/s and are all there at the top speed of the run, which the [harder runs](harder-runs.md) set to 13 m/s:

| Meters | Speed | Light drums |
| --- | --- | --- |
| Up to about 900 | Up to 11 m/s | None |
| 1,000 | 11.3 m/s | 15%, hardly heard |
| 2,000 | 11.7 m/s | 36% |
| 3,000 | 12.2 m/s | 58% |
| 4,000 | 12.6 m/s | 79% |
| 5,000 and on | 13 m/s | All of them |

`DrumsFrom` in [RunSound](../../Game/Assets/Scripts/Game/Sound/RunSound.cs) is where they start, and 0 for `DrumsLoud` leaves them out.

**The balance.** Everything is as loud against the rest as in the preview. All of it together is 2 dB softer than the files, so that a hit, a growl, the chase and a boulder at once stay clean. Unity plays a clip with one channel 3 dB softer than one with two, so the sound book gives every small sound a second one. A test records what Unity puts out and measured this:

| Heard | In the preview | In the game |
| --- | --- | --- |
| Small sounds, hits and growl | 0 dB | 0.0 dB |
| Tag and new best | 0 dB | 0.0 dB |
| Luna gives up | -4 dB | -4.0 dB |
| Calm tune | -4.4 dB | -4.4 dB |
| Chase tune | -4.4 dB | -4.6 dB |
| Opening, muffled above 700 Hz | -12.2 dB | -12.3 to -12.5 dB |
| Forest | 0 dB | 0.0 dB |

Each number is against the clip's own file. The boulder and big log sounds play at 0 dB too, as in the film. Only a knock that does not count is softer, at half the volume.

Two things differ from the preview:

- A pause is new. It is muffled like the opening and a little louder.
- On a new best, the tag's sting fades out before its last and loudest note. The new best flourish starts 1.0 second after it, and in the preview that was 2.85 seconds. Din approved the film with it, so it stays.

## Sound and vibration

| Action | Event | Sound | Vibration |
| --- | --- | --- | --- |
| Tap to run, keep running or run again | None | Soft wooden knock | Light tap |
| Other buttons | None | The knock, or a peg click for a switch | None, but a light tap when Vibration goes on |
| Jump | `Jump` | Small whoosh | None |
| Landing | `Land` after a jump or a drop | Soft thump, a mossy one on a big log, or a splash on his belly | None |
| Slide | `Slide` | Leafy swish | None |
| A swipe that comes too early during a jump or slide | `Dropped` | None, because nothing happens | None |
| Lane change | `Dodge` | Very faint swish | None |
| Hit a trunk or small log | `Hit` | Wood | Strong thud |
| Hit a branch | `Hit` | Leaves | Strong thud |
| Boulder comes closer | None | A rolling rumble that swells for 3 seconds, from its own side | A faint rumble as it passes |
| Hit a boulder | `Hit` | Stone and rubble | A longer, heavier thud |
| Hit a big log | `Hit` | Hollow wood | Strong thud |
| Bump that does not count | `Bump`, `Climb` | Hollow wood, half as loud | None |
| Scramble up | `Climb` | Paws on bark | None of its own |
| Running on a big log | None | Soft steps on moss | None |
| Gets a strawberry | `Berry`, `Fetched` | A soft pop. In a row each is a little higher. A proposal of [Phase 12](phase-12.md) | None |
| Gets the jar | `Powerup` | Five glass notes. A proposal | Light tap |
| Fireflies are with him | None | A quiet glitter that fades as they leave. A proposal | None |
| Gets the yarn | `Powerup` | A soft pat of wool. A proposal of [Phase 13](phase-13.md) | Light tap |
| The yarn saves him | `Fooled` | The hit, then a bounce and a bright flick. A proposal | The hit's own thud |
| Gets the dewdrop | `Powerup` | A clear drop. A proposal | Light tap |
| Starts to slide on his belly | `Belly` | A splash. A proposal | None |
| Slides on his belly | None | Running water that thins with the strip under him. A proposal | None |
| Something flies aside | `Knock` | A light wooden toss, one of three. A proposal | None |
| Up again | `BellyOver` | He shakes off the water. A proposal | None |
| Off a big log | `Fall` | A soft swoop | None |
| Luna closes in | `Chased` | Growl | A purr that fades in about 1.5 seconds |
| Tag | `Tagged` | Paw pat | Two soft pats |

Jumps and slides have no vibration. They happen all the time, and hits feel stronger when vibration is rare. His steps on the plain trail are silent for the same reason. On moss they tell the player that he is up there.

## The phone

- The silent switch silences everything but vibration.
- If the player already plays music, theirs goes on. Our tune and flourishes stay quiet, and the sounds stay.
- The app switcher pauses the run without a sound. Only a tap goes on.
- A call should do the same, even as a small banner that leaves the game in front. The game listens for the moment iOS takes the sound away, and starts the loops again when it comes back. This is tested with a pretend call. **No real call has been tried.**
- Every clip loads behind the loading picture. If one cannot load, the game starts without it.

## How to add a sound

1. Put the finished clip in `Art/Sound/Effects`, for example `berry.wav`. For clips that take turns, use `berry-1.wav`, `berry-2.wav` and so on. Make it mono at 48 kHz. `save` in [build_trail_sounds.py](../../Art/Tools/build_trail_sounds.py) sets its level for a small speaker: about -34 dB for something constant, -25 for a move and -17 for a hit.
2. Add the same name to `Noise` in [Noise.cs](../../Game/Assets/Scripts/Game/Sound/Noise.cs), here `Berry`. `HitWood` belongs to `hit-wood`. Names after `GivesUp` are music and follow the Music switch.
3. Say when it plays in [RunCues.cs](../../Game/Assets/Scripts/Game/Sound/RunCues.cs). What he does goes in `Use`, for example `case EventKind.Jump: into.Add(new Cue(Noise.Jump)); break;`. What he picks up goes in `Pick`.
4. Run **Ottie Run > Rebuild Sound Book** in Unity, or build the scene. It stops with a message if a name has no clip.

### A sound that lasts

For something that goes on for a while, such as fireflies or the belly slide. The rolling boulder is the example to copy.

The fireflies of [Phase 12](phase-12.md) were made this way.

1. Put a clip that loops without a click in `Art/Sound/Effects`, for example `fireflies.wav`. Do not add it to `Noise`.
2. In [SoundBook.cs](../../Game/Assets/Scripts/Game/Sound/SoundBook.cs), add `fireflies` to the loops and to the list in `Loaded`, so the loading picture waits for it.
3. In [SoundBuilder.cs](../../Game/Assets/Editor/SoundBuilder.cs), add `One("fireflies")` where the other loops are filled in. Rebuild the sound book.
4. In [RunSound.cs](../../Game/Assets/Scripts/Game/Sound/RunSound.cs), make its source in `Awake` with `Source("Fireflies", book.fireflies, true)` and add it to the list in `Revive`, so it comes back after a call.
5. In `Follow`, set how loud it should be from the simulation, from 0 to 1. In `Show`, let that go to 0 when the mood is not `Running`, and call `Level(fireflies, Sounds ? loud : 0)`. `Level` starts and stops it. Move toward a new volume with `Mathf.MoveTowards`, because a jump clicks.
6. Set it to 0 in `Begin` for a new run and in `Leave` for an app that goes away, as `rumble` is. In `Leave`, also set the volume of the source itself to 0, as `boulder.volume` is. No frame is drawn after that, so the loop would go on playing.

### A vibration

Add a name to `Shake` and its pattern in the same place in [Buzz.mm](../../Game/Assets/Plugins/iOS/Buzz.mm). Only read the simulation's events. Never let a sound or a vibration decide anything.

Ten sounds can play at once. When all ten are busy, the oldest small one makes room. A hit, the growl or the yarn that saves him only does when nothing else is left.

Strawberries have two voices of their own, because up to ten come in a second. So they never take one from a hit or the growl. A berry within 0.07 seconds of the last one is counted but not heard.

## Checks

[SoundTests](../../Game/Assets/Tests/PlayMode/SoundTests.cs) covers every event, all 25 ways on and off a big log at three speeds, landing on moss, the switches, a pause, a retry, leaving the app before and in the middle of a growl, a pretend call, a full set of voices, the balance of the preview and the player's own music. One run gives the same events and distance with everything on and everything off. [ScreenTests](../../Game/Assets/Tests/PlayMode/ScreenTests.cs) checks the gear and the sign on six iPhone sizes. Everything to tap is at least 44 real points, also on the smallest iPhones.

On 25 December 2026, with the harder runs in the branch, all 150 sound, screen, touch and loop tests pass. His steps on a big log come 0.20 seconds apart at 8 m/s, 0.18 at 11 and 0.17 at 13, and none is missed. A swipe that comes too early makes no sound and no vibration. Both checks fail when that is broken on purpose. On `9342c71`, with everything in it, all 300 scene tests pass in Unity and 19 more only save films and replays. That went into `main` as `38640ff`. At `a11c404` the app also built, opened and started a run in the iPhone 17 Pro simulator.

The sound of the film never clips. Its highest peak is 0.77 of 1. Codex listened to the boulder and big log clips without their names and heard a heavy rolling rumble, a thump with rubble, hollow wood and soft pops.

The run in the approved film still fits the game. Seed 32 with its three mistakes gives the same rows, the same moves and hits and the same end at 428 m under the harder runs, because the whole film lies in the first 500 m, which did not change. So the film was not made again. It has no light drums, because they only start at about 900 m.

To make the film again, use the commands below. If the first 500 m ever change, run the test `OttieRun.Tests.Recording.Find_a_run_for_the_sound` first and put one of the lines it prints in `OTTIE_RUN`. Today 32:6,22,23 is still one of them.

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
| Fresh run, very first tap | The light tap can be felt |
| Hit two trunks in one run, more than six seconds apart | The second thud is as strong as the first |
| Hit a trunk, then a boulder, then get tagged | Thud, then purr. The boulder is longer and heavier. Two soft pats at the tag |
| Let a boulder roll past | It can be heard coming. The faint rumble is not annoying |
| Silent switch on | No sound at all. Vibration stays |
| Play a song in Music, then open the game | The song goes on, with our sounds and without our tune |
| Get a call in the middle of a run, also as a small banner, then end it | The run is paused. After a tap, tune, sounds and vibration are all back |
| Take headphones out while running | The tune comes back by itself |
| Turn each switch off and on, then end the app and open it | Each one works at once and is remembered |
| Two minutes with OTTIE_FPS in [DeviceCheck](../../Game/Assets/Scripts/Game/DeviceCheck.cs) | Frame times stay within Phase 11 |

## For Din to judge

1. On the phone: does it all sound right, and is any vibration too strong, too weak or too much?
2. With the harder runs: do the light drums above 11 m/s help, or should they go?
3. Does the [settings sign](#the-settings-sign-now) look right at its new height?

Before release, check the terms for using audio made by Codex.
