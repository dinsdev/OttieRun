# Phase 8 | A harder run

**In progress.** Din started the review on 24 December 2026. The graphics and the 60 fps are right, he said, but the game is too easy. Nothing in the game has changed yet.

![Four boulders in the game, in the sun above and in the shade below](../../Art/Concept/Boulder/00-side-by-side.png)

![Both ends of the big log in the sun and in the shade, and Ottie running on top while a boulder comes](../../Art/Concept/BigLog/00-side-by-side.png)

## Why it is easy

- 17 of the 26 authored rows have an empty lane, so steering is often enough.
- A row comes about every two seconds, and that never changes.

## What Din decided

| Idea | Decision | State |
| --- | --- | --- |
| Rising pace | Yes. This replaces the brief's steady speed and challenge | Planned |
| Rolling boulders | Yes. They never touch another obstacle | Pictures ready, look not chosen |
| Big logs to run on | Yes, with ramps | Pictures ready, not approved |
| Settings and sound | Not discussed yet | Open |

## Starting values

These are proposals. Playtests settle them.

| Part | Value | Reason |
| --- | --- | --- |
| Speed | 8 m/s at the start, about 11 by 1,000 m, then steady | The start stays friendly |
| Time between rows | From about 2 s to about 1.3 s | Every trail must still pass the fairness check. After a center trunk the next row needs more room |
| Boulder | 1.6 m across, rolls at 4 m/s | Ottie jumps 0.69 m, so he has to dodge. From 70 m away it takes nearly 6 s to reach him |
| Clear lane for a boulder | 37 m beyond where they meet | It rolls that far while in view, 110 m out, at a run of 8 m/s. Work it out again for each speed |
| Big log | 1.7 m wide, 1 m high, about 16 m long | The arches leave 4.17 m, enough for a jump on top |
| Ramp end | 3 m long | He runs up without a swipe |
| Blunt end | A wall. He scrambles up and it counts as a hit | He never runs through solid wood |

There is nothing to collect on top of a log, so it has to be the safe way past trunks and boulders.

## Which boulder

This is the average color distance between the boulder and the trail in front of it, measured on the pictures. Higher stands out more.

| Boulder | Sun | Shade | By eye |
| --- | --- | --- | --- |
| [Mossy fieldstone](../../Art/Concept/Boulder/01-fieldstone.png) | 17 | 17 | Fits the grove, but its color is close to the trail and the moss makes it look like a globe |
| [Banded river stone](../../Art/Concept/Boulder/02-river.png) | 38 | 31 | Clearest, but looks like a toy ball |
| [Fossil](../../Art/Concept/Boulder/03-fossil.png) | 23 | 20 | The spiral will show it rolling |
| [Blue fossil](../../Art/Concept/Boulder/04-blue-fossil.png) | 33 | 25 | **Suggested.** The spiral, in the river stone's color |

These are still pictures. Whether the spiral reads while it rolls at speed is not tested.

## Suggested order

1. Pace and tougher rows.
2. Boulders.
3. Big logs, as a phase of their own. They change movement, landing, the fairness check, the camera and Luna. The grove was [trimmed](../../Art/Tools/see_grove_game.swift) to what the camera sees from its present height, so that has to be redone for the view from on top.
4. Settings and sound, still to discuss.

The [boulder](../../Art/Concept/Boulder/prompts.md) and [log](../../Art/Concept/BigLog/prompts.md) prompts are saved.
