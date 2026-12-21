# Ottie | Film character study

A still study of more realistic eyes, nose, whiskers and right hind paw. Din chose the film character direction on 21 December 2026 and has not reviewed the result. The approved model, rig, actions and USDZ are unchanged.

Every image shows the approved Ottie on the left and the study on the right, with the same camera and lights.

| [Portrait](../../Art/Review/Ottie-Film/Portrait.png) | [Eyes and nose](../../Art/Review/Ottie-Film/Eyes.png) |
| --- | --- |
| ![Portrait before and after](../../Art/Review/Ottie-Film/Portrait.png) | ![Eyes and nose before and after](../../Art/Review/Ottie-Film/Eyes.png) |
| **[Paw](../../Art/Review/Ottie-Film/Paw.png)** | **[Sole](../../Art/Review/Ottie-Film/Sole.png)** |
| ![Paw before and after](../../Art/Review/Ottie-Film/Paw.png) | ![Sole before and after](../../Art/Review/Ottie-Film/Sole.png) |

See also the [face](../../Art/Review/Ottie-Film/Face%20detail.png) and [chase view](../../Art/Review/Ottie-Film/Chase.png). To orbit the study, open [Ottie-Film-Study.blend](../../Art/Characters/Ottie-Film-Study.blend).

## What changed

- **Eyes.** A clear cornea bulges over a recessed iris and reflects the studio lights. Fleshy lids shade the ball and a thin wet line sits on the lower lid. One small painted catchlight per eye remains. Without it he looked dull at portrait size.
- **Nose.** Broader, with carved nostrils, a groove above the lip and pebbled leather.
- **Whiskers.** Eight fine whiskers grow from each side of the muzzle and droop past the cheeks.
- **Paw.** Four furred toes with webbing, blunt claws and raised pads. The approved foot has three toes. The [Storybook v2 sheet](../../Art/Concept/Ottie/04-storybook-v2.png) shows four toe pads.

## Limits

- This is a still. The new parts are not rigged, skinned or animated. The rig's blink, gaze and foot controls expect the approved parts.
- The clear cornea uses Cycles refraction. A phone version needs its own eye shader and has not been tested.
- The leg fur ends in a visible ledge above the new paw. A full version should blend the lengths up the shin.
- From the chase camera the paw is a small change. Fur breakup and the neck would matter more there and are outside this study.

## Reproduce

The builder refuses any source except the approved `Ottie.blend`. Renders go to `.work/film/`.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
"$B" --factory-startup -b Art/Characters/Ottie.blend --python-exit-code 1 -P Art/Tools/study_ottie_film.py -- build
"$B" --factory-startup -b Art/Characters/Ottie-Film-Study.blend --python-exit-code 1 -P Art/Tools/study_ottie_film.py -- check
"$B" --factory-startup -b Art/Characters/Ottie.blend --python-exit-code 1 -P Art/Tools/study_ottie_film.py -- render before 1200 40 Portrait 'Face detail' Chase 'Study eyes' 'Study paw' 'Study sole'
"$B" --factory-startup -b Art/Characters/Ottie-Film-Study.blend --python-exit-code 1 -P Art/Tools/study_ottie_film.py -- render after 1200 40 Portrait 'Face detail' Chase 'Study eyes' 'Study paw' 'Study sole'
```

Join each pair with FFmpeg's `hstack` filter.

The check found no contact between the new parts and the glasses. The corneas clear the frames by 37 mm. The pads meet the floor within 0.3 mm. Two builds produced the same geometry and hairs. The study has 453,101 hairs, compared with 405,399 in the approved model.
