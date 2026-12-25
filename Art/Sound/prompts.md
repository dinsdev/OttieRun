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

The keys and beats are measured, not heard. **Din picked take B** on 24 December 2026.

### The finished loops

[Calm](Tune/calm.wav) and [chase](Tune/chase.wav) are both 51.2 seconds and play together. Calm is take B with less bass.

Take B's chase alone was too gentle. In a blind check its opening scored 2 out of 10 for tension, against 1 for the calm version. So the finished chase is the tense second half of take B's chase, played twice, with only the drums lifted out of take A's. Drums have no key, so take A's other key does not matter. In the last blind check, filtered to sound like a phone, calm scored 2 and the chase 6 to 9. The drums, growl and hits were turned down a little after that check.

## Short pieces of music

Made as phrases of their own, twice each. Continuing take B only let its last chord ring out.

| Piece | File | Seconds | Variations | Prompt |
| --- | --- | --- | --- | --- |
| Luna gives up | `gives-up` | 4 | 2 | `A short instrumental musical phrase in D major at 150 BPM, played by marimba, pizzicato strings and clarinet. From the very first moment a quick run of eight light marimba and pizzicato notes tumbles downward, then a small happy clarinet turn lands softly on the home note D. A relieved little "phew". The phrase lasts two and a half seconds, then rings out into silence. Dry, close, small acoustic ensemble. No vocals, no drums.` |
| Tag | `tag` | 4 | 2 | `A short instrumental comic sting in D, played by clarinet, pizzicato strings and marimba. From the very first moment a sly clarinet slides down in a "wah-wah" way, then two separate soft pizzicato plucks, then one low marimba note. Funny and affectionate, a playful "caught you", not sad. The phrase lasts two and a half seconds, then silence. Dry, close, small acoustic ensemble. No vocals, no drums.` |
| New best | `new-best` | 5 | 2 | `A short instrumental celebration in D major at 150 BPM, played by marimba, pizzicato strings, clarinet and glockenspiel. From the very first moment a quick marimba run climbs upward for one second, then strings and clarinet join in a bright bouncing three-note answer and a final cheerful D major chord with a little glockenspiel sparkle. The phrase lasts three seconds, then rings out into silence. Dry, close, small acoustic ensemble. No vocals, no drum kit.` |

## Sounds

Each clip is made longer than the sound and trimmed afterwards. Several variations keep repeats from grating. Every prompt except the forest's ends with this:

```text
One single sound that starts at once, then silence. Recorded dry and close. No music, no voices, no background noise.
```

| Sound | File | Seconds | Variations | Prompt |
| --- | --- | --- | --- | --- |
| Tap to run | `tap` | 2 | 1 | `One soft, rounded knock on a small hollow wooden sign. Warm and friendly.` |
| Jump | `jump` | 2 | 3 | `One small quick upward whoosh of a light furry animal leaping, a third of a second long, with a hint of cloth and air. Soft and playful.` |
| Landing | `land` | 2 | 4 | `One soft thump of two small padded feet landing together on packed forest dirt, with a few grains of grit.` |
| Slide | `slide` | 2 | 3 | `One short smooth swish of a small animal sliding feet first over dirt and dry leaves, 0.7 seconds long.` |
| Lane change | `dodge` | 2 | 4 | `One very light, quick sideways swish of fur and air, a quarter of a second long.` |
| Hit on wood | `hit-wood` | 2 | 3 | `One comic solid bonk of a small body bumping into a thick mossy log, a dull wooden thud with a tiny creak. Not painful.` |
| Hit on leaves | `hit-leaves` | 2 | 3 | `One small body bumping into a dense leafy branch, a springy thwack with a burst of rustling leaves.` |
| Luna closes in | `luna` | 4 | 2 | `A large playful panther close behind the listener. A short low growl that melts into a deep, rolling, rumbling purr, about two and a half seconds in all. Mischievous, not frightening.` |
| Paw pat | `pat` | 2 | 1 | `Two soft quick pats of a big padded paw on a furry shoulder.` |
| Forest | `forest` | 32 | 2 | `Birdsong in a quiet sunlit storybook forest on a calm, windless morning. Several different small songbirds call softly and sweetly to each other, some near and some far, with a gentle rustle of leaves now and then. Clear and clean with silence between the calls. No wind noise, no steady hiss, no stream, no rain, no insects, no footsteps, no voices, no music.` |

