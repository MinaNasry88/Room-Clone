# Vesper — The Astronomer's Casket

One polished level of an original tactile puzzle-box game for the browser.

A walnut-and-brass casket sits on a leather-topped table in a dark observatory.
A letter beside it says it holds "the first star of every evening". Every face
of the box is a mechanism, and every mechanism has weight: dials notch into
detents, drawers coast and knock against their stops, a keyhole cover swings
like a pendulum, a steel ball rolls through a tilting brass maze, and a hand
crank lifts the whole lid through a gear train whose teeth really mesh.

The genre is the "mysterious box on a table" school of puzzle games. The design
here — the casket, its puzzles, the story, the art and the sound — is original.

This repository also holds an unfinished rebuild of the same level in Unreal
Engine and Blender: see
[The Unreal and Blender version](#the-unreal-and-blender-version).

A third build, in Godot, has been started from the same Blender scene: see
[The Godot version](#the-godot-version).

## Play

```
npm install
npm start        # builds and serves http://localhost:5173
```

`npm run build` writes a self-contained `dist/` (`index.html` + `game.js`) that
can be hosted from any static file server.

| Action | Mouse | Touch |
| --- | --- | --- |
| Look around | drag empty space | drag empty space |
| Lean in to a face | click it | tap it |
| Lean back | scroll out, `Esc`, or the arrow button | pinch out, or the arrow button |
| Work a mechanism | drag it the way it should move | same |
| Pick something up | click it | tap it |
| Examine an item | click its slot | tap its slot |
| Use an item | drag it from its slot onto the box | same |
| Vesper Glass | click its slot or press `L` | tap its slot |
| Hint | `H` or the `?` button | the `?` button |

Hints are tiered: each press on the same puzzle says a little more.

## What is in the box

1. **The hours** — a star dial and a silvered ring of the hours on the front.
2. **The medallion** — examine it in your hands; it is not what it seems.
3. **The cupboard** — a pendulum cover, a keyhole, a sprung door.
4. **The Vesper Glass** — a lens that shows writing which is not there.
5. **Three dials** — a combination the letter only gives up under the glass.
6. **The maze** — tilt the tray; the ball is a rigid sphere rolling under gravity.
7. **The train** — two wheels are missing from a five-wheel gear train.
8. **The crank** — a ratchet, a pawl, and three and a half turns of lifting.
9. **The orrery** — three worlds to set where the glass says they belong.

## How it is built

Everything in the browser game is generated at load time: `src/` holds no
model, texture or audio files.

| File | Role |
| --- | --- |
| `src/mech.js` | One-degree-of-freedom rigid-body mechanisms at 240 Hz: hand spring, detents, return springs, Coulomb and viscous friction, end stops with restitution, one-way ratchets |
| `src/input.js` | Pointer handling; maps drags onto rotary and sliding mechanisms in their own plane of motion |
| `src/puzzles.js` | Every mechanism on the casket, the maze's ball physics and the gear-train kinematics |
| `src/casket.js`, `src/items.js`, `src/geo.js` | Procedural joinery, mouldings, hardware, gears and inventory items |
| `src/textures.js`, `src/materials.js` | Canvas-painted wood, brushed and engraved brass, perlage, leather, enamel; the lens's hidden-ink shader |
| `src/stage.js` | Room, lighting, shadows, dust, and the post chain (bloom, lens, vignette, grain, ACES) |
| `src/camera.js` | The orbiting, leaning camera rig |
| `src/audio.js` | Synthesised WebAudio foley: clicks, ratchets, drawers, rolling ball, room tone |
| `src/game.js`, `src/ui.js` | Game state, inventory, inspection view, hints, captions |

Rendering is Three.js with physically based materials and a hand-built
environment map; the bundle is produced by esbuild.

### Picture quality

The scene is drawn into a 4x multisampled HDR target, supersampled 1.5x on
standard-density screens (dense screens are drawn at their own pitch, up to
2.5x), and finished with an SMAA pass on the tone-mapped image, which catches
the bright brass edges that multisampling in HDR leaves hard. If a device
cannot hold about 24 frames a second the supersampling is given up a step at a
time, never below one drawn pixel per screen pixel.

Add one of these to the URL, as `?q=name` or `#name`:

| Name | Effect |
| --- | --- |
| `high` | The normal preset for the device, never lowered |
| `ultra` | 2x supersampling, 8x multisampling, 4096 shadow map, never lowered |
| `low` | Half resolution, no antialiasing |

## The Unreal and Blender version

`blender/` and `unreal/` hold a second build of the same level, made with
Blender 5.3 and Unreal Engine 5.9. It is an experiment rather than a port: the
same casket and the same puzzles, to see what heavier tools add. All nine
puzzles can be played, through to the ending.

![The casket in the Unreal build](unreal/renders/vesperglass_3_hero.png)

![The star dial seen through the Vesper Glass](unreal/renders/vesperglass_4_dial.png)

Where the browser game generates everything in code, this build uses modelled
meshes, photographic PBR textures (CC0, from ambientCG), Lumen lighting and
reflections, and cine cameras with real depth of field. The Vesper Glass is a
brass-and-ebony object held in the scene, with a lens that magnifies what is
behind it, instead of a screen effect.

![The maze under the lid's glass](unreal/renders/maze_2_rolling.png)

The maze in the lid keeps the browser game's ball physics, number for number,
stepped 480 times a second in a Blueprint. When the ball drops, two doors
spring open on the back of the casket.

![The back of the casket, opened](unreal/renders/maze_4_back_open.png)

Behind the doors is a train of five wheels with two missing. Every wheel is a
modelled part with cut teeth, and the teeth really mesh: each wheel's angle is
its neighbour's times the ratio of their teeth. A wheel taken in hand floats
in front of the train and is offered to a spindle. The wrong wheel is shown
failing rather than refused: the small one spins free on the great wheel's
spindle, and the great one jams on its neighbours' teeth. A wheel that fits
drops in and turns a little to find its neighbours' teeth. The first wheel
turns under a finger against a ratchet, so the player can see how far the
motion carries.

![The small wheel on the wrong spindle](unreal/renders/train_6_too_small.png)

![The whole train](unreal/renders/train_9_stiff.png)

The crank from the drawer fits the square boss of the first wheel. Winding it
is heavy: the wheel comes on at its own pace however fast the hand circles.
As it turns, the camera draws back, the lid climbs on four lead screws whose
threads stand still where they pass through the deck, the orrery rises out of
a velvet well, and the tell-tale's hand swings from SHUT to OPEN. The
underside of the lid is a night sky in blue enamel and gilt.

![The lid climbing as the crank is wound](unreal/renders/lift_4_orrery_rising.png)

![The casket open](unreal/renders/lift_5_open.png)

![The orrery on its table](unreal/renders/lift_6_orrery.png)

The three worlds of the orrery are pushed round the sun by hand, each arm
clicking through twelve stations. Where they belong is shown only by the
Vesper Glass: through its lens the table carries signs that are not there
otherwise, and each world's ghost hangs in the air where it stood that
winter. The ghosts are real meshes that only the lens's material can see.
With the worlds in place the sun opens like a bud and the first star rises
out of it.

![A world pushed into its ghost, seen through the glass](unreal/renders/orrery_in_ghost.png)

![The star risen from the opened sun](unreal/renders/orrery_star.png)

The casket is walked round with the mouse. From the whole-casket view a drag
on the bare table turns the camera about the box, and a click on any side
leans in to it; scrolling out steps back to stand before the side just left.

![The left side and the front, from the walk round](unreal/renders/walk_round_left.png)

![The back and the left side](unreal/renders/walk_round_back.png)

### Open it

1. Install Unreal Engine 5.9 and open `unreal/MyProject/MyProject.uproject`.
   The first launch compiles shaders and rebuilds its caches, so it is slow.
2. In the Content Browser open the level `Vesper/Maps/L_Vesper`, then press
   Play.

`blender/vesper.blend` is the source scene. Its meshes and textures are
exported to `blender/export/` and imported into the Unreal project from there.

The mouse alone is enough; the keys are shortcuts.

| Action | Input |
| --- | --- |
| Lean in to a side | click that side of the casket (front, either side, back, top) or a loose drawer |
| Read the letter | click it: the view leans in and the letter opens; click again to fold it away (with the Vesper Glass raised the click only leans in, to read through the glass) |
| Step back to the whole casket | scroll out, the arrow button (top left), or `1` (a wider view once the lid is up) |
| Walk round the casket | from the whole-casket view, drag the bare table |
| Lean in to the side you stand before | scroll in |
| Closer still | scroll in again on the front (the dial's close-up) or on the top (over the maze) |
| Front dial | `2` |
| Top, dial close-up, drawer, lock side, letter | `3`, `4`, `5`, `6`, `7` |
| Sign dials, the drawer under them | `8`, `9` |
| Over the maze, behind the casket | `M`, `0` |
| Over the orrery | `O`, or click the orrery once the lid is up |
| Tip the maze | click the glass to lean over it, then drag across it |
| Work a mechanism | drag it the way it should move |
| Pick something up | click it |
| Take a wheel in hand | behind the casket, click the wheel's slot; click it again to put the wheel away |
| Fit a wheel | with a wheel in hand, click a bare spindle |
| Fit the crank | take it in hand like a wheel, then click the first wheel's square boss |
| Wind the crank | drag it round and round, clockwise |
| Move a world | over the orrery, drag it round the sun |
| Take the star | click it |
| Examine the medallion | click its slot; click empty space to put it away |
| Vesper Glass | click its slot or press `L` |
| Hint | the `?` button (top right), or `H` |

### How far it goes

| Puzzle | State |
| --- | --- |
| 1. The hours | Playable |
| 2. The medallion | Playable |
| 3. The cupboard | Playable; the glass and a wheel can be taken from it |
| 4. The Vesper Glass | Playable; it shows the letter's hidden signs |
| 5. Three dials | Playable; the drawer they free holds a crank and a great wheel |
| 6. The maze | Playable; it opens the back of the casket, where two wheels are missing from the train |
| 7. The train | Playable; with both wheels fitted the train is whole, and too stiff for a finger |
| 8. The crank | Playable; winding it raises the lid and the orrery |
| 9. The orrery | Playable; setting the worlds opens the sun, and taking the star ends the game |

### What is where

| Path | Contents |
| --- | --- |
| `blender/vesper.blend` | Source scene: casket, room, props and materials |
| `blender/export/` | FBX meshes and textures for Unreal, with `manifest.json` listing pivots, materials, lights and cameras |
| `blender/renders/` | Reference renders from Blender |
| `blender/tools/` | Scripts that paint the letter's hidden layer and build the sign dials, the maze, the back face, the train's two loose wheels, the lift, the orrery and its hidden layer |
| `unreal/MyProject/` | The Unreal project; the game is under `Content/Vesper` (level, Blueprints, materials, meshes, textures, UI, audio) |
| `unreal/renders/` | Stills and Play-mode recordings from each milestone |
| `unreal/tools/` | Build and test scripts (`maze_solver.py` is a test player for the maze); `dsl/` holds text copies of ten Blueprint graphs |
| `unreal/audio_src/` | Synthesised sound effects and the script that makes them |

Unreal's `Saved/`, `Intermediate/` and `DerivedDataCache/` folders are not in
the repository; the editor recreates them.

## The Godot version

`godot/` is a rebuild of the Unreal version in Godot 4.7, written in C#,
from the same Blender scene and the same game logic. So far it holds the room, the casket,
the lighting, the mouse-only camera and all nine puzzles, through to the ending.

![The casket in the Godot build](godot/renders/hero.png)

![The letter under the Vesper Glass](godot/renders/letter_glass.png)

![The cupboard open on the eyepiece and the small wheel](godot/renders/cupboard.png)

![The Vesper Glass held up to be examined](godot/renders/eyepiece.png)

![The three dials: frosted silver with their signs inked black, on a brass plate](godot/renders/dials.png)

![The ball in the lid's maze](godot/renders/maze.png)

![The doors on the back sprung open](godot/renders/back.png)

![The train of wheels, whole](godot/renders/train.png)

![The crank on the first wheel, under the SHUT and OPEN tell-tale](godot/renders/crank.png)

![The lid climbing on its four screws as the crank is wound](godot/renders/lift.png)

![The casket open, and the orrery risen under its lid](godot/renders/open.png)

![Through the Vesper Glass: the ghosts of two worlds, and a sign on the orrery's table](godot/renders/orrery.png)

![The sun open, and the star risen out of it](godot/renders/star.png)

![The closing card](godot/renders/end.png)

It differs from the Unreal version in these ways, all deliberate:

- The letter is written as a letter, in a pen hand, with a place and date, a
  salutation, a signature and a postscript.
- The magnifying glass on the letter is gone. A pair of brass reading
  spectacles lies beside the page instead.
- The Vesper Glass is the browser game's again: a round glass that follows the
  pointer, magnifying and cooling what is under it and showing hidden writing.
- The Vesper Glass in the cupboard is an eyepiece, not a hand glass: a short
  brass barrel with a knurled band, an ebony cup for the eye and the blue
  glass in a belled front.
- The inventory pictures are rendered from the items' own models when the game
  starts, as the browser game renders its own, and a click on a slot holds the
  item up to be turned over.
- The left-hand side is seen from above the candle that stands before it, and
  the candle's highlight on the silvered dials is turned down so they can be read.
- When the lid is up the camera walks round the casket to its front, where the
  Unreal version cuts straight across to it.
- The orrery's ghosts show inside the circle of the glass on the screen, as
  shells of cold light with the signs on the table beneath them. The Unreal
  version draws them into the lens of a glass held in the hand.
- The window's bars no longer fall across the casket. The moon still lights
  the room through the window, and reaches the casket as an even cool wash.

### Open it

Install the .NET build of Godot 4.7 and the .NET SDK 8 or later, open
`godot/project.godot`, and press Play. The first launch imports the assets
and builds the C# project.

| Action | Input |
| --- | --- |
| Lean in to a side | click that side of the casket, or scroll in |
| Read the letter | click it; click again to fold it away |
| Step back | scroll out, the arrow button (top left), or `Esc` |
| Walk round the casket | from the whole-casket view, drag the bare table |
| Work a mechanism | drag it the way it should move |
| Pick something up | click it |
| Lean in closer | scroll in again on the front (the dial, or the open drawer), the right-hand side (the lock) or the left-hand side (its drawer, once loose) |
| Examine an item | click its slot; drag to turn it over; click beside it, or scroll out, to put it away |
| Tip the maze | click the lid, then the glass, to lean over it; drag across the glass and the tray tips the way you pull |
| Fit a wheel | behind the casket, scroll in on the open doors; click a wheel's slot to take it in hand (again to put it away), then click a bare spindle |
| Turn the train | drag the first wheel round, clockwise; a ratchet holds what it gains |
| Fit the crank | take it in hand like a wheel, then click the square boss of the first wheel |
| Wind the crank | drag it round and round, clockwise; the lid climbs on its screws as the hand above the wheels goes from SHUT to OPEN |
| Look inside | once the lid is up, click the opening under it, or press `O`, to lean in over the orrery |
| Move a world | drag it round the sun; it clicks through twelve stations. The Vesper Glass shows where each one belongs |
| Take the star | click it, once it has risen out of the sun |
| Use the key | with the brass tear swung aside, click the keyhole; then turn the key by hand |
| Vesper Glass | click its slot, or press `L` |
| Hint | the `?` button (top right), or `H` |

### How far it goes

| Puzzle | State |
| --- | --- |
| 1. The hours | Playable: turn the ring of the hours and the star; the drawer under the face lets go and gives up the medallion |
| 2. The medallion | Playable: held up, its upper leaf turns a quarter turn and a key unfolds |
| 3. The cupboard | Playable: the tear swings like a pendulum and catches aside, the key goes in and turns, the door springs open |
| 4. The Vesper Glass | Playable: taken from the cupboard, with a small wheel; it shows the letter's hidden signs |
| 5. Three dials | Playable: set to the letter's three signs, they free a drawer holding a crank and a great wheel |
| 6. The maze | Playable: the tray in the lid tips on two sprung axes and a steel ball rolls and knocks against the walls; through the hole in the middle, it springs two doors on the back |
| 7. The train | Playable: the small and the great wheel are offered to the two bare spindles; the wrong one spins free or jams, the right one drops in and meshes; whole, the train is too stiff for a finger |
| 8. The crank | Playable: three and a half heavy turns raise the lid on its four lead screws and bring the orrery up out of its well, its sun waking; the camera then walks round to the front of the open casket |
| 9. The orrery | Playable: the glass shows a ghost of each world and its sign on the table; with all three pushed home the sun's six petals open, the star rises, and taking it brings up the closing card. A click on the card winds the game back to the start |

Starting the game with `-- --glass` gives the Vesper Glass from the beginning.

Starting it with `-- --play` has the game play itself, from the letter to the
star, with the same pointer and key events a person makes, and print what each
step came to (51 checks, about two minutes). It is the build's own test.

### What is where

| Path | Contents |
| --- | --- |
| `godot/scripts/Mech.cs` | The one-degree-of-freedom mechanism physics, ported from `src/mech.js` |
| `godot/scripts/Interact.cs` | How the pointer takes hold of rotary and sliding parts |
| `godot/scripts/Stage.cs` | Loads the meshes, rebuilds the materials, lights the room |
| `godot/scripts/Rig.cs` | The camera: named views and the walk round the casket |
| `godot/scripts/Hud.cs` | The arrow, the hint button, the inventory and the caption |
| `godot/scripts/Main.cs` | The game: pointer, views, the first puzzle, the Vesper Glass, hints |
| `godot/scripts/Main.Items.cs` | The things carried: their models, the rendered inventory pictures, the examine view, the medallion |
| `godot/scripts/Main.Sides.cs` | The cupboard on the right-hand side and the three dials on the left |
| `godot/scripts/Main.Lid.cs` | The maze in the lid, its ball, and the doors on the back |
| `godot/scripts/Main.Back.cs` | The train of wheels behind those doors |
| `godot/scripts/Main.Lift.cs` | What the crank winds: the lid on its screws, the orrery rising, the walk round the open casket |
| `godot/scripts/Main.Orrery.cs` | The orrery: the three worlds, their ghosts, the sun opening, the star and the closing card |
| `godot/scripts/Main.Play.cs` | The scripted player: a start-to-finish test that works the game through real input |
| `godot/shaders/` | Tinted PBR, engraved metal (plain, and on a photographic metal), glass, the lens, the hidden ink and the ghosts |
| `godot/assets/` | `vesper.glb` and `vesper.json` from Blender, textures, sounds |
| `blender/tools/letter_restyle.py` | Rewrites the letter |
| `blender/tools/spectacles.py` | Models the reading spectacles beside the letter |
| `blender/tools/eyepiece.py` | Models the eyepiece in the cupboard |
| `blender/tools/export_godot.py` | Writes `godot/assets/` from `vesper.blend` |
