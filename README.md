# Still Logged In

**Story 01 · The Last Showing** is a self-contained murder mystery set on closing night at the Marlow. You’re Jules Vale. Your sister Maya ran the last reel. You stayed home with her cat. Six minutes after the ovation an usher found Maya dead below the balcony. In her kitchen, a phone starts to buzz.

**Story 02 · [Wish You Were Here](previews/Wish-You-Were-Here.png)** is a 10–15 minute relationship mystery. Tomorrow you marry Theo. Tonight he hands his ex a motel key. You have his phone and the length of a rehearsal dinner to work out why.

**Story 03 · [Please Hold](previews/Please-Hold.png)** is an 8–12 minute radio ghost story. A boy has been humming on a dead frequency for twenty years. Tonight you recognize the voice that takes his place.

## Play

Open the [story library](previews/Library.png) on the title screen or use the arrows to browse the covers. Each story has its own save. Switch stories through **Story menu → Return to title → Library**. The two shorts each have three deductions, a final question and two endings. A wrong answer gives you a reason to look again. All three stories are included.

[Watch build 7 in motion](previews/Build-7.mp4) · [Home screen](previews/Phone.png) · [Duo layout](previews/Duo.png) · [Messages and evidence side by side](previews/Duo-messages.png)

These previews use browser touch emulation. The video skips the opening narration, marks the finger position during gestures and uses the Marlow score.

**iPhone and iPad** · The [unsigned IPA](releases/StillLoggedIn-unsigned-build7.ipa) is a Release build for arm64 devices running iOS or iPadOS 16.4 or later. Follow the [signing and installation notes](releases/iOS.md). Sign the app and its embedded frameworks before installing. No payment or store integration is enabled.

**Browser** · Open [The Last Showing.html](The%20Last%20Showing.html) in a desktop browser, or load the web build. The standalone file keeps its original filename and now includes all three stories. No login, phone access or network connection is required. Themes include family loss, murder, a fatal fire, infidelity concerns and a child’s disappearance. All characters and records are fictional.

- Tap the speaker on the title screen for the score, interface sounds and ringtone. Each story has an original score. Eight records across the library have playable highlights. These short clips leave out dialogue and pauses. Timestamps in the written transcripts refer to the full recordings. Every clue can be solved silently. Spoken dialogue appears as text.
- On each phone, use [Contacts](previews/Contacts.png) to trace one person’s conversations, mail and Loop posts. Search understands names, phrases, comments and times. The three phones have 47, 17 and 16 records respectively.
- Pull down in the middle of the home screen to search. Tap the clock or drag down from the status bar to open [Notification Center](previews/Alerts.png). An alert stays unread until you open the record. Swipe through notifications, or hold an app for shortcuts. Swipe from the left edge of an inbox or a text record to go back. Swipe up on the phone’s home bar to leave an app. Swipe sideways on the bar to switch to the previous app. **Recents** reopens the last record you viewed in an app.
- In **Messages**, **Mail**, **Notes**, **Loop** and **Memos**, hold a row for a preview without marking it read. Swipe left to reveal the pin button or swipe all the way to toggle the pin. Each app has search and an unread filter.
- Conversations open on the newest text. Scroll up to read earlier messages. Slide a thread left to peek at saved timestamps, or tap the clock to keep them visible. Tap a conversation name or email sender for details. Switch Notes to a gallery, find text in an open note, jump directly to Loop comments or drag a waveform to replay a moment in a sound clue.
- **Loop** fits a whole post image inside the visible phone area, including in the feed and press-and-hold previews. On [short landscape screens](previews/Loop-turn.png), the caption sits beside the image. On a [small phone](previews/Loop-small.png), scroll for longer captions and comments. Tap the image to inspect it full screen.
- In **Photos**, swipe sideways or tap a thumbnail to switch pictures. Pinch from 1× to 5× or double-tap a detail for 2.5×. Drag to inspect it. Return to 1× to swipe again. Tap a picture at 1× for full screen, tap again to hide or show controls, or pull down at 1× to close. The pin follows the displayed photo. On desktop, use the arrow keys to browse, + and − to zoom, and 0 to reset.
- Use **Pin to case** to save a record. Tap or swipe up on the case toolbar to open the board. Pull down on the board header to go back. When there’s enough space, the board stays beside the phone. Returning to a narrow window keeps the last pane you touched in view. Pick two pins and press **Connect**. The eye reopens a source. If a connection fails, keep the part that fits and replace the other pin.

### The Last Showing

