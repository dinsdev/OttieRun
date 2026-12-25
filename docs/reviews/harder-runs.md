# Harder runs | A new step every 500 m

**Approved by Din on 25 December 2026**, after the film and after playing on the iPhone: "I played the build on my phone! Game works amazing. No complaints". That includes the rule for [a swipe too early](#a-swipe-too-early). Din did not answer the [questions](#for-din-to-judge) one by one, so the values stay as they are. The [measurements on the iPhone](#on-the-iphone) are still open.

Din asked for a run that gets harder every 500 m and is "playable but hard to keep up" around 5,000 m, and chose to start at 500 m and leave the first 500 m as they are. This does that. The first 500 m are the same row for row, 500 m is now the biggest step, and at 5,000 m Ottie runs 13 m/s instead of 11.

[**Watch eight seconds of every step**](../../Art/Review/Harder/Steps.mp4). The film takes 88 seconds. It is one run on seed 2340, played by the pilot.

![The start, 500, 1,000, 2,000, 3,000, 3,500 and 5,000 m of the same run](../../Art/Review/Harder/Steps.jpg)

**One change to an earlier promise, approved by Din.** An early second swipe up or down in the middle of a jump or slide now [does nothing](#a-swipe-too-early). Before, it waited and could cost him the next row.

## The steps

| From | Reached after | Speed at the end | Between rows | A free lane | Swipes a minute, at least | What is new |
| --- | --- | --- | --- | --- | --- | --- |
| 0 m | 0:00 | 9.6 m/s | 1.97 s | 60% | 22 | Nothing. The same run as before |
| 500 m | 0:57 | 11.3 | 1.68 s | 17% | 40 | Hurdles: three jumps in a row. There and back: across the trail and back again |
| 1,000 m | 1:45 | 11.5 | 1.57 s | 12% | 45 | Sprint: four rows of logs, quickly |
| 1,500 m | 2:28 | 11.7 | 1.55 s | 11% | 47 | Low bridge: jump, slide, jump |
| 2,000 m | 3:12 | 11.9 | 1.52 s | 10% | 47 | Boulder gate: a boulder pushes you aside, then two quick rows |
| 2,500 m | 3:54 | 12.2 | 1.51 s | 9% | 49 | Two rollers: two boulders down the same lane |
| 3,000 m | 4:35 | 12.4 | 1.50 s | 9% | 49 | Split log: a blunt end, and two quick moves beside it |
| 3,500 m | 5:16 | 12.6 | 1.48 s | 8% | 50 | Gauntlet: five full rows |
| 4,000 m | 5:56 | 12.8 | 1.46 s | 8% | 52 | Switchback: one way through, from side to side |
| 4,500 m | 6:36 | 13.0 | 1.45 s | 7% | 54 | Side to side: right across the trail for the next gap |
| 5,000 m on | 7:14 | 13.0 | 1.44 s | 7% | 54 | Everything. It stays like this |

Counted on 1,000 trails. "A free lane" leaves out the lanes that a boulder needs. "At least" is the easiest way through, so a real player swipes more.

- **It never piles up.** A row comes at least 0.91 seconds after the one before, and at least 1.12 after a trunk or a boulder. He still sees every row 1.5 seconds ahead.
- **There are rests.** After 32 rows without a place to rest, a breather of two easy rows comes.
- **Old runs stay.** Runs saved before this play as they did.

## Try it

| Do this | Expect | Why it matters |
| --- | --- | --- |
| Run to 500 m | The run you know | It is meant to be the same |
| Go on to 1,000 m | More jumps in a row, and rows come sooner. No wall at 500 m | This is the biggest step, and most runs end here |
| Get past 1,500 m | One new kind of stretch every 500 m | Each step should feel like a new place |
| Swipe up twice, quickly | One jump. The second swipe does nothing | It used to jump again as he landed |
| In a jump, swipe down just before he lands | He slides as he lands | A swipe that is meant for the next row still counts |
| Drop off a big log and swipe at once | He jumps or slides at once | This is unchanged |
| Write down how far you got, five to ten times | Your scores | All guesses about how hard it is rest on one score of 1,542 m |

The numbers are in `Assets/Settings/RunSettings`, under **Challenge**. `Last Speed` is the top speed, and every step follows it. If 500 m feels like a wall, raise `Easy Until` from 700 to 900. New numbers give new trails.

## A swipe too early

Two quick swipes up or down, the second in the middle of the first move, could leave no way past the next row. Harder runs make that more common, so it was measured first and then changed.

**What it does now.** A jump or slide swiped during another one waits only in the last 0.2 seconds of it. An earlier swipe does nothing. A newer swipe still takes the place of one that waits. Dodges work at any time, and off a big log every swipe still works at once. Older saved runs and the practice trail keep the old way.

| All pairs of early swipes, by when the second one counts | Lose the next row, 500 to 1,000 m | 4,500 to 5,000 m | Beside big logs | A slow double swipe costs a hit | Extra hits for someone who swipes ahead |
| --- | --- | --- | --- | --- | --- |
| At any time, as before | 30.9% | 40.5% | 40.3% and 36.7% | 18.3% | |
| In the last 0.35 s | 5.3% | 4.9% | 5.2% and 4.4% | 8.8% | 0 in 1,000 rows |
| In the last 0.25 s | 1.4% | 0.9% | 0.9% and 0.7% | 5.3% | 0.2 |
| **In the last 0.2 s** | **0.5%** | **0.15%** | **0.2% and 0.1%** | **3.4%** | **0.6** |
| In the last 0.15 s | 0.06% | 0.02% | 0.02% and 0% | 1.7% | 1.5 |

The first three columns try every pair on 60 trails. The last two are simulated players on 1,000 trails, from 4,100 to 5,000 m, and not Din's hands.

- **What it does not fix.** Swiping the wrong way first and the right way 0.15 seconds later loses that row either way.
- **What it touches.** [Check B](../PRD.md#what-the-build-needs-to-prove) says each legal swipe produces one action. Phase 3 promised that ["no valid second swipe is lost to an unfinished pose"](../PHASES.md#phase-3), and its review said that [early swipes wait their turn](phase-3.md). That is no longer so for an early jump or slide. Din approved the change on 25 December 2026, and the brief and the build guide now say so.
- **To switch it off,** set `Swipe Ahead` under **Challenge** to 1. Then every swipe waits, as before.

## Finish checks

| Check | Result |
| --- | --- |
| Every route is fair | Yes, for all that was tried. All 7,869 joins of two stretches from every lane, 100 long runs to about 6,400 m, and a reviewer's own search of 138,097 rows on 360 other trails that does not use the game's checker |
| The first 500 m | The same as before on 100,000 trails, in a reviewer's own count. Only the far end of a big log that reaches past 500 m can stand up to 5 cm further on |
| Each step is harder than the one before | Yes, in speed, time between rows, free lanes and swipes. A test holds it |
| Every row shows past the one before | Yes. All 7,974 pairs of rows that come up on 120,000 trails were drawn as close as they come. At worst 96% of a row shows, limit 95% |
| Obstacles are ready in time | Yes. At most 6 big logs at once, and 7 are ready now |
| The longest log fits its drawing | Yes. The longest on 6,000 trails is 25 m and the drawing reaches 28. A test holds it |
| The last moment beside a big log | 0.025 seconds to spare in the tightest of 216 places. A new test tries every tick there |
| Older saved runs end the same | Yes, under rules 8 to 11 |
| Three new saved runs | Seeds 53, 2603 and 105, to 1,132, 3,538 and 5,558 m |
| [Unity checks](../PHASES.md#unity-checks) | The scene tests pass in Unity: 182 pass and 17 more only save films and replays. Three of them changed after that run and pass again on their own. All 267 rule tests pass in Unity on `82a8456` in 35 minutes, with a faster checker that tries the same cases. `951aa64` added ten more. All 277 pass in .NET, and the coordinating session ran them in Unity too, where all 277 pass and none is skipped |
| Shaders | None changed. The list from the iPhone still fits |
| Simulator | The pilot ran seed 105 from start to tag on a simulated iPhone 17 Pro, 5,558 m in 477 seconds with six hits. The rows, the sign and the speed look right in seven pictures from 531 to 5,462 m. It says nothing about the speed of a real iPhone |
| iPhone | Din played it on 25 December 2026 without complaints. The measurements are not done yet. See [below](#on-the-iphone) |

### Changed limits

Filmed at 11, 12, 13 and 14 m/s first and looked at: run, slide, tail, tag and Luna. The poses hold at all four, and nothing comes apart. These limits then changed:

| Limit | Before | Now | Why |
| --- | --- | --- | --- |
| Luna's steps, compared with 8 m/s | 1.2 times | 1.26 | 1.25 at 13 m/s. Behind him only her head and back are in the picture |
| How sharply the tip of his tail changes speed, in a dodge to the left | 200 mm a frame | 210 | 203 mm at 13 m/s. It swings with his steps, and in the film it reads as one swing. Every other joint and move keeps 200, and each is now checked by itself |
| How far he drops in a frame, sliding off a log | 30 cm | 31 | 30.5 cm. It takes the same time as before, and a frame catches another moment of it |
| How often each foot is looked at | More than twice a step | At least twice | Faster steps are shorter |
| Obstacles stand out, 2.5 s ahead in the haze | Not looked at | 70%, a boulder 60% | New. The least is 75%. A boulder comes toward him, so in that picture it is 49.5 m away, about 2.9 s, and shows 63%. Closer in, where he has to read them, the limit is still 75% |
| How soon after a big log a branch is too soon, above 11 m/s | Not looked at | 1.02 s | New, for the check that the checker can say no. He is faster, so less time is enough. Up to 11 m/s it is still 1.05, and 1.10 for a log at every speed |
| Trails searched for a join of two stretches that was never tried | 3,000 to 1,100 m | 1,000 to 5,700 m | The new stretches come later, so each trail has to be longer. That is 1.7 times as many meters |
| Later boulders, 4,000 to 7,000 m | Not looked at | One in 13 s | New, measured 12.6. From 1,000 to 4,000 m the limit is still 12 |

No limit on what counts as fair changed.

## What the reviews found

Two independent reviews read the change, one from this session and one from the coordinating session. A second reader checked every finding.

- **No unfair row.** One reviewer wrote a player that sees, waits half a second and swipes. It found an answer to every row. On 12 trails it did so even with 0.83 seconds to react. The other review found 16,403 rows of 46 more trails fair.
- **Bad numbers in the settings** could break a trail without a word. They are refused now.
- **The check that every row shows past the one before** drew only the pairs of rows that come up on 60 trails. It now draws every pair found on 20,000 trails for each of six places. On 80,000 trails at most 3% more turn up.
- **The check for snapping joints** looked only at the worst joint, so his tail could hide a hand. The tip of the tail now counts by itself.
- **The limit for the haze** was as low for every obstacle as the boulder needs. The others have their own now.
- **Two spacing rules** had no test of their own: the time after a trunk or a boulder, and the time for two or three swipes. A new test holds them, and it fails when either rule is taken out.
- **Random swipes beside a big log** were tried only up to 11 m/s. Now up to 13. All 3,000 runs pass.
- **Three comments** called the rules number a phase. Rules 12 is this step, so Phase 12 has to use 13.

One rare thing is still open, and it is mostly not new. With random swipes beside a big log he sometimes comes down more than 18 cm in one tick, the limit of that test. A reviewer counted 5 cases in 60,000 runs at 8 to 11 m/s, at most 18.7 cm, and 7 in 60,000 at 13 m/s, at most 21.3. None of them cost a second hit. The 3,000 runs of the test itself have no such case.

**After that** the coordinating session read the finished step once more and found one mistake. When a jump or slide was already waiting and he then bumped into the side of a big log, a newer swipe could be dropped and the older one stayed. That was 40 of 100,255 random swipes. The newest wins now. A new test fails without the fix. Rules 8 to 11 and `Swipe Ahead` 1 play the same as before, compared tick by tick in 200 runs of each.

**The faster checker** goes on from rows it has played before. A second review found no difference in what it answers, but a gap in the tests: with that part switched off, every join and gap still passed. Now a test goes on from a fair start into eight kinds of unfair rows and wants the same answer as a check of the whole course. The tests of all joins and gaps also hold the exact number of lanes and moves they look at. With that part switched off, 25 tests fail.

Near big logs the game can also be wrong about when a move will end, because a bump or an edge changes how far he falls. That moves the 0.2 seconds for about 0.04% of random swipes.

## For Din to judge

1. **The early swipe.** Keep it, or let every swipe wait again?
2. **Top speed.** 13 m/s, or try 14? It is one number, but Luna's steps, the tail and the tag need another look at 14.
3. **500 m.** Is it a step or a wall? By the simulated player 57% of the runs that reach 500 m end before 1,000 m. Before it was 51%.
4. **So much jumping.** Late in a run the easiest way jumps in 70% of rows. Before it was 43%. Is that fun?
5. **5,000 m.** "Playable but hard to keep up" can only be felt by someone who gets there.

## On the iPhone

Nothing here ran on the phone yet. For this it needs:

| Step | Minutes with the phone |
| --- | --- |
| Install over the last build. Building takes about 10 more on the Mac | 2 |
| One fresh install in the test app with the whole first run | 4 |
| Ten minutes in the test app on seed 4, with a hit on every eighth row. It gets to 7,283 m, and the last three minutes are as hard as it gets | 11 |
| Din plays five to ten runs | 10 to 15 |

The ten minutes matter most. The graphics chip had little room left in Phase 11, and there are more obstacles in a minute now, though not more at once.

## Still open

- **Two early swipes** can still cost a row in 0.5% of all pairs or less.
- **How far players get** is a guess from a simulated player. Five to ten real scores would fix most of that.

## Reproduce

Run the [Unity checks](../PHASES.md#unity-checks) first. `Every_step_is_harder_than_the_one_before` prints the numbers of the steps. The film:

```sh
editor="/Applications/Unity/Hub/Editor/6000.7.1f1/Unity.app/Contents/MacOS/Unity"
mkdir -p .work/steps
OTTIE_SEED=2340 OTTIE_OUT="$PWD/.work/steps" "$editor" -batchmode -projectPath "$PWD/Game" -runTests -testPlatform PlayMode -testFilter OttieRun.Tests.Recording.Save_the_steps -logFile .work/steps.log
```

It saves 480 pictures for each step, named after the meters. The film puts them beside a list of the steps.
