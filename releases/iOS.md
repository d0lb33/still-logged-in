# Still Logged In for iPhone

[StillLoggedIn-unsigned-build7.ipa](StillLoggedIn-unsigned-build7.ipa) is an unsigned Release build for arm64 iPhone and iPad devices on iOS or iPadOS 16.4 or later. The bundle ID is `com.stillloggedin.marlow`. The [SHA-256 checksum](StillLoggedIn-unsigned-build7.ipa.sha256) applies to this unsigned archive.

## Version 0.1.0 (7)

Open **Library** to switch between three stories. **Wish You Were Here** follows a bride who sees her fiancé hand a motel key to his ex. **Please Hold** takes you to an abandoned radio station where the voice on the line just changed. Both new stories include original music and recordings. Each story has its own progress, so you can go back to **The Last Showing** without losing your pins.

On the phone’s Home screen, open **Contacts** and pick a name to see the records connected to that person. Tap the clock to open **Notification Center** or use **Search** to look across apps. Loop now scales photos to the space available in the feed and in individual posts.

After signing, open a tall image in Loop and check that both ends of the image are visible together. Rotate the device or narrow the game window, then check the same image again. Try playing a recording in each new story while offline.

[Build 6](StillLoggedIn-unsigned-build6.ipa) remains available with its [checksum](StillLoggedIn-unsigned-build6.ipa.sha256).

## Version 0.1.0 (6)

Messages opens each conversation at the newest text. Scroll up to read earlier messages. To check the change after signing, open a long thread, scroll back, pin it and confirm that the view stays in place. Leave the thread and open it again to see the latest message.

[Build 5](StillLoggedIn-unsigned-build5.ipa) remains available with its [checksum](StillLoggedIn-unsigned-build5.ipa.sha256).

## Version 0.1.0 (5)

Build 5 enables portrait and landscape play and allows the game window to resize continuously. The iOS 27.2 SDK enables [edge-to-edge layout on iPhone Duo](https://developer.apple.com/iphone-duo/prepare/). Opening the device, rotating it or changing the window size keeps the game in the same scene.

After signing, try rotating the phone with a photo open, then check that the caption and controls stay reachable. On iPhone Duo, open and close the device while viewing the board and try Split View. The local build machine has no iOS simulator runtime. Display transitions and partially folded layouts still need device testing.

[Build 4](StillLoggedIn-unsigned-build4.ipa) remains available with its [checksum](StillLoggedIn-unsigned-build4.ipa.sha256).

## Sign and install

1. Import the IPA into your signing tool. Use a certificate and provisioning profile that cover your device and the app ID. If your tool assigns another bundle ID, keep that ID for updates.
2. Have the tool sign all eight embedded frameworks and the app, then install the signed IPA on your device. The archive contains no signing identity or provisioning profile.
3. Open **Still Logged In**. All three stories, photos, sounds and fonts play offline. No account or development server is needed.

For updates, use the same team, signing identity and bundle ID and install over the current app. Changing identities, changing IDs or removing the app can cause loss of access to its local data.

## Progress

Each story has a separate on-device save and a recovery copy. Restarting clears both copies for that story. Sound, haptics and motion preferences are stored separately. Web saves do not transfer to the device. This build has no cloud sync, checkout, paid stories or restored purchases.

To smoke-test the signed app, start the story, pin a record, and return to the title. Reopen the app offline, tap **Resume story**, then check the board for your pin. In the story menu, turn haptics off and verify the setting persists across relaunches.

## Rebuild

On macOS with Xcode, the iOS 27.1 SDK or later, CocoaPods and Node installed, run `npm ci` then `npm run ipa:unsigned` from the project root. The script generates a separate native project, builds without signing, and verifies the SDK, scene configuration, orientations, archive, device architecture, native storage symbols and embedded resources. It prints the temporary build path and the IPA hash. The script names each archive using `expo.ios.buildNumber` from `app.json`.

After signing, check installation, cold launch, Photos, hardware haptics and save recovery on a physical device.
