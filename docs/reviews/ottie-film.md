# Ottie | Film character

**Din made this the default Ottie on 21 December 2026.** He lives in [Ottie.blend](../../Art/Characters/Ottie.blend), and the grove links him from there. The original is kept as [Ottie-Storybook.blend](../../Art/Characters/Ottie-Storybook.blend). The rig and all eleven actions still use that original.

Every image shows the Storybook Ottie on the left and the film character on the right, with the same camera and lights.

| [Portrait](../../Art/Review/Ottie-Film/Portrait.png) | [Eyes and nose](../../Art/Review/Ottie-Film/Eyes.png) |
| --- | --- |
| ![Portrait before and after](../../Art/Review/Ottie-Film/Portrait.png) | ![Eyes and nose before and after](../../Art/Review/Ottie-Film/Eyes.png) |
| **[Paw](../../Art/Review/Ottie-Film/Paw.png)** | **[Sole](../../Art/Review/Ottie-Film/Sole.png)** |
| ![Paw before and after](../../Art/Review/Ottie-Film/Paw.png) | ![Sole before and after](../../Art/Review/Ottie-Film/Sole.png) |
| **[Chase](../../Art/Review/Ottie-Film/Chase.png)** | **[Hand](../../Art/Review/Ottie-Film/Hand.png)** |
| ![Chase view before and after](../../Art/Review/Ottie-Film/Chase.png) | ![Hand before and after](../../Art/Review/Ottie-Film/Hand.png) |

See also the [face](../../Art/Review/Ottie-Film/Face%20detail.png), [profile](../../Art/Review/Ottie-Film/Profile.png), [neck](../../Art/Review/Ottie-Film/Neck.png) and [back](../../Art/Review/Ottie-Film/Back.png). To turn him around, open [Ottie.blend](../../Art/Characters/Ottie.blend) or press Space on [Ottie.usdz](../../Art/Characters/Ottie.usdz) in Finder.

## What changed

- **Eyes.** A clear cornea bulges over a recessed iris and reflects the studio lights. Fleshy lids shade the ball and a thin wet line sits on the lower lid. One small painted catchlight per eye remains. Without it he looked dull at portrait size.
- **Nose.** Broader, with carved nostrils, a groove above the lip and pebbled leather.
- **Whiskers.** Eight fine whiskers grow from each side of the muzzle and droop past the cheeks.
- **Hind paws.** Four furred toes with webbing, blunt claws and raised pads. The Storybook feet have three toes. The [Storybook v2 sheet](../../Art/Concept/Ottie/04-storybook-v2.png) shows four toe pads.
- **Hands.** Three chubby fingers and a thumb with pads and small claws replace the mittens, following the same sheet.
- **Neck.** About 38 mm wider on each side at the collar. The coat now runs into the head without the hard step.
- **Fur.** Pale underfur sits below the original coat and sparse dark guard hairs sit above it. Tips gather in clumps. Neighboring hairs trade colors at the bib and collar, so the markings meet hair by hair. The cheeks feather out and the crown keeps its sweep.
- **Nape.** The sculpted tufts looked like fingers from the side. They now sit flush, and the cream V is a marking in the fur.

## Limits

- This is a still. The new parts are not rigged, skinned or animated. The rig's blink, gaze, hand and foot controls expect the Storybook parts, and the wider neck and longer fingers need new contact checks.
- The clear cornea uses Cycles refraction and the coat has 729,106 hairs. Neither is a phone asset. The [iPhone test](ottie-phone.md) has a lighter coat and its own eye shader.
- The USDZ leaves out the clear corneas because Blender exports them as opaque. The iris and white carry the shine there instead.
- The file is 93 MB. GitHub rejects files over 100 MB, so more hair would need Git LFS or a smaller coat.

## Measurements

One Blender unit equals one meter. The origin sits between the feet, forward is −Y and up is +Z.

| Property | Value |
| --- | --- |
| Mesh height | 1.174 m |
| Conservative size including hairs | 0.928 m wide, 1.056 m deep, 1.195 m tall |
| Feet | Both soles at Z = 0 |

## Verification

Checked in Blender 5.2.2 on 21 December 2026.

| Test | Result |
| --- | --- |
| Model | 118 closed meshes with no self-intersections or loose parts. All 729,106 hairs are rooted. Both soles touch Z = 0. The turntable margin is at least 4.0%. |
| Face | Corneas clear the frames by 37 mm. All 16 whiskers start in the muzzle and miss the glasses. |
| Rebuild | A draft and the published file gave the same geometry digest, `639307d039737f9e`. |
| Grove | One linked file and 21 packed maps. Framing, contact and 38,961 sightline checks passed in all three lanes. |
| USDZ | Strict ARKit validation passed. All 30 maps and 42,146 hairs survived reimport, and both irises are visible from the front. |
| Original | The Storybook model passes the same model check. Its rig passes both rig checks. |

The model check changed to fit him. Hairs on the paws and lids are exempt from the painted map test because those parts have no painted maps. Whiskers have their own test. The USDZ check gained a visible iris test after a draft exported with blank white eyes and passed everything else.

The [iPhone test](ottie-phone.md) uses a lighter version of him. Not tested: Finder Quick Look. The command line thumbnailer hung on both the old and new USDZ.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
O=Art/Characters/Ottie.blend
"$B" --factory-startup -b "$O" --python-exit-code 1 -P Art/Tools/check_ottie.py
"$B" --factory-startup -b "$O" --python-exit-code 1 -P Art/Tools/build_ottie_film.py -- check
"$B" --factory-startup -b --python-exit-code 1 -P Art/Tools/check_ottie.py -- usdz
usdchecker --arkit --strict Art/Characters/Ottie.usdz
```

## Reproduce

The [builder](../../Art/Tools/build_ottie_film.py) starts from the Storybook model. `build` writes a draft to `.work/Ottie.blend`. `publish` replaces the default, including any later manual edits. Renders go to `.work/film/`.

```sh
B=/Applications/Blender.app/Contents/MacOS/Blender
"$B" --factory-startup -b Art/Characters/Ottie-Storybook.blend --python-exit-code 1 -P Art/Tools/build_ottie_film.py -- build
"$B" --factory-startup -b Art/Characters/Ottie.blend --python-exit-code 1 -P Art/Tools/export_ottie.py
"$B" --factory-startup -b Art/Characters/Ottie-Storybook.blend --python-exit-code 1 -P Art/Tools/build_ottie_film.py -- render before 1200 32 Portrait 'Face detail' Chase Profile 'Study eyes' 'Study paw' 'Study sole' 'Study hand' 'Study neck' 'Study back'
"$B" --factory-startup -b Art/Characters/Ottie.blend --python-exit-code 1 -P Art/Tools/build_ottie_film.py -- render after 1200 32 Portrait 'Face detail' Chase Profile 'Study eyes' 'Study paw' 'Study sole' 'Study hand' 'Study neck' 'Study back'
```

Join each pair with FFmpeg's `hstack` filter.
