# Still Logged In · 3D exploration handoff

**For the agent building the opening films and real-time worlds**  
Contains early puzzle details and a late-game staging note for *The Last Showing*.

## The next playable moment

Keep the opening films moving forward. Use the last shot of Maya’s kitchen to test a bigger idea. **When the camera settles, give the player control.** Let them look around, follow the buzz to Maya’s phone, read a message, lower the phone and act on something they just learned.

The test is whether a player voluntarily puts the phone down because they remember seeing something in the room. If that happens, the room has earned its place in the investigation.

Stay with React Native, Expo, Three.js and the WebGPU work already underway. The kitchen is a proposed first playable slice. The examples and performance targets below are design recommendations. Preserve the working phone investigation and existing saves while testing them.

## First milestone · one counter, one round trip

1. **Enter at 11:08.** Keep Jules’s opening context and the first lead available even if the player skips the film. In the kitchen, Maya’s old phone rattles against the cat-food tin. Olive turns toward it. Light from the screen catches her ears and the rim of the tin. Give players a moment to look around.
2. **Pick up the phone.** Tap the handset or choose **Open Maya’s phone**. Bring the screen toward the camera and match its clock, wallpaper and notification to the live phone. Hand control to the existing React Native interface. Let the player read Mom’s message immediately. Avoid a second unlock screen.
3. **Follow a lead.** Inspect the feeding station. Offer **Read Olive’s care note** to open the existing Notes record `diet`. The player learns that Mom left soup behind the milk. Only opening the note marks it read.
4. **Lower the phone.** Provide a visible **Room** control. Restore the same viewpoint and leave the note open for the next pickup. For this first pass, the counter, phone and feeding station are enough. Verify this round trip on a device before building more rooms.

## Then build a ten-minute kitchen and living-room investigation

Aim for 15–20 touchable objects, five meaningful discoveries and three connections between the physical room and phone. A drawer, lamp or mug can simply behave like one. Let players distinguish a real lead from an ordinary object through its response.

| Discovery | Player action and payoff |
| --- | --- |
| Olive’s feeding station | Tap the bowl or old towel to find the care note. This teaches room → phone. |
| Soup behind the milk | Open the fridge and slide the milk aside. A mug of soup is waiting for Jules. This teaches phone → room and rewards curiosity without adding a deduction. |
| The kitchen sound | Add a loose metal spoon near the tile. Let it skitter when nudged. The sound may remind players of `take` in Memos and `ovation` in Loop. Leave the comparison to them. |
| Olive’s favorite spot | After the player reads `mom` and lowers the phone, let Olive quietly move to Jules’s chair. Play this change once. A small gesture of companionship suits this story. |
| The blue tin | After the player discovers `bird` at deduction three or later, let the photo’s caption lead them to the cupboard above the stove. Inspect the repaired clasp, then put it back. |

**Protect the ending.** The cat-food tin on the counter carries Maya’s message in [the incoming call](src/story/index.ts). Keep the writing out of the early scene, including reflections and inspection views. A restrained camera move can reveal it at the existing `ring` scene. The blue tin above the stove and the [biscuit tin behind the towels](src/story/nightShift.ts) are separate props with different story gates.

Use [the archive](src/story/archive.ts) for wording and chronology. Keep the first proof as `ovation` + `take`. Physical interactions can prompt a search, but should never auto-pin, solve a question, mark a record read by proximity or expose locked material. The existing case should remain solvable with audio off and with 3D disabled.

## Controls and presentation

- **Room** · Drag to look within the finished set. Tap a destination for a short camera move. Start with the counter, fridge and chair. Keep the camera inside angles that have scenery, lighting and collision coverage.
- **Inspect** · Tap to bring an object closer, rotate with one finger and pinch for detail. Drag doors around their hinges and drawers along their runners. Give every interaction a visible way back. A drag ending over an object must never count as a tap.
- **Phone** · Keep swipes, pinch zoom, notification pulls, home bar and board gestures with the active UI. In the room, a bottom swipe can raise the phone. Use the explicit control to lower it. On Duo, let the room occupy the phone pane while the board remains usable. Selecting a board source should bring the phone forward.
- **Help and comfort** · Let Guide point to the next relevant area on request. Provide labeled, accessible alternatives to small objects and precision gestures. Respect reduced motion, sound and haptics. Replace camera travel with a short fade when appropriate. Allow skip on first play and direct resume afterward.

