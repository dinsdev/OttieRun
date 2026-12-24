# Phase 7 | The design in the game

**Approved by Din on 24 December 2026.** The whole [approved design](../DESIGN.md) is now in the game: carved signs with engraved words, the Ottie Run trail sign, the splash, the honey loading bar and the app icon. The run itself has not changed.

[**Watch the game in 32 seconds**](../../Art/Review/Screens/Game.mp4), filmed from Unity. [The other film](../../Art/Review/Screens/Launch.mp4) starts at the app icon and goes through a run and a retry in the iPhone simulator.

![Six approved pictures above the same six screens photographed on the iPhone 17 Pro](../../Art/Review/Screens/Approved-and-game.png)

The approved pictures are above. The iPhone's own screenshots are below. They use a pretend best of 240 m, and "New best" was posed, so its distance is lower than that. Din's real best of 849 m is untouched.

![The opening, a run and a new best in Phase 6 above and Phase 7 below](../../Art/Review/Screens/Before-and-after.png)

## Four fixes Din asked for

![The Best tag and Ottie's tail before and now, on the iPhone](../../Art/Review/Screens/Polish.png)

- **"Tap to run"** now dims to 75 percent instead of 54. Even at its dimmest it measures 3.4 to 1 on the opening's path.
- **Ottie's tail** was cut off after a tag in either side lane on tall iPhones. The camera now turns up to 3 degrees toward him. On an iPhone SE he already fit, so nothing moves there.
- **The "Best" tag** during a run is about a fifth larger.
- **A result with no best** now has its number in the middle of the wood. No player will see it: a real first run always beats "no best", so it gets the honey "New best!" sign. Only the game's own test runs end there.

## Try it

The final build is on the iPhone 17 Pro. In Unity, open `Assets/Scenes/Run.unity` and press Play.

| Do this | Expect | Why it matters |
| --- | --- | --- |
| Close the app fully and open it from its icon | The chase fills the screen, honey fills the bar, then the trail sign appears. Nothing goes blank or jumps | It is the first thing every player sees |
| Look at the distance sign in sun and under the roots | The numbers look cut into the wood while they change | Your main rule for this design |
| Pause, then tap anywhere | 3, 2, 1, then the run goes on. The count never had an approved picture | You need time to find Ottie again |
| Pause, then swipe up slowly without leaving | It stays paused. Only a tap resumes | Leaving the app must not cost a run |
| Keep swiping as Luna catches Ottie | The result still shows. Then a tap starts a new run | A late dodge used to be able to skip it |
| Get caught in the left or right lane | Ottie's whole tail is on the screen, and the view turns gently toward him | It is the end of every run |
| Beat 849 m | Honey numbers, more daisies and "New best!" | This moment was only posed on the iPhone |
| Try the icon in light, dark, clear and tinted | It looks like the [picture below](#app-icon) | The styles were seen in the simulator, not on your iPhone |

## Finish checks

| Check | Result |
| --- | --- |
| Every screen matches its approved picture | Yes, side by side above. An independent review measured them too. The small differences are [listed below](#where-it-differs). |
| Every word on wood looks engraved | Yes, on the iPhone in [full sun and under the roots](#engraved-words) |
| Text reads at the narrowest and widest sizes | Yes on an iPhone SE and a 17 Pro Max in the [simulator](#every-size), and on the 17 Pro itself |
| Nothing under the Dynamic Island or home indicator | Passed by a test at six phone sizes |
| Buttons at least 44 points | The pause button takes touches across 68. Everywhere else, a tap anywhere works |
| Nothing covers Ottie, Luna or the next obstacle in a run | Yes. The signs stay in the top quarter of the screen |
| Launch has no blank or flashing frame | Yes in the simulator, [frame by frame](#launch). Not filmed on the iPhone |
| The icon is right in every style | Yes in the simulator |
| Same replay, same distance and tag | Yes. The Phase 5 and 6 chase still ends at 131 m, and the ten-minute run is again 4,800 m with 42 hits |
| iPhone frame times | [Median, 95th percentile and memory match Phase 6](#speed). Four late frames in ten minutes, where Phase 6 had one |

All 70 rule tests and 70 scene tests pass. That is 26 more scene tests than in Phase 6. The tag is now measured in all three lanes on the narrowest and widest shape of iPhone.

## Engraved words

![The distance sign on the iPhone under the roots, in full sun and in shade](../../Art/Review/Screens/Engraving.png)

Each letter was carved once as a picture, with a shadow under its upper left edge, light on its lower right edge and wood grain on its floor. The game sets those pictures side by side as the number changes, so a live distance looks as cut in as a painted word. Digits share one width, so the number never shivers.

## Launch

![The simulator's screen from the tap on the icon to the opening](../../Art/Review/Screens/Launch.png)

| Measured on the iPhone 17 Pro | Time |
| --- | --- |
| App start to the loading screen, four launches in a row | 0.47 to 0.49 s |
| The same, one launch of the final build | 0.50 s |
| The same, first launch after installing | 0.59 and 0.72 s |
| Unity's start to the grove showing through | 2.5 s every time |

These start when iOS starts the app, not at the tap. Each launch followed a full close of the app, but not a restart of the phone. The version before this phase was not timed.

The splash and the loading screen are the same picture in the same place. Unity used to leave about a second of black between them in development builds. Now the splash stays up until Unity has drawn.

## App icon

![The icon in six home screen styles in the simulator](../../Art/Review/Screens/Icon.png)

Unity cannot use an Icon Composer file, so a [build step](../../Game/Assets/Editor/IosLaunch.cs) adds [Ottie.icon](../../Art/Concept/Icon/Ottie.icon/icon.json) to Xcode after every export. Nothing has to be done by hand.

## Every size

![All seven screens on an iPhone SE and an iPhone 17 Pro Max](../../Art/Review/Screens/Sizes.png)

## Speed

The app played itself for ten minutes on the iPhone 17 Pro with iOS 27.2.1, the same run as [Phase 6](phase-6.md#on-the-iphone).

| Measure | Phase 6 | Phase 7 |
| --- | --- | --- |
| Median frame, minute 10 | 16.66 ms | 16.67 ms |
| 95th percentile, minute 10 | 17.06 ms | 17.04 ms |
| Graphics chip, average in minute 10 | 15.27 ms | 15.26 ms |
| Memory | 139 MB | 139 MB |
| Late frames in ten minutes | 1, at 28 ms | 4, at up to 29 ms |

The four late frames came in minutes 6 and 7. The phone reported mild warming, after many builds and launches in a row. The cause was not found. One run is too few to say whether the signs add late frames or not.

Later small fixes came after this run. The final build then ran for one minute on the iPhone, with Luna close behind for part of it. It had no late frames, a median of 16.66 ms and a 95th percentile of 17.04 ms.

## Where it differs

- **Result sign.** [DESIGN.md](../DESIGN.md#layout) puts the moss 57 points from the top, but in the approved picture only the new best daisies reach that high. The game follows the picture.
- **Letters.** Lilita One's 1 has no foot and left a hole in "131", so it got one, as in the approved picture. Digits are up to 10% wider or narrower than the font's.
- **Opening shade.** The leaf shade behind "Tap to run" is a little denser than in the picture, so white words stay readable in the sun.
- **Posts.** The trail sign's posts are slightly more orange.
- **The "Best" tag** during a run is 124 by 33 points where the approved picture has 104 by 28, as Din asked.
- **The distance sign waits a quarter second** on the first run, until the trail sign has swung away.

## How it works

- **The trail sign** is a real board standing in the grove. The approved picture is laid on it from where the opening camera waits, so it looks exactly as painted, then turns like a real sign as the camera swings.
- **White words** have leaf shade behind them. At full brightness, the middle of the path gives at least 4.4 to 1 over 30 paused and game over moments, and 4 to 1 on the opening. At the dimmest point of the pulse the opening still gives 3.4 to 1, and 3.0 to 1 against its brightest sand.
- **The view after a tag** turns and never slides. The grove holds only the leaves that can be seen from the middle of the trail. A search of 256 turned views along 128 m of two trails found no holes in the ground or the banks.
- **Reduce Motion** is read live. Signs appear without swinging and the tap line stops pulsing.
- **Bricolage Grotesque is gone.** Lilita One and its [license](../../Game/Assets/UI/OFL.txt) replaced it.

## Not checked

- The film from the app icon was made before the four fixes, so it still shows the smaller "Best" tag. The 32-second film is new.
- The launch filmed on the iPhone itself. The Mac cannot film it over Wi-Fi. In the simulator the splash is slightly more orange for its first third of a second. Watch for that on the phone.
- The icon styles on Din's iPhone, and any iOS version before 27.
- A new player with the new screens.

## Reproduce

Run the [Unity checks](../PHASES.md#unity-checks) first. The [art notes](../../Art/UI/prompts.md) say how to rebuild the letters, signs and loading picture. After that, rebuild the scene from the menu item **Ottie Run > Rebuild Run Scene**.

```sh
editor="/Applications/Unity/Hub/Editor/6000.7.1f1/Unity.app/Contents/MacOS/Unity"
mkdir -p .work/screens .work/run
# Every screen. OTTIE_WIDE, OTTIE_TALL, OTTIE_TOP and OTTIE_BOTTOM pick another iPhone
OTTIE_OUT="$PWD/.work/screens" "$editor" -batchmode -projectPath "$PWD/Game" -runTests -testPlatform PlayMode -testFilter OttieRun.Tests.Recording.Save_the_screens -logFile .work/screens.log
# The film
OTTIE_OUT="$PWD/.work/run" "$editor" -batchmode -projectPath "$PWD/Game" -runTests -testPlatform PlayMode -testFilter OttieRun.Tests.Recording.Save_the_chase -logFile .work/film.log
ffmpeg -framerate 60 -start_number 1 -i .work/run/%04d.jpg -c:v libx264 -crf 23 -preset slow -pix_fmt yuv420p -movflags +faststart Art/Review/Screens/Game.mp4
```

Build and install for the iPhone with the [Phase 3 commands](phase-3.md#reproduce), and time ten minutes with the [Phase 6 command](phase-6.md#rebuild-it). These two photograph every screen and time a launch:

```sh
xcrun devicectl device process launch --console --terminate-existing --environment-variables '{"OTTIE_SCREENS":"1"}' --device "$PHONE" com.dind.ottierun
xcrun devicectl device process launch --console --terminate-existing --environment-variables '{"OTTIE_LAUNCH":"1"}' --device "$PHONE" com.dind.ottierun
```

A simulator build must be signed, so leave out `CODE_SIGNING_ALLOWED=NO`. Without a signature iOS refuses the splash and shows black.
