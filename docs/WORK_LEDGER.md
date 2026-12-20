# Ottie Run | Work ledger

## 2026-12-20 | Research and interview

- Started in an empty project directory. Initialized local Git on main. Recorded the [reference study](RESEARCH.md) at `a13bd4c`. Reviewed the launch footage, portrait galleries, original artist's notes, SYBO controls and the Unity case study. A separate research pass checked art claims against primary sources.
- Din requested planning only. Confirmed all four [interview decisions](PRD.md#dins-interview-decisions). The proposed portrait layout, three lanes, distance and local best, six-second recovery window, obstacle spacing and performance target await testing. Ordinary bushes stay at the trail edge so scenery cannot be mistaken for a hazard.
- The original 784 by 1168 [portrait](../../image-assets/ottie/IMG_2310.JPG) stays in the adjacent image-assets folder. Preserve that path when moving the repository or restore the same source before Phase 1. No external assets were imported.
- Local inspection found Unity 6000.7.1f1 with iOS support, Blender 5.2.2 and Xcode 27.0. No installs, Unity project, license changes, art generation, signing, builds, external publication or device tests. Device access and signing remain unverified.
- Fresh review exposed three cases now covered by [the plan](PLAN.md). The camera must settle before the first decision, collision counts belong to the whole row, and real obstacle shapes must be tested against timed actions. The [phase checks](PHASES.md#checks) include the commands to resume.

### Verification and handoff

The planning checks passed across six documents. They resolved 59 local references (37 section targets), checked 20 web link formats, parsed three shell examples with `zsh -n`, confirmed five phase entries and all four interview answers, and matched the portrait checksum. The example yields 12 meters of sight distance, 16 meters between rows and six seconds from the first to the fourth row. These are arithmetic checks only. Use `git diff --cached --check` before committing. Record runtime evidence under the owning phase once it exists.

The original planning checkpoint was `f9e6b48`. The following revision supersedes its phase assignments.

## 2026-12-20 | Separate Blender conversations

Din asked to finish Ottie's design and model in one conversation and the 3D world in another before starting game development. This update changes the plan only. No build phase has begun or been accepted.

- [Phase 1](PHASES.md#phase-1) now delivers the finished, editable Ottie model with materials, textures and stills. His measurements give the environment a consistent scale.
- [Phase 2](PHASES.md#phase-2) now delivers a modeled grove with reusable sections, obstacles and a connected trail. Preview it with the Phase 1 model linked read-only. Static views can expose scale and visibility problems. Movement checks remain open until Unity.
- The old Phases 2 through 5 move to 3 through 6. Phase 5 takes Luna's design and modeling, both rigs and animation. Phase 6 integrates the existing grove and verifies the iPhone build. Gameplay decisions and the MVP scope are unchanged.

Verified the six phase assignments, prerequisites, review paths and task entries. Checked local links, section targets, shell syntax and the original portrait checksum. Compared the gameplay rules and acceptance checks against `f9e6b48`. No models or game builds were created or tested in this revision.

**Resume in a new conversation** with `Build Phase 1`. Check the [canonical portrait](../../image-assets/ottie/IMG_2310.JPG), read [Ottie's brief](PLAN.md#ottie) and explore the simplified design with Din. Deliver `Art/Characters/Ottie.blend`, the character sheet, still renders and measurements. Stop for review. In a separate conversation, `Build Phase 2` starts the [forest](PLAN.md#grove). Unity begins with `Build Phase 3`.
