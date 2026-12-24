# Luna's crouch, bound and tag

**Approved by Din on 23 December 2026.** This covers her crouch, bound and tag. Her look, coat, idle and run were [approved](phase-5.md) earlier the same day and have not changed. The Unity work in Phase 5 is still open.

[Watch the film](../../Art/Review/Luna/Moves.mp4). The three moves also have their own clips: [crouch](../../Art/Review/Luna/Crouch.mp4), [bound](../../Art/Review/Luna/Bound.mp4) and [tag](../../Art/Review/Luna/Tag.mp4). All five of her actions are in [Luna.blend](../../Art/Characters/Luna.blend). None of this is in the game yet.

## What to look for

1. **Crouch.** She stretches low onto her forearms with her rump up, as on the [approved sheet](../../Art/Concept/Luna/04-velvet-v2.png). Her head stays still while the wiggle speeds up. She stops dead, then smirks before she blinks.
2. **Bound.** She sinks before she springs. The leap is long and low, and she should run on without a hitch.
3. **The pat.** It is soft. Ottie's shoulder drops because she touches it.
4. **All innocence.** She waves with her pads showing, looks up and away, strolls closer, then turns back to him with a one-sided smirk.
5. **From behind.** The game shows this view. Both of them and the pat should be easy to read.

![Eight moments of the crouch](../../Art/Review/Luna/Crouch-strip.png)

![Eight moments of the bound and the first stride](../../Art/Review/Luna/Bound-strip.png)

![Eight moments of the tag with Ottie](../../Art/Review/Luna/Tag-strip.png)

## Timing

All at 60 fps. The clips play in place and her root never moves. `clip().path` in each script holds the way she travels over the ground.

| Action | Frames | Plays from | Runs into |
| --- | --- | --- | --- |
| Crouch | 1 to 240, four seconds | Itself. Frame 241 repeats frame 1. | Itself or Bound, both on frame 1 |
| Bound | 1 to 57, just under a second | Crouch frame 1 | Run frame 1 |
| Tag | 1 to 184, three seconds | Run frame 1 | Idle frame 1 |

- **Bound** covers 5.02 m. Her hind paws leave the ground by frame 22 and she reaches 8 m/s on frame 24. The leap itself is 2.53 m.
- **Tag** touches Ottie on frame 22, which is frame 1 of his own Tag. Start his 21 frames after hers. Both end together.
- **Tag** starts 2.30 m straight behind him. It ends 0.63 m behind him and 0.66 m to his right, turned 25 degrees toward him.

## Checks

Blender 5.2.2 ran [these checks](../../Art/Tools/check_luna_moves.py) on fresh builds without the coat.

| Check | Result |
| --- | --- |
| Joins | The skin meets the next action within 0.1 mm, with matching speed. |
| Contacts | A planted paw slips at most 2.9 mm. Nothing sinks more than 1 mm into the ground. |
| Clearance | Her paws, belly, head and tail never cross each other. |
| Reach | No leg stretches past 1.10 times its length, and no knee or elbow snaps. |
| The pat | Her pads meet his shoulder within 0.3 mm and follow it down for three frames. The paw presses in 7 mm at most. |
| Ottie | She never passes through him. Her face stays at least 59 mm away. |
| Coat | Every hair keeps its root and length in 17 poses across the new moves. |
| Approved work | Every key of the idle and run matches the approved model. Her skin is unchanged at 60 moments of the two. |

Her rig gained one correction. When she lies on her forearms, the back of a front paw used to pinch into a thorn. The heel and main pad now tuck in. It starts at 43 degrees of wrist fold, and the idle and run stay below that.

## Known flaws

Din has watched the film. Before that, the moves were judged only from still frames, measurements and a fresh review of each move.

- **One side only.** She tags Ottie's right shoulder. In the right lane the game puts her on his left, so both of them need a mirrored version.
- **Start of the bound.** It joins the crouch only on frame 1. If the player taps in the middle of the wiggle, the game has to blend or wait.
- **Speed.** To cover 2.30 m before the pat she peaks at 16.9 m/s. A closer start in the game would lower that.
- **The pat in the air.** No paw is on the ground for the first moment of the pat. It is the end of her last bound.
- **Where the pat lands.** Her pads meet the top of his shoulder, close to his neck. In the slow close-up it looks more like a tap on the neck.
- **Heels.** Paused on a frame, a tiny hook shows at the inner heel of her far front paw in the crouch, and a small point at a folding front heel in the run.
- **From behind and to the right.** She hides part of Ottie and most of her raised paw. From straight behind both are clear.
- **Bound.** Her chest and hips fold together only a little before the spring. In slow motion the middle of the leap is its calmest part.
- **Crouch.** Her body is nearly still for about ten frames where the loop repeats. A small dark notch shows between haunch and flank at the widest wiggle, only from behind.
- **Blink.** A pale sliver of a few pixels shows at the inner corner of her right eye when it is half closed.
- **Unity.** None of this has been exported. The new heel correction must be baked with her other shapes.

## Reproduce

Run from the project root. The steps before the film take a few minutes in total. The film has 1,523 pictures and takes about two hours on this Mac. It picks up where it stopped if interrupted. Run no more than two renders at once, because three ran out of graphics memory.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
RIG=.work/luna/rig/Luna-Rig.blend
"$B" --factory-startup -b --python-exit-code 1 -P Art/Tools/build_luna.py -- build
"$B" --factory-startup -b --python-exit-code 1 -P Art/Tools/build_luna_rig.py
for move in Crouch Bound Tag; do
  script=luna_$(echo $move | tr A-Z a-z)
  "$B" --factory-startup -b --python-exit-code 1 -P Art/Tools/$script.py -- $RIG .work/luna/moves/$move.blend
  "$B" --factory-startup -b --python-exit-code 1 -P Art/Tools/check_luna_moves.py -- .work/luna/moves/$move.blend $script
done
"$B" --factory-startup -b --python-exit-code 1 -P Art/Tools/build_luna_animation.py
"$B" --factory-startup -b .work/luna/film/Luna-Animation.blend --python-exit-code 1 -P Art/Tools/render_luna_moves.py
python3 Art/Tools/review_luna_moves.py
```
