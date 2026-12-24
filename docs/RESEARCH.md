# Ottie Run | Reference study

20 December 2026. The reference is the original mobile *Subway Surfers*. The most useful design question for Ottie is whether a player can see the next safe move while enjoying the character's last one.

## What the camera teaches

The [launch trailer around 0:36 to 0:47](https://www.youtube.com/watch?v=tYysQOHTimo&t=36s) cuts from a close character view into the chase. The pursuer fills the lower edge briefly. The running figure then occupies a small part of the image, with a visible shadow and repeated shapes rushing past on either side. In [SYBO's portrait screenshots](https://play.google.com/store/apps/details?id=com.kiloo.subwaysurf), the runner sits low in frame. Long bands of contrasting color separate routes. The skyline is quieter than the next obstacle.

These are visual observations from selected footage and store images. The trailer uses a wide crop. It cannot tell us the shipped phone camera's focal length or input timing.

**For Ottie.** Give the player a grin on the start screen, then let the ears, glasses arms and tail do the acting. Keep the camera above and behind, damp its lateral movement and let the body move vertically within the frame. Show the landing area even at the top of a jump. A clear path and two softly worn seams in the ground can describe three routes without coins or painted lines.

## How the illusion works

| Evidence | Design consequence for the forest |
| --- | --- |
| A [launch artist's production notes and replies](https://polycount.com/discussion/99685/game-subway-surfers) describe straight modeled scenery bent in a vertex shader. The launch environment shared two texture maps. Hand-painted shading and gradient planes supplied much of the apparent light and ground shadow. | Start with straight collision geometry. Lean big trunks inward and alternate enclosed canopy with open sky. Paint broad light and shade into the surfaces. Only consider bending the world if the straight prototype visibly needs it. |
| [SYBO's technical director in Unity's case study](https://unity.com/resources/subway-surfers) describes squash and stretch, tunable swipe detection and collision sizes, and game logic that can accept moves before the previous animation finishes. | Drive motion from input. Give Ottie a small landing compression, a shoulder-led dodge and a tail that catches up. Keep glasses rigid. A second legal swipe must work during the first pose's recovery. |
| [SYBO's control guide](https://sybo.helpshift.com/hc/en/5-subway-surfers/faq/205-basics/) distinguishes lateral swipes, jump, roll and airborne jump cancellation. A [gameplay analysis](https://gameworldobserver.com/2016/06/24/subway-surfers-gameplay-analysis) describes three parallel tracks without player-steered corners. | Treat the action set as an explicit design choice. Each added gesture needs a distinct silhouette to teach it. An overhead obstacle only belongs in a build with a way under it. |
| The [Unity case study](https://unity.com/resources/subway-surfers) describes limiting generation to what the player can see. [World Tour artist Gregory Hunt](https://ghuntard.artstation.com/projects/581XgJ) credits reuse across environments. | Assemble short, tested obstacle patterns separately from the scenery. Recycle a bounded set of visible sections with a margin ahead. Reuse a single forest kit in different arrangements. |

The texture counts describe the 2012 release. They are neither a current SYBO specification nor an asset budget for this project. Pooling, movement rules and camera choices here are proposals for Ottie.

## Making a magical place legible

Three other portrait galleries help isolate what the path needs. [Temple Run](https://play.google.com/store/apps/details?id=com.imangi.templerun) uses hard stone edges against open water. [Blades of Brim](https://play.google.com/store/apps/details?id=com.sybogames.brim) frames a bright route with large side shapes. [Sonic Dash](https://play.google.com/store/apps/details?id=com.sega.sonicdash) puts small hazards against large areas of calm ground. In a forest, use value contrast between moss and footpath, tree scale and canopy openings to do those jobs.

Use real volume where silhouettes change. Model the roll of a cut log, the arch of a root, the curve of a cheek and the rim of an ear. Paint bark bands, growth rings, coarse leaf clusters and fur color changes. Save the finest contrast for the next decision. A bush that looks harmless at the verge should never become dangerous simply because it moved one meter.

## Source portrait

The original Ottie portrait is a separate design reference. It lives at `../image-assets/ottie/IMG_2310.JPG` relative to the repository root and is omitted from this public repository. Phase 1 needs the original image for comparison.

## Ottie's likeness

The canonical portrait shows Ottie with a broad head, small rounded ears, big dark circular frames, warm eyes, cream cheeks and belly, two front teeth, tiny dark paws and a heavy tapering tail. The light catches individual hairs. At runner size those hairs contribute much less than the outline.

For the later Blender brief, replace strands with a few sculpted tufts and painted color breaks. Keep the eyes and smile expressive for close views. Check the back first at actual game size, then the front, profile and three-quarter views for consistency. The rear shape is a design inference from a single front view. The picture does not settle the gait.

**Cheap review test.** Pause a phone-sized frame with the next two choices visible. Cover the HUD. A reviewer should be able to point out Ottie, the blocked route and a safe move, even in grayscale. Repeat with the pursuer close and with Ottie at the widest point of a dodge.

## Subway Surfers today

22 December 2026. Din asked for graphics on par with *Subway Surfers* or better. These notes cover the original game (3.73.1) and *Subway Surfers City* (2.8.1), from their App Store screenshots and Unity's case studies. The case studies are marketing, so their numbers are the companies' own claims. Store screenshots are posed. Neither game was run for this study.

**What the pictures show**

- Large, rounded shapes with smooth painted shading and very little surface noise.
- Calm, darker ground under bright, saturated obstacles and coins. The next hazard is the loudest thing on the path.
- A real shadow under the runner, soft violet shade, warm sun and a hazy background.
- Glow, trails and sparks around the runner. In City the runner fills about a quarter of the picture height.
- The original game is flatter and simpler than City.

**How City runs on phones**, from [Unity's case study](https://unity.com/resources/sybo-subway-surfers-city)

| Reported | What it means for the grove |
| --- | --- |
| Very small triangles were the main GPU cost. | The grove's fine leaves are the same risk. Measure them on a phone before adding more. |
| The skyline went from about 260,000 vertices in 27 draw calls to a flat mesh with moving textures. | Turn the far trees and hills into flat pictures in Phase 6. |
| Hidden back faces were removed and each model has a triangle limit. | The phone export already drops faces the runner never sees. |
| Levels stream in chunks and shaders come in quality tiers. | Load the 16 m sections as chunks. Plan a lighter version for older phones. |

Unity's [older case study](https://unity.com/resources/subway-surfers) covers the original game. Nothing from SYBO confirms how either game does its lighting.

## How Subway Surfers opens

24 December 2026. Din asked for this before the [opening screen](PHASES.md#phase-7) pictures. Neither game was run here. The notes come from one December 2026 [review with phone screenshots](https://m-s-y.com/en/app/review/subway-surfers/), a [recording of the original](https://www.youtube.com/watch?v=9A1mn6vJUvM) that looks like the web version, and a [recording of *City*](https://www.youtube.com/watch?v=zQ8F1P00zII) from about March 2026. Both recordings are landscape, so their layout differs from a phone held upright. Counts and times are by eye.

| Screen | What it shows |
| --- | --- |
| Original, web recording | Jake sprays the logo onto a train. "Press to play" sits under it as plain text, with a handful of buttons at the edges. |
| Original, phone, December 2026 | Jake sprays the season's city name. The game's own name is gone. About 19 things to tap surround him, many with red dots, and "Tap to play" is small and tilted near the bottom. |
| *City*, first launch | The logo is painted along a train. Jake stands in front of it. One yellow "Run" button and nothing else. |
| *City*, after the first runs | The same scene, plus level, high score, currencies and a five-part bar along the bottom. |

**What happens on tap.** In the original, the buttons vanish at once, the camera swings, the guard and dog step in and the run is under way about two seconds later. The painted logo stays on the train and is left behind. *City* also cuts the button and drops the camera onto the track.

**For Ottie**

- The scene already does this job. Ottie fixes his glasses, Luna crouches behind him and the camera takes 1.2 seconds to settle. The flat cream sheet and red bar are what let it down.
- Follow *City*'s first launch: a logo that belongs to the world, the characters and one action. The crowded edges sell things this game does not have.
- Let the title leave as part of the scene when the run starts.
- Keep the characters larger than theirs. Ottie's face is the reason to tap.
