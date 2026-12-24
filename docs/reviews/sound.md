# Music, sound and vibration

**In progress.** On 24 December 2026 Din said the game is "just running and boring" without music. He asked for music that follows the chase, vibration for the tap to run and for hits, and small sounds for jumps and slides. Nothing in the game has changed yet.

## What Din decided

| Idea | Decision | State |
| --- | --- | --- |
| Music style | **Woodland caper**: plucked strings, marimba and clarinet | Chosen |
| Made with | Codex's Sound tool, from [these prompts](../../Art/Sound/prompts.md) | Chosen |
| Tune | **Take B**, with take A's drums in the [chase](../../Art/Sound/prompts.md#the-finished-loops) | Take B is Din's pick. The drums are Claude's change |
| Short pieces and sounds | [Three pieces and ten sounds](../../Art/Sound/prompts.md#picks) | Picked by Claude at his request. He has not heard them |
| Everything below | Proposed in the chat. He has not objected or approved | Open |

## Music

One tune in a calm and a chase version. Both play together all the time and the game swaps which one is heard. The [simulation](../../Game/Assets/Scripts/Sim/RunSim.cs) already records every moment in this table, so its rules stay as they are.

| Moment | Event | Music |
| --- | --- | --- |
| Opening | None | Forest sounds with a sparse hint of the tune |
| Running | None | Calm version |
| First hit | `Chased` | Chase version at once, hidden under the thud and Luna's growl |
| She gives up | `Safe` | A short relieved flourish, then the calm version on the next beat |
| Tag | `Tagged` | The music stops. The sting lands with her paw, 0.35 seconds later |
| Pause | None | Muffled |
| Retry | None | The tune carries on from a new spot, so the start does not wear out |

The tempo is 150 beats per minute, because Ottie's stride at 8 m/s takes 0.4 seconds. [Phase 9](../PHASES.md#phase-9) makes him faster. More drums can follow the pace, but the tempo stays.

## Sound and vibration

| Action | Event | Sound | Vibration |
| --- | --- | --- | --- |
| Tap to run | None | Soft wooden knock | Light tap |
| Jump | `Jump` | Small whoosh | None |
| Landing | `Land` after a jump | Soft thump | None |
| Slide | `Slide` | Leafy swish | None |
| Lane change | `Dodge` | Very faint swish | None |
| Hit | `Hit` | Wood or leaves, by the obstacle | Strong thud |
| Luna closes in | `Chased` | Growl | A purr that fades in about 1.5 seconds |
| Tag | `Tagged` | Paw pat | Two soft pats |

Jumps and slides have no vibration. They happen all the time, and hits feel stronger when vibration is rare.

## Settings

- Follow the iPhone's silent switch, and let the player's own music keep playing in place of ours.
- Three switches: Music, Sounds and Vibration. Din approved [the button and sign](phase-8.md#settings) on 24 December 2026. Build them together with the sound. Neither has a phase yet.

## Building it

- Work on a branch of its own. The harder run and the powerups change the same scene.
- Read the simulation's events the way [OttieMoves](../../Game/Assets/Scripts/Game/Actors/OttieMoves.cs) does, so sound cannot change a run or a replay.
- Vibration needs a small iOS plugin, like the ones in [Plugins/iOS](../../Game/Assets/Plugins/iOS).
- Check on the iPhone: the delay between a swipe and its sound, the silent switch, the player's own music, a call in the middle of a run, and the frame times.
- The [demo script](../../Art/Tools/sound_demo.py) shows the timing and the levels of music against sounds.
- Before release, check the terms for using audio made by Codex.
