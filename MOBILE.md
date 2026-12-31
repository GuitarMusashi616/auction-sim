# Playing on a phone

How the game works on phones, and why. Computers keep the computer version, in looks and in behavior. No rule, price, odd, stat or save changes.

## Decisions

**Only phones get any of this.** A script in `index.html` looks at what the browser calls itself, sets `html[data-phone]` and adds `phone.css` and `touch.css`. Tablets, laptops with touch screens and small windows get the computer version, and so does a phone whose browser is told to ask for the desktop site. `device.js` exports the answer as `handheld`. `modules.test.js` checks it with a list of browsers.

**On a phone, input follows the pointer.** `html[data-input]` is `touch` or `mouse` after the last press, because phones may have a mouse as well. On computers it is always `mouse`.

**Looking at items.** Hover does not exist, so one sheet at the bottom of the screen takes its place. It shows everything the tooltip shows, larger, with the item's picture and a button for the action.

| Touch | On | Result |
| --- | --- | --- |
| Tap | A tile that spends, sells or moves something: `buy`, `dump`, `repair`, `equip`, `unequip`, `pack`, `unpack`, and spells and talents | Opens the sheet. Its button does the action and the sheet stays open and up to date, so several units take one tap each. It closes once the item is gone |
| Tap | A tile without an action | Opens the sheet |
| Tap | `choose` and `select` in the auction house, `use`, `personal` and `give` in fights | Acts at once, as with a mouse |
| Hold for 0.35 s | Any tile | Opens the sheet without acting, and the release does not click. In a fight as well |
| Tap beside the sheet, swipe it down, or go back | | Closes the sheet |

**No browser gestures in the way.** Holding never selects text, never opens a menu of the browser and never goes back a step in the game. Only a real right click of a mouse goes back. No zoom by double tap or on focusing a field, no pull to refresh. Text fields keep selection and paste.

**Going back.** The back gesture or button of the phone does what Escape does: close the sheet, then the backpack, then step back through panels. With nothing open it leaves the page as usual.

**Scene.** One finger turns the camera, two fingers zoom, a double tap resets. Whatever a click on a model does, a tap does.

**Layout.** Upright and sideways are equal. Every target is at least 44 px high and wide, or has that much room to be hit. Text is at least 12 px and fields 16 px, or iPhones zoom in. Notches and the home bar are left free with `env(safe-area-inset-*)`. Smallest sizes: 360x640 and 640x360. Panels are sheets that fill the width when upright, and use the full height when sideways.

**Speed.** Aim for a steady 60 frames on a recent phone and a steady 30 on one that is five years old. No single frame over 50 ms after a place has loaded. Look and sharpness come second, but the game must stay handsome: keep shadows under people, the grade and some bloom. Textures of a fight take less than 100 MB on a phone. Nothing here was measured on a real phone, so automatic graphics must find the right level by itself, quickly and in both directions of resolution.

## Where things are

| Part | Files |
| --- | --- |
| Item sheet, holding, the phone's back button | `touch.js`, `touch.css` |
| Layout and the keyboard | `phone.css`, `keyboard.js` |
| Framing, nameplates and gestures | `framing.js`, `world.js`, `view.arrange` in `halls.js`, `portal.js` and `battle.js` |
| Graphics levels, automatic quality, fewer draw calls, smaller pictures | `renderer.js`, `pace.js`, `fold.js`, `load.js` |
| Redrawing only what changed | `patch.js` |

- `fold.js` joins furniture into one model. Whatever moves has to be in place before, or carry `userData.moves`. Turning the phone folds again.
- A panel redrawn by `patch.js` keeps its elements, so focus, scroll position and typed values survive.
- A new module needs a `modulepreload` line in `index.html`. `modules.test.js` checks it.

## Known limits

Measured on an emulated phone six times slower than this computer: about 4 to 7 ms of script a frame in halls and 11 ms in fights, and pauses of 0.1 to 0.3 s on entering a place. No real phone, Safari or on-screen keyboard has been tried.

## Testing

`node tools/shoot.mjs script.mjs` has `phone`, `tap`, `hold`, `swipe` and `pinch`. `send` reaches everything else, such as `Emulation.setCPUThrottlingRate`. It draws in software, so its frame rates say nothing about a phone's graphics chip. Count draw calls, triangles, pixels, texture memory and script time instead. `node tools/shoot.mjs tools/measure.mjs` checks every panel and fight on all screen sizes for small, covered or overlapping targets and small text, with the saves of `tools/states.mjs`. Set `QUALITY` to `low` or `auto` to work faster. Run `node --test` before each commit.
