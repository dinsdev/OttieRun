# Ottie | Film character study

A still study of a more realistic Ottie. Din approved the direction on 21 December 2026 after seeing the face and right hind paw. The other paws, neck and layered fur followed and await review. The approved model, rig, actions and USDZ are unchanged.

Every image shows the approved Ottie on the left and the study on the right, with the same camera and lights.

| [Portrait](../../Art/Review/Ottie-Film/Portrait.png) | [Eyes and nose](../../Art/Review/Ottie-Film/Eyes.png) |
| --- | --- |
| ![Portrait before and after](../../Art/Review/Ottie-Film/Portrait.png) | ![Eyes and nose before and after](../../Art/Review/Ottie-Film/Eyes.png) |
| **[Paw](../../Art/Review/Ottie-Film/Paw.png)** | **[Sole](../../Art/Review/Ottie-Film/Sole.png)** |
| ![Paw before and after](../../Art/Review/Ottie-Film/Paw.png) | ![Sole before and after](../../Art/Review/Ottie-Film/Sole.png) |
| **[Chase](../../Art/Review/Ottie-Film/Chase.png)** | **[Hand](../../Art/Review/Ottie-Film/Hand.png)** |
| ![Chase view before and after](../../Art/Review/Ottie-Film/Chase.png) | ![Hand before and after](../../Art/Review/Ottie-Film/Hand.png) |

See also the [face](../../Art/Review/Ottie-Film/Face%20detail.png), [profile](../../Art/Review/Ottie-Film/Profile.png), [neck](../../Art/Review/Ottie-Film/Neck.png) and [back](../../Art/Review/Ottie-Film/Back.png). To orbit the study, open [Ottie-Film-Study.blend](../../Art/Characters/Ottie-Film-Study.blend).

## What changed

- **Eyes.** A clear cornea bulges over a recessed iris and reflects the studio lights. Fleshy lids shade the ball and a thin wet line sits on the lower lid. One small painted catchlight per eye remains. Without it he looked dull at portrait size.
- **Nose.** Broader, with carved nostrils, a groove above the lip and pebbled leather.
- **Whiskers.** Eight fine whiskers grow from each side of the muzzle and droop past the cheeks.
- **Hind paws.** Four furred toes with webbing, blunt claws and raised pads. The approved feet have three toes. The [Storybook v2 sheet](../../Art/Concept/Ottie/04-storybook-v2.png) shows four toe pads.
- **Hands.** Three chubby fingers and a thumb with pads and small claws replace the mittens, following the same sheet.
- **Neck.** About 38 mm wider on each side at the collar. The coat now runs into the head without the hard step.
- **Fur.** Pale underfur sits below the approved coat and sparse dark guard hairs sit above it. Tips gather in clumps. Neighboring hairs trade colors at the bib and collar, so the markings meet hair by hair. The cheeks feather out and the crown keeps its sweep.
- **Nape.** The sculpted tufts looked like fingers from the side. They now sit flush, and the cream V is a marking in the fur.

## Limits

- This is a still. The new parts are not rigged, skinned or animated. The rig's blink, gaze, hand and foot controls expect the approved parts, and the wider neck and longer fingers need new contact checks.
- The clear cornea uses Cycles refraction and the coat has 728,661 hairs. Neither is a phone asset. The iPhone version needs its own eye shader and a lighter coat, and has not been tested.
- The file is 94 MB. GitHub rejects files over 100 MB, so more hair would need Git LFS or a smaller coat.

## Reproduce

The builder refuses any source except the approved `Ottie.blend`. Renders go to `.work/film/`.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
"$B" --factory-startup -b Art/Characters/Ottie.blend --python-exit-code 1 -P Art/Tools/study_ottie_film.py -- build
"$B" --factory-startup -b Art/Characters/Ottie-Film-Study.blend --python-exit-code 1 -P Art/Tools/study_ottie_film.py -- check
"$B" --factory-startup -b Art/Characters/Ottie.blend --python-exit-code 1 -P Art/Tools/study_ottie_film.py -- render before 1200 32 Portrait 'Face detail' Chase Profile 'Study eyes' 'Study paw' 'Study sole' 'Study hand' 'Study neck' 'Study back'
"$B" --factory-startup -b Art/Characters/Ottie-Film-Study.blend --python-exit-code 1 -P Art/Tools/study_ottie_film.py -- render after 1200 32 Portrait 'Face detail' Chase Profile 'Study eyes' 'Study paw' 'Study sole' 'Study hand' 'Study neck' 'Study back'
```

Join each pair with FFmpeg's `hstack` filter.

The check found no contact between the glasses and the new face parts, or between the body mesh and the finger, thumb and palm details. The corneas clear the frames by 37 mm. The pads meet the floor within 0.3 mm. Two builds produced the same geometry and hairs. The approved model has 405,399 hairs.