- Four connections open a puzzle. Align recordings, track key handovers, compare transcripts and recover a sequence of photographs. Each offers hints and an assisted solution. Each of the six deductions is saved in **Review**. The fifth accepts alternate pairs.
- At the halfway point, follow a suspicion or keep an open mind. Your first theory is private and has no effect on whom you can accuse. Read the original conversations and compare notes, or revisit people under **Guide → People**. After solving all six questions, use **Name the killer** to pick a provisional suspect. **Test my case** lets you check a final piece of evidence and change your mind before accusing anyone.
- The **Guide** shows a suggested next step, people and an optional lost film. Hints get more specific until they link directly to evidence. There’s no timer or penalty for asking. The story menu has a reduced motion option and a briefing.
- Both endings include an animated film. You can step through it manually, pause or replay it. Find three personal records and focus Maya’s projector for an extended cut. After the ending, you can still return to the phone and watch the restored film directly.

## Local saves

The native app saves each story separately with a recovery copy. It remembers the sound, haptics and motion settings across stories and pauses playback in the background. Progress includes the final evidence check, confession and call. Keep the same app ID and signing identity for updates.

Saves stay on the device and do not sync between the app and the browser. The standalone file and the localhost preview have separate saves. Moving the file, clearing browser data or using private browsing can affect save availability. **Restart story** asks before erasing the current run.

## Develop

Use a recent Node release and npm. Development was tested with Node 26.7, npm 11 and Expo SDK 58. Run `npm ci` in a clean copy, then `npm run web` or `npm start`. Use `npm run ios` or `npm run android` with a configured simulator or emulator and compatible Expo client.

- `npm run typecheck` checks TypeScript.
- `npm test` checks evidence, unlocks, recovery, reconstructions and endings.
- `npm run test:playthrough` exercises desktop, phone, unfolded Duo proportions and a small-screen guided path using local Chrome against port 8081. Set GAME_URL to test a different hosted URL or a file URL. PREVIEW_DIR captures playthrough images **with spoilers**.
- `npx playwright test tools/episodes.test.ts tools/loop.test.ts` checks all four short-story endings, save isolation and full photo visibility on resize. The browser tests use the same GAME_URL.
- `npm run test:mobile` checks app navigation, opening and scrolling through conversations, search, long presses, row actions, the case drawer and live window resizing with touch emulation. It uses the same GAME_URL.
- `npm run test:photos` checks pinch, pan, swiping, fullscreen controls and evidence persistence with emulated touch input in Chrome. It accepts the same GAME_URL.
- `npm run ipa:unsigned` creates the unsigned iPhone and iPad archive on macOS with Xcode and CocoaPods. See the [release guide](releases/iOS.md) for prerequisites and device checks.
- `npm run portable` exports the static site in dist and repackages the single Expo web bundle and assets as a standalone HTML file.
- `npx expo export --platform all --output-dir dist-platforms` checks bundling. Native installation requires a compatible client or build.

## Project map

| Path | Purpose |
| --- | --- |
| App.tsx and src/shell | Title, library, scenes, navigation, guide, projector and endings |
| src/mobile and src/game/saveStore.ts | Native preferences, app lifecycle, local storage and recovery |
| src/story/catalog.ts | Three included stories and access rules for future episodes. Verified store entitlements stay separate from progress |
| src/phone | Launcher, apps, search, photo viewer and touch gestures |
| src/game | Evidence board, reconstructions, reducer, save recovery and tests |
| src/model.ts and src/story | Story contract and episodes. The two shorts are in tide.ts and signal.ts. SPOILERS.md includes the full solution |
| src/art.ts and assets | Fictional photography, fonts via Expo packages and bundled audio |
| src/motion.tsx and src/sound.tsx | Motion preferences, transitions and audio playback |
| tools/score.mjs and tools/effects.mjs | Recreate music, ringtone, effects and sound clues with Node and ffmpeg |
| tools/short-scores.mjs and tools/short-effects.mjs | Recreate the two new scores and the four short-story sound clues with Node and ffmpeg |
| tools/waveforms.mjs | Run after regenerating effects to rebuild the waveform data |
| tools/night-sky.mjs | Regenerate the street, lamps and star field for the final film |
| previews | Spoiler-free screenshots |
| playtests | [Round 1](playtests/01/Blind%20playtest.html), [round 2](playtests/02/Blind%20comparison.html) and [comparison of all three rounds](playtests/03/Blind%20comparison.html). Story details are collapsed in each report. Raw play diaries contain spoilers. [Short-story playtests](playtests/04/Shorts.md) cover the two new episodes |

The engine uses episode data. Some guide text, reconstruction scenes and the title treatment are specific to the Marlow story. Storybook.md and the Maya study directory are preproduction experiments.

## License

- **The engine is free to use.** The renderer, driving, traffic, rain, sound engine and build tools are under the MIT License. [LICENSE-ENGINE.md](LICENSE-ENGINE.md) lists exactly which files.
- **The game is not.** You may read it, and build and play it yourself. You may not redistribute it or reuse its story, characters, art, voices, music or sounds. See [LICENSE](LICENSE).
- Some parts come from other people and keep their own licenses. See [THIRD-PARTY.md](THIRD-PARTY.md).
