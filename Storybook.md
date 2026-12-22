# Still Logged In

*You were only supposed to feed the cat.*

An anthology of short mysteries told through the things people leave signed in. Every story gives you a different relationship to the person you're investigating, a reason to touch their device, and a chance to decide when you've seen enough.

![Story selection, Maya's social feed and the bedroom](Concept.png)

## The first ten minutes of Wish You Were Here

You play Jules. Your sister Maya is spending a week in Italy. She left her old phone on the kitchen counter with a video showing how to give Olive her eye drops. The clip ends with Maya laughing and saying, “Okay, now you try.” Olive has already bolted into the bedroom.

1. **Look for the cat.** Tap the bed. Notice the bright yellow suitcase beside it. Maya's red scarf is draped over the handle. The player can examine it now or come back later.
2. **Check the buzz.** A friend has commented “you made it!!” on Maya's new post from Amalfi. She's wearing the scarf. It could be a second one. Hold the post to keep it on screen while switching back to the room.
3. **Test the date.** Find the identical photo on the bedroom wall. Turn the print over. Jules wrote “Best birthday ever” and last year's date on the back. Pair the print with the post. The player has proved the photo is old. Maya could still be in Italy.
4. **Follow the refund.** Search the old phone's mail for Amalfi. A refund for today's flight leads to a train receipt for a town you both grew up in. The new question is who she went to see.
5. **Choose whether to open a message.** A preview from a number saved as “M” reads “Does Jules know?” Opening it sends a visible read receipt. The player can also search an old family group chat for the number without disturbing the conversation.

### Writer's notes and spoilers

Maya and Jules promised each other they'd meet their estranged mother together if she ever reached out. Their mother has agreed to meet Maya alone. The sisters' old conversation about that promise should be easy to find. Put it in their shared photo album as a screenshot captioned “pinky swear.”

If the player opens the message, their mother follows up with “You're sitting right across from me. Who just read that?” Maya calls. Otherwise, Jules can call first or wait for Maya to come home. Let the player decide whether to admit looking. The final family photo changes depending on who gets invited to the next meeting. Give the player an ending even if they put down the phone early.

## Two more stories

| Story | Device and setting | What the player does |
| --- | --- | --- |
| Table for Six | A shared album after a disastrous birthday dinner | Reconstruct a toast from six overlapping clips. Choose which clip, if any, to send to the person everyone is blaming. |
| Away Message | A family desktop from 2006, found while clearing out a childhood bedroom | Match old screen names to yearbook photos and mixtapes to find the anonymous friend who got you through senior year. Decide whether to send a message eighteen years later. |

## Art and continuity

Use charcoal plum, cream serif titles and a tiny lime online indicator on the shelf. Inside a story, let the owner pick the wallpaper, text size, pinned chats and app clutter. Give each person one mundane obsession. Maya saves dozens of blurry photos of Olive sleeping in strange places.

| Beach reference | Park test using the beach portrait as input |
| --- | --- |
| ![Maya at the beach](Maya-Beach.png) | ![Maya at the park](Maya-Park.png) |

For every new shot, attach the approved portrait. Keep a separate album of approved alternate angles. Check the face with the clothes hidden, then check the scene against the story timeline. Maya has hazel-brown eyes, dark asymmetric brows, wavy brown hair, freckles and a small mark below the outer corner of her left eye. Track the hoops and scarf separately as wardrobe.

For the matching print puzzle, use one source photo in both places. Render dates, captions, receipts and interactive overlays in code. A player should never have to guess whether a stray generated detail was intentional. Give visual clues a text equivalent and audio clues a transcript.

## First playable build

Use [Expo and React Native](https://docs.expo.dev/core-concepts/) with TypeScript. Make the phone the main interface. Use one zoomable still for the bedroom with tappable objects and close-ups. Keep the writing, fictional contacts, media references, clue pairs, read receipts and ending conditions in a local story file. Save progress by story. No real accounts, photo library or contact permissions.

Start with just the cat video, post, bedroom and matching print. Hand it to a player without explaining the puzzle. See whether they find the old photo, understand what it proves, and want to keep looking. Build the rest of the episode once those three things work.
