# Sound prompts

Din chose the **Woodland caper** style on 24 December 2026: plucked strings, marimba and clarinet. Codex makes the audio with its Sound tool. New generations will vary.

## The tune

One tune in two versions that play together in the game. The game swaps which one is heard, so both need the same tempo, key and length.

- **Tempo:** 150 beats per minute. Ottie's full stride takes 0.4 seconds at 8 m/s, which is one beat.
- **Length:** 32 bars of 4/4, 51.2 seconds. Each clip is made two bars longer, 54.4 seconds, to leave room for a clean cut.
- **Order:** make the calm version first. Continue that clip into the chase version with `extend_audio`, so it keeps the tempo, key and melody.

### Calm version

```text
Instrumental video game music for a cheerful woodland runner starring a small bespectacled otter. Exactly 150 BPM, steady 4/4, D major, no tempo changes. A sneaky, funny, light-footed caper with a short hummable melody of four bars that returns often. Pizzicato strings bounce on the beat, a warm wooden marimba plays the melody, and a playful clarinet answers it. Light hand percussion: soft shaker, woodblock and finger snaps. Upright bass plucks simple roots. Close, dry, cozy, small acoustic ensemble with plenty of space. The groove starts at full strength on the very first beat with no introduction, keeps an even level throughout, and never ends, fades or slows, so it can loop. No vocals, no drum kit, no synthesizers, no orchestral swells, no risers, no cymbal crashes, no sound effects.
```

### Chase version

Continue the calm clip.

```text
Continue the same woodland caper without a break: exactly 150 BPM, steady 4/4, the same key and the same four-bar melody, played by the same pizzicato strings, marimba and clarinet. A big playful black panther is now right behind the otter, so the same band plays with much more urgency from the very first beat. Pizzicato strings race in eighth notes, low cellos and a bass clarinet growl a creeping three-note motif underneath, and driving low hand drums and taiko push every beat. The marimba melody turns nervous and quick, with the harmony leaning minor. Mischievous and breathless, never horror. Full strength from the first beat, an even level throughout, no introduction, no ending, no fade and no slowing, so it can loop. No vocals, no drum kit, no synthesizers, no risers, no cymbal crashes, no sound effects.
```

### Takes

Codex CLI 0.177.1 made two takes on 24 December 2026, with Din's approval. Take A uses seed 1501 and take B seed 2702. Every clip came out at 150 beats per minute.

| Take | Calm key | Chase key | Calm and chase beats |
| --- | --- | --- | --- |
| A | D major | Unclear, closest to F minor | Line up |
| B | D major | D major at first, then less clear | Line up most closely |

The keys and beats are measured, not heard. The sound files stay out of Git until Din picks a take.

## Short pieces of music

Made after Din picks a take of the tune, because they have to match it.

| Piece | Seconds | Prompt |
| --- | --- | --- |
| Luna gives up | 3 | `A short relieved flourish at 150 BPM in D major. Marimba and pizzicato strings tumble down and land softly on the home note, with a small happy clarinet turn. Dry, close, acoustic. No vocals, no drums.` |
| Tag | 3 | `A short comic "caught you" sting in D. A sly clarinet slides down, then two soft pizzicato plucks and one low marimba note. Funny and affectionate, not sad. Starts at once. Dry, close, acoustic. No vocals.` |
| New best | 4 | `A short warm celebration at 150 BPM in D major. Marimba runs upward, pizzicato strings and clarinet join for a bright final chord with a little glockenspiel sparkle. Starts at once. No vocals, no drum kit.` |

## Sounds

Every sound starts at once, is dry and close, and has no music. Make the ones marked with a number in that many variations, so repeats do not grate.

| Sound | Seconds | Variations | Prompt |
| --- | --- | --- | --- |
| Tap to run | 0.5 | 1 | `One soft, rounded knock on a small hollow wooden sign. Warm and friendly.` |
| Jump | 0.5 | 3 | `One small quick upward whoosh of a light furry animal leaping, with a hint of cloth and air. Soft and playful.` |
| Landing | 0.5 | 4 | `One soft thump of two small padded feet landing on packed forest dirt, with a few grains of grit.` |
| Slide | 0.8 | 3 | `One short smooth swish of a small animal sliding feet first over dirt and dry leaves, 0.7 seconds long, then silence.` |
| Lane change | 0.4 | 4 | `One very faint, quick sideways swish of fur and air.` |
| Hit on wood | 0.9 | 3 | `One comic solid bonk of a small body bumping into a thick mossy log, a dull wooden thud with a tiny creak. Not painful.` |
| Hit on leaves | 0.9 | 3 | `One small body bumping into a dense leafy branch, a springy thwack with a burst of rustling leaves.` |
| Luna closes in | 2.5 | 2 | `A large playful panther close behind the listener. A short low growl that melts into a deep, rolling, rumbling purr. Mischievous, not frightening.` |
| Paw pat | 0.5 | 1 | `Two soft pats of a big padded paw on a furry shoulder.` |
| Forest | 30 | 1 | `A sunlit storybook forest on a calm morning. Gentle breeze in the leaves, a few soft distant birds, a faint far-off stream. Even level throughout, no ending, so it can loop. No footsteps, no insects buzzing close by, no voices.` |

Boulders, big logs, strawberries, the yarn ball, fireflies and the belly slide get prompts when they exist in the game.