## Work already in the project

This snapshot reflects work in progress after build 7. Check for newer changes before editing. The exported worlds and renderer are present. I have not verified a playable room on a device.

| Area | Starting point |
| --- | --- |
| Scenes and timing | [Marlow](films/marlow.py), [Paloma](films/tide.py), [Pineglass](films/pineglass.py), [cut list](films/cuts.py). The shared timeline uses 24 fps with overlapping shots. |
| Asset pipeline | [Baked lighting](films/bake.py) and [exporter](films/export.py) produce [world assets](assets/worlds) with tall and wide layouts. [World](src/world/format.ts) decodes geometry and animation tracks. |
| Runtime | [Stage](src/world/stage.ts) draws with Three.js WebGPU. [Surfaces](src/world/surfaces.ts) and [lens effects](src/world/lens.ts) provide the look. Continue this renderer. There is no need to introduce a second rendering stack for the prototype. |
| Game integration | [App](App.tsx) owns scene transitions. [Investigation](src/shell/Investigation.tsx) owns the phone, board, guide and record targets. [Phone](src/phone/index.tsx) owns its navigation. Keep story rules in [the engine](src/game/engine.ts). |

Map the stable story IDs to the existing asset names explicitly. `the-last-showing` uses `marlow`, `wish-you-were-here` uses `tide`, and `please-hold` uses `pineglass`. Keep progress keyed by story ID.

### Implementation decisions that matter

1. **Separate film time from player control.** `Stage.render` takes a film frame. `Stage.draw` takes a shot-local frame. Pick a stable kitchen pose before the final push into the screen. Stop the scripted push and one-time buzz there, while rain and idle motion continue. Reset any transition fade or overlap when skipping. Apply exploration offsets after the sampled camera pose. Otherwise the next frame can override player input.
2. **Export interaction targets deliberately.** The exporter merges static meshes by material and instances duplicates. Preserve batching. Export named hit volumes, pivots and camera anchors for each layout in the same Y-up coordinates as the geometry. Give moving parts separate transforms. Use stable IDs across both layouts. Raycast from the final camera using touches relative to the rendered pane. Check occlusion so a closed door blocks its contents.
3. **Preserve both sides of the interaction.** Keep the phone mounted but inactive and inaccessible while hidden. Reuse the existing record target and nonce for explicit links. Save durable discoveries, object state and one-time events per story through [useGame](src/game/useGame.ts) and [saveStore](src/game/saveStore.ts). Older saves need defaults. Restore a safe viewpoint on relaunch and keep partial drags transient. Reset only the selected story.
4. **Plan for interruption.** `Stage.resize` releases sets when the shape changes. Rebind targets and reapply object state after rebuilding. Cancel stale gestures and camera moves. Pause rendering when covered or backgrounded. Release GPU resources on story changes. If initialization or loading fails, keep the existing phone route available.
5. **Verify the packaged game.** Check Metro handling for `.world` and explicit bundled references for textures and audio. [The portable builder](tools/portable.mjs) needs MIME coverage for `.world` and `.jpg`. [The unsigned iOS builder](tools/ios-unsigned.sh) stages selected files, so carry over any required Metro config. Verify actual packaged assets offline. Preserve build 7 when making a new release.

## How to judge the prototype

- [ ] A fresh player can pick up the phone, find the note, lower the phone and return to the same note without instruction. A player who skips the opening can still investigate.
- [ ] Complete the original first deduction through both the room and phone-only paths. Check early access to hidden props, a resumed older save, story switching, reset and the final call.
- [ ] Test portrait, short landscape and Duo resizing while inspecting an object, reading Messages and viewing a Loop image. Verify gesture ownership, hit accuracy, full image visibility and board links.
- [ ] Run `npm run typecheck`, `npm test` and the existing mobile, Photos, Loop, episode and playthrough suites. Add regression coverage for the round trip, interrupted transitions, locked targets and the fallback.
- [ ] Profile a release build on a physical iPhone. Target 60 FPS where practical and a steady 30 FPS on the lower tier. Measure first interaction time, frame pacing, memory and heat over ten minutes. Lower 3D effects and resolution before sacrificing UI sharpness. Record the device and any untested paths.

**Report back with** a short capture of the room → phone → room loop, one blind player’s first point of confusion, performance measurements and any remaining blockers. Use that evidence to decide how far to expand. Paloma’s coral key and Pineglass’s switchboard are promising next interactions.
