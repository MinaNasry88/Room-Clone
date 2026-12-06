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

Everything is generated at load time: there are no model, texture or audio
files in the repository.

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