## Picks

Din stepped away and said, "pick your favourite ones! I trust your taste". Claude chose from the waveforms, the notes and two blind listening checks, in which Codex heard numbered clips without their names. The runners-up are in [Spare](Spare). Din heard the picks in the preview on 24 December 2026 and approved them: "I keep every sound as it is".

| Sound | Kept | Why |
| --- | --- | --- |
| Tag | 1 of 2 | Heard as funny. The other was also a little sad |
| New best | 1 of 2 | Heard as proud, with a triumphant finish |
| Luna gives up | 2 of 2 | Fits take B's notes best and has the clarinet turn |
| Luna closes in | 2 of 2 | A clear growl. The purr in the other was heard as a stomach gurgle, so the purr is left to the vibration |
| Forest | 1 of 2 | Calmer birds. A first version had a loud hiss and was made again |
| Lane change | 3 of 4 | The fourth was a sharp snip |

Every sound is levelled for a small speaker, since a phone hardly plays anything deep. The growl, landings, hits on wood and the pat got some added grit so that they can be heard at all.

The paw pat first sounded like two knocks, so its high notes are filtered out.

## Boulders and big logs

Codex made none of these. [build_trail_sounds.py](../Tools/build_trail_sounds.py) cuts and layers the finished clips above, so they cost nothing and sound like one family. Din heard them in the film on 24 December 2026: "I watched the sound film and everything seems good".

| Sound | Made from |
| --- | --- |
| Boulder rolling | Hundreds of slowed landings and bits of leaf sounds, laid over each other into a loop of 5 seconds |
| Boulder hit | A slowed hit on wood and a landing, with slowed leaves as rubble |
| Big log hit | A slowed hit on wood that rings through three low notes, like a hollow log |
| Scramble | Four uneven grabs at bark |
| Steps and landings on moss | Softened landings with a little of the slide |
| Drop | A slowed jump |
| Switch | The tap, higher |
| Light drums | Only the struck sounds of take A, with the deep ones taken out |

In a first blind check Codex heard the rolling boulder as footsteps, the scramble as a toy machine gun and one step as a click. Those three were made again.

## Berries, fireflies, yarn and slide

Codex made none of these either. [build_pickup_sounds.py](../Tools/build_pickup_sounds.py) makes them. The fireflies, the dewdrop and the running water use no clip, only notes and noise from the script. The others mix those with pieces of the clips above. Din has not heard them yet.

| Sound | Made from |
| --- | --- |
| Strawberry | A short note that jumps up like a drop, a softened landing and a bit of leaf. Four that take turns, each under a tenth of a second |
| Jar | A knock for the lid, five glass notes going up and a little leaf for the wings |
| Fireflies | Many faint glass notes, laid over each other into a loop of 6 seconds |
| Yarn | A soft thump on his back, and three plucked notes going up while the strand winds tight |
| Yarn saves him | A big soft thump, a springy note that falls and the strand that runs off |
| Dewdrop | One round note that jumps up like a drop, and a glass ring that belongs with the jar. No clip |
| Splash | A burst of noise and five small drops from the script, over a slowed landing |
| Running water | Noise with slow waves and a gurgle here and there, as a loop of 4 seconds. No clip |
| Flung aside | A round note and some wet noise from the script, with a hit on wood. Three that take turns |
| Shaken off | Five quick flicks of noise from the script, over a hit in the leaves |

## Make them again

Run these from the repository root. The first one uses Codex, and new clips will differ. The raw clips stay in `.work/sound/raw`, which Git ignores.

```sh
python3 Art/Tools/make_sound.py jump
uv run Art/Tools/finish_sound.py
uv run Art/Tools/sound_demo.py
```

`uv run Art/Tools/build_trail_sounds.py` makes the boulder and big log sounds and the light drums. `uv run Art/Tools/mix_tune.py` makes the two loops from the raw takes in `.work/sound/a` and `.work/sound/b`.

`uv run Art/Tools/build_pickup_sounds.py` makes the sounds of the strawberry, the jar, the fireflies, the yarn, the dewdrop and the belly slide.
