# Ottie Run | First playable

MVP plan of 20 December 2026. Din accepted it on 25 December 2026, with the [first complete version](WORK_LEDGER.md#2026-12-25--version-010-the-first-complete-and-playable-game) of the game.

**One more run should feel worth it at the same speed.** Ottie runs through a magical forest. You read a gap, dodge a tree, clear a log and see how far you can get. The first build tests movement, obstacle readability and the appeal of the chase.

## Scope from Din

An original 3D endless runner for iOS, made in Unity with Blender characters. Simplify [Ottie's original design](RESEARCH.md#otties-likeness) for a small moving figure. Use [the reference study](RESEARCH.md) for movement and art principles. Luna is a black panther inspired by Din's cat.

Keep speed and challenge steady in the first build. On 24 December 2026 Din chose a [rising pace, rolling boulders and big logs to run on](reviews/phase-8.md) for the next one, and approved the look of [strawberries to collect and three powerups](reviews/powerups.md) to build after them. Save other powerups, special actions, other special effects, TestFlight and distribution for later. The plan also leaves out currency, upgrades, missions, accounts, online services and additional biomes to isolate the running game.

## Din's interview decisions

| Decision | First build |
| --- | --- |
| Basic movement | Swipe left or right to dodge, up to jump logs, down to slide under branches. |
| Chase | Luna closes in on the first hit. A second hit before recovery ends the run. A clean stretch lets Ottie pull away. |
| Gait | Upright, short springy steps with a swinging tail. Keep the round glasses, warm brown coat, cream cheeks and toothy grin. |
| Forest | Sunlit storybook grove with honey-colored paths, giant mushrooms and arching roots. |

## Art reviews before gameplay

Din wants to finish Ottie in Blender before starting the forest. [Phase 1](PHASES.md#phase-1) covers his design, editable model, materials, textures, still renders, rig, skinning and animation. [Phase 2](PHASES.md#phase-2) covers the 3D forest, including reusable scenery, obstacles and a connected trail at Ottie's scale. Review each in Blender before moving on. [Phase 3](PHASES.md#phase-3) starts the Unity prototype. Luna and Unity animation integration come in [Phase 5](PHASES.md#phase-5).

## A first run

The following defaults flesh out the interview choices. Start on iPhone in portrait, use three lanes and score by distance.

1. **Ready.** Ottie looks over a shoulder at Luna. The player sees the grin and glasses. One tap starts the run. The view settles behind Ottie before the first obstacle.
2. **Run.** Three worn routes share one wide trail. Forward motion is automatic. One thumb is enough. Distance in meters and a pause control stay at the top of the portrait screen. Leave the lane ahead and the thumb area clear.
3. **Read.** A standing trunk blocks its lane. A horizontal log has room above it. A low branch has clear daylight underneath. A [boulder](reviews/phase-10.md) rolls toward him and can only be dodged. Ordinary bushes stay off the playable path until a distinct hazardous shape is proven. The forest alternates between open glades and root tunnels at the same pace.
4. **Recover.** After a hit, Ottie stumbles past the obstacle and Luna's ears and shoulders appear at the bottom of the screen. Keep steering available. A clean stretch sends Luna back out of frame. A second hit while she's near earns a playful paw tap.
5. **Retry.** Show distance, local best and a single retry action. Start immediately in a safe center lane. Pause or leaving the app freezes the run until an explicit resume.

## What the build needs to prove

| ID | Observable check |
| --- | --- |
| A | On an iPhone, a new player starts, moves, pauses, resumes, loses and retries without a network connection. No forced menu or repeat intro between runs. |
| B | Each legal swipe produces one action. The one exception, approved by Din on 25 December 2026, is a [jump or slide swiped too early](reviews/harder-runs.md#a-swipe-too-early) during another one, which does nothing. Two quick lateral swipes can cross two lanes. A dodge during either a jump or a slide works. An outward swipe at the edge stays in bounds. |
| C | Every allowed pair of sections has a reachable safe route with time to react. Test the joins and long generated sequences. Speed, spacing policy and pattern selection weights stay fixed in the first build. The [rising pace](reviews/phase-8.md#starting-values) must pass the same check at every speed. |
| D | Each obstacle row can count only once. A clean stretch restores safety. Two mistakes in separate rows within the chase window trigger exactly one catch. Ten retries reset distance and chase state. Best distance survives a relaunch. |
| E | At gameplay size, a reviewer recognizes Ottie from behind and identifies the safe response to every obstacle before contact. Repeat with Luna close. Neither foliage nor characters hide a required choice. |
| F | A local iOS build runs for ten minutes on a named iPhone without a broken join, crash or continually growing object count. Record frame timing, device and OS. Target 60 fps, subject to on-device evidence. |

These are proposed checks for the selected mechanics. Only Din accepts the result. See the [implementation plan](PLAN.md) and [build guide](PHASES.md).
