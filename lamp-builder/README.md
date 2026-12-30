# Lamp Builder for Neon Optics

Draw your own headlights and tail lights for [Underground 2 Revived](https://nfsu2.xyz) and get them as a ready widget file. It runs on your own computer and opens in the browser.

![Lamp Builder](https://raw.githubusercontent.com/Dengazzz/neon-optics/main/lamp-builder.jpg)

## Start
1. Install [Python](https://www.python.org/downloads/) 3.10 or newer. On Windows tick **Add Python to PATH**.
2. Download [lamp-builder.zip](https://github.com/Dengazzz/neon-optics/releases/latest/download/lamp-builder.zip) and unpack it.
3. Open a terminal in that folder and install what it needs:

   ```
   python -m pip install -r requirements.txt
   ```
4. Start it: `start.bat` on Windows, `./start.sh` on Linux and macOS. The page opens at `http://127.0.0.1:5190`.

It needs a browser with WebGL2 (any current Chrome, Edge, Brave or Firefox). It was made and tested on Linux; the Windows and macOS start has not been tested yet, so please report problems.

### Show the car around the lamp (optional)
The car bodies belong to the game, so they are not included. If you have Need for Speed Underground 2 installed, read them from your own copy once:

```
python add_cars.py "C:\Games\Need for Speed Underground 2"
```

Then reload the page. Without this step everything works, the lamp is just shown without a car. Please do not share the `body_*.json` files it makes.

## Make a lamp
1. Choose the car and **Front** or **Rear** at the top. The **Lamp** list next to it has the extra lamps of that car: fog lamps, grille lamps, side markers, repeaters.
2. Choose how to start: **Ready base layout**, one of the eight ready packs, **From a photo**, or a blank sheet.
3. Pick a part on the left and draw it right on the lamp. Drag a part to move it. The **blue arrow** pulls it towards the glass or deeper.
4. The properties of the selected part are on the right: thickness, depth, colour inside the lens, light ring, soft or hard corners.
5. **To other cars…** carries the drawing to other cars and fits it to each opening.

6. **Bend a line** (F) bends any tube, wall or plate edge. **Sort into layers** puts the running light on top, the mask in the middle and the lenses deep.

Fifteen ready sets are included as examples: Matrix 26, Signature 2, X-Ray 2, Claw 2, Trident 2, Bracket 2, Hexa 2, Apex 2 and Slash 2 (all supported cars), Z Style, Z Style 2, BMW Style, BMW Style 2, Celica Classic and Celica Classic 2.

Extra lamps go into the game with the rest of the set: **Alt+L → Extra lamps**.

**Updating?** Unpack the new version into a new folder and copy your `projects` folder over.

Press **?** for all keys. Everything is saved by itself in the `projects` folder, with earlier versions in `projects/history`.

## Put it in the game
1. Press **To the game**, tick your sets and press **Build**.
2. In the game press **F9 → Settings → Widgets → Add widget** and pick `build/neon-optics-my-lamps.html` in place of the old Neon Optics. Your settings stay.
3. Get into the car you drew for. You can also choose the lamp in **Alt+L → My lamps**.

The file has all the normal Neon Optics packs plus your lamps.

## Parts
| Part | What it is |
|---|---|
| Neon, Glass, Crystal | Light tubes: milky, clear with a thin thread, cut crystal |
| Lens | Five-layer projector: bowl, light source, step, glass, shroud |
| Rectangular lens | Rectangular glass with a row of LEDs in a faceted housing. Width, height, angle, slant, housing shape and a slotted shelf can be set. Any round lens can be switched to it |
| Light blade | A flat milky strip that glows over its whole surface: plain, etched or in pixels. Ready shapes: hook, beak, corner, fins |
| Module, Bowl, Barrel | Housings around a round lens |
| Tunnel | Endless "infinity" ring for tail lights, round or with a brow |
| Plate, Cut | Steps of the housing and openings |
| Cover | Carbon, ribs or honeycomb on any area, without changing its shape |
| Reverse light | Reverse lights, as many as you like |
| LED tray | Turn signal cells in a tray of any shape |
| Wall | Keeps light out of the next part of the lamp |
| Light panel | A solid shape that glows over its whole surface, not a tube. **Chevrons ×3** adds three at once |
| Ribs | Straight ribs inside any outline. Move the outline and they fit themselves |
| Glass (housing) | Amber, red, frosted or bright chrome insert. Amber lights up with the turn signal, red with the brake light |
| Fluted lens | Lens with a fluted collar and a frosted or glowing C arc |
| Mach1 | Glowing badge |

On the Skyline rear only the rings change: the body stays stock.

## Good to know
- The server listens only on your own computer and stops half an hour after you close the page.
- Only players who install your file see your lamps, each on their own car.
- Fan-made tool, not affiliated with nfsu2.xyz or Electronic Arts. It does not change any game files.
