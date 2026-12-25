# Ottie Run design

How the game looks outside the run itself. Build [Phase 7](PHASES.md#phase-7) from this page and the pictures it links. If a picture and this page disagree, ask Din. He approved this design on 24 December 2026.

## The idea

Everything the player reads is a real thing in the grove: carved wood, moss, daisies, honey and Luna's paw print. There are no flat panels, no floating cards and no big buttons. The one exception is the plain white line that says what a tap does.

- **Signs hold facts.** The name, the distance, the best and what just happened.
- **Words on wood are engraved.** They are cut into the sign, never printed or stuck on top. [How it looks](#engraved-words).
- **White words hold the action.** One line on the path, at most one per screen.
- **Decoration means something.** Honey marks progress and a new best. The paw print belongs to Luna. More daisies bloom for a new best.
- **Ottie and Luna stay visible.** Nothing covers them or the next obstacle.

## Screens

| Screen | Picture | Words | Status |
| --- | --- | --- | --- |
| App icon | [Every style](../Art/Concept/Icon/06-all-styles.png) | None | Approved |
| Splash | [The chase alone](../Art/Concept/Splash/01-chase-alone.png) | None | Approved |
| Loading | [Honey bar](../Art/Concept/Loading/08-chase-honey.mp4) | Loading | Approved |
| Opening | [Trail sign](../Art/Concept/Opening/04-trail-sign-tap.png), [pulse](../Art/Concept/Opening/04-trail-sign-tap.mp4) | Ottie Run, Best 240 m, Tap to run | Approved |
| During a run | [Small carved signs](../Art/Concept/HUD/04-carved-grove-small.png) | 107 m, Best 240 m | Approved |
| Paused | [Resting sign](../Art/Concept/Pause/01-resting-sign.png) | Paused, 78 m, Tap to keep running | Approved |
| Game over | [Paw print](../Art/Concept/GameOver/04-paw-print-refined.png) | Tag! Luna got you, 131 m, Best 240 m, Tap to run again | Approved |
| New best | [Paw print with honey](../Art/Concept/GameOver/05-paw-print-new-best.png) | Tag! Luna got you, 252 m, New best!, Tap to run again | Approved |
| Settings button | [Opening](../Art/Concept/Settings/01-opening-button.png), [paused](../Art/Concept/Settings/03-paused-button.png) | None | Approved |
| Settings | [Over the opening](../Art/Concept/Settings/02-opening-settings.png), [over a paused run](../Art/Concept/Settings/04-paused-settings.png) | Settings, Music, Sounds, Vibration, Tap to go back | Approved |

Hide "Best" until there is one. The [settings rules](reviews/phase-8.md#settings) say how the button and switches work.

## Colors

Read from the approved pictures, so treat them as starting points for flat parts and for checking painted parts.

| Name | Color | Use |
| --- | --- | --- |
| `wood` | `#FCC974` | Face of every sign |
| `carved` | `#4A1B01` | Floor of the engraved letters, about 9.5 to 1 against `wood` |
| `carved-shade` | `#240B00` | Shadow the upper edge drops into the cut |
| `wood-light` | `#FFF0C8` | Light caught by the wood just below the cut |
| `bark` | `#5D3208`, from `#452202` to `#9E5D22` | Rim of every sign and the honey branch |
| `honey` | `#FCB00C`, from `#E68903` to `#FFCE2A` | Loading bar and new best digits only |
| `moss` | `#869F03`, from `#586E01` to `#C2D817` | Top edge of large signs, one tuft on the bar |
| `leaf` | `#89B408`, from `#598502` to `#B4D727` | Leaves beside a daisy |
| `petal` | `#FBF0D9` | Daisies, with a `#F8B208` center |
| `paw` | `#322650` | Luna's paw print only |
| `words` | White at 90 percent | Loading and tap lines |

## Type

**Lilita One** for everything. It is a free font under the Open Font License. The font and its `OFL.txt` came over from Din's SuperOttie project and replaced Bricolage Grotesque in [Phase 7](reviews/phase-7.md).

### Engraved words

Din's rule: "The words have to look engraved into the wood as well!" It covers every word and number on every sign, including the distance as it counts up. A letter is a groove cut into the board:

1. **Shadow inside the top and left edges**, darkest right at the edge. Light comes from the upper left, so the wall there drops a shadow into the cut.
2. **Light along the bottom and right**, on the lower wall and on the thin rim of wood just outside it.
3. **Wood grain on the floor of the cut**, darker than the face and running the same way.
4. **Slightly rounded corners**, as if a chisel made them.

Depth grows with the size of the letter. On the smallest line, "Best" during a run, keep the shadow and the lit rim even if the grain is too fine to see. Never use flat brown text, an outline, a glow or a drop shadow. They make the letter sit on top of the wood.

[This test](../Art/Concept/Pause/04-lilita-one-test.png) compares the approved pictures with Lilita One engraved this way, on the paused sign and the run sign. The painted words match no font exactly, and anything with a number must be live text. "Ottie Run" never changes, so it can stay as painted art.

**How it is built.** [build_ui_letters.py](../Art/Tools/build_ui_letters.py) draws each letter and digit once as an engraved picture, and the game places them side by side as the number changes. Plain styled text has no inner shadow and will not pass this rule.

Two things are not engraved. The new best distance is honey filling the cut, so it keeps the dark edge around it. The white tap and loading lines sit on the path, not on wood.

### Sizes

Points on a 402 point wide iPhone.

| Text | Size | Four digits |
| --- | --- | --- |
| Result distance | 92 | 82 |
| Paused | 75 | |
| Distance during a run | 43 | 36 |
| New best! | 40 | |
| Distance on the paused sign | 39 | 39 |
| Best on the result sign | 30 | 30 |
| Tag! Luna got you | 27 | |
| Tap lines | 25 | |
| Loading | 24 | |
| Best on the opening arrow | 22 | 21 |
| Best during a run | 19 | 19 |

The pictures show "Best" during a run at 16 and the tap lines fading to 54 percent. Din asked for a larger tag and a brighter line on 24 December 2026.

Write the space and the "m" at the same size as the number. Change size only between runs of three and four digits, never while a digit rolls over within them.

## Layout

Sizes and positions are points on a 402 by 874 point iPhone, including moss and leaves.

| Part | Width by height | Position |
| --- | --- | --- |
| Opening sign | 355 by 199 | Starts 92 from the top. The arrow is 148 by 54 |
| Paused sign | 321 by 203 | Centered, starts 89 from the top |
| Result sign | 334 by 241 | Centered. The moss starts 57 from the top, the wood below the Dynamic Island |
| Distance sign | 155 by 76, with a 124 by 33 tag | 33 from the left, starts 103 from the top |
| Strawberries during a run | A second tag, 117 by 33 | 39 below the first tag. Without a best, it hangs in the first tag's place |
| Strawberries on the result sign | A tag of 201 by 32 | Centered under the sign, on two vines |
| Pause button | 44 by 44 | 36 from the right, starts 121 from the top |
| Honey bar | 310 wide | Centered, near the bottom. "Loading" sits just above |
| Tap to run | One line | 115 from the bottom |
| Tap to keep running | One line | 317 from the bottom, on the path ahead of Ottie |
| Tap to run again | One line | 44 from the bottom, above the home indicator |

- **Other iPhones.** Scale with the screen's width. Measure from the safe area at the top and bottom, not the edge of the glass. The game's panel is 402 points wide, so these numbers can be used as they are.
- **Hanging vines.** They come from the top edge and pass beside the Dynamic Island, never behind it.
- **Touch.** The pause picture is already 44 points. Make its touch area larger. Give the rest of the screen to the main action where a tap anywhere works.

## Shapes

- A sign is one soft, slightly uneven board with a thick rope of bark around it. No perfect rectangles or pills.
- Moss grows along the top edge only. A small sign gets a little, a large one gets more.
- One daisy with leaves on one corner. A new best gets more.
- The pause button is a slice of the same log with two carved bars.
- Light comes from the upper left, matching the grove. Each sign has one soft shadow.
- The opening sign stands in the grove and must share its light. The other signs sit on the screen, above the grove.

## Motion

| Moment | Motion |
| --- | --- |
| Launch | Splash, then the word and empty bar fade in over 0.2 s |
| Loading | Honey fills in 2 s with a soft start and end, and a rounded front |
| Loading to opening | The word and bar fade out in 0.15 s, the pictures cross in 0.35 s, then "Tap to run" fades in over 0.5 s |
| Tap lines | White eases from 90 to 75 percent and back every 3.5 s |
| Resuming | A tap anywhere starts a 3, 2, 1 count, 0.65 s each, then the run moves again |
| Tag | On a tall iPhone the view turns up to 3 degrees toward a side lane, so Ottie's whole tail shows |
| Luna close behind | Her ears and paws rise over the distance sign, then drop when she falls back |

[Phase 7](reviews/phase-7.md) built all of it, and Din approved it on 24 December 2026. Retry must stay as quick as it is now.

**Reduce Motion.** Keep tap lines solid at 90 percent. Swap signs without movement. Keep the honey filling, since it shows progress. The game reads this setting live.

## Launch

[The whole launch in 7 seconds](../Art/Concept/Splash/02-launch.mp4) and [its steps](../Art/Concept/Splash/03-steps.png). The opening is held longer to show the pulse.

- **Splash.** The loading picture without the word or the bar. iOS shows it as a still while the game starts, so the loading screen can appear in exactly the same place. No name or logo, as [Apple asks](https://developer.apple.com/design/human-interface-guidelines/launching).
- **Same crop.** The splash and the loading screen must fill the screen the same way on every iPhone, or the picture will jump.
- **Honest bar.** The honey follows the 2 seconds. If the game needs longer, it waits near the end. It never goes backward, and it reaches the end just as the screen changes.
- **Sharper art.** The picture is 898 pixels wide. An iPhone 17 Pro is 1206 and a Pro Max is wider, so it needs a larger version.

## App icon

[Ottie.icon](../Art/Concept/Icon/Ottie.icon/icon.json) is one Icon Composer file with every style. [How it was made](../Art/Concept/Icon/prompts.md#the-grin-in-every-iphone-style).

- **Default.** Ottie in front of a soft sunny forest.
- **Dark.** The same forest at night. Ottie is a little dimmer.
- **Clear and tinted.** Ottie in grey with no forest, so the wallpaper or the chosen color shows.

## Writing

Short, warm and plain. Sentence case. No full stops on signs. Say "Tag! Luna got you", never "Game over" or "You lose". Distance is a whole number, a space and "m".

## Check when building

- **Engraving at real size.** On the iPhone, every sign must still read as cut into the wood, in full sun and under the roots, and while the distance is changing.
- **White words in full sun.** On the bare path they measured only 1.7 to 1 at the brightest spot and 3.1 to 1 at the middle value, before the shadow. The pictures rely on leaf shade that the game may not have there. Add shade or a stronger shadow before making the words any larger.
- **Accidental taps.** A tap or swipe made just as Luna catches Ottie must not skip the result.
- **Obstacles behind words.** "Tap to keep running" can land on a stump at some moments.
- **Sizes.** The narrowest and widest iPhones, and one without a Dynamic Island.
- **Speed.** The iPhone's frame times stay within the Phase 6 result.

## Still open

- The 3, 2, 1 count was built without an approved picture: a slice of log with the number carved in, where the paused sign was. It is in the [Phase 7 review](reviews/phase-7.md#every-size), which Din approved.
- The layout table and the picture disagree about the [result sign](reviews/phase-7.md#where-it-differs). The game follows the picture, and Din approved Phase 7 that way.
- The two strawberry tags came with [Phase 12](PHASES.md#phase-12). The one during a run follows [this picture](../Art/Concept/Powerups/07-game-fireflies.png). The one on the result sign has no approved picture, so it is a proposal for Din.
- [Sound](reviews/sound.md) has a design of its own, still open.
