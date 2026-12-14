# How the street is made

The desktop page's street is one rendered picture plus three flicker layers and two small JSON files. Everything comes from scripts in `art/scripts`, which are in the repo. The rest of `art/` is gitignored, because it holds about 450 MB of downloaded assets and renders. Only the finished web files in `frontend/static/` ship.

## What ships

| File | What it is |
|---|---|
| `frontend/static/street.webp` | The street with the flickering signs dimmed (2880×1800). |
| `frontend/static/street_en.webp` | The same street with every sign, ad, screen and notice in English: what the magnifying glass shows. |
| `frontend/static/life/*.webm`, `*.webp`, `life.json` | The street's life: the passers-by, the patrol drone's fly-past, and the loops (the stall, the two cats, the hovering drone), and where each sits on the plate. Each is a VP9 WebM with alpha at 24 fps, plus a 12 fps animated WebP for Safari, which can't play transparent VP9. |
| `frontend/static/glow_1.webp` … `glow_3.webp` | Each flicker group's own light, including its reflection on the wet road. The page adds them on top with `mix-blend-mode: plus-lighter` and blinks each at its own rhythm. |
| `frontend/static/board_quad.json` (written by `build_street.py`, copied by `make_layers.py`) | The four screen corners of the poster's light box, in % of the frame. The page projects the poster onto them with a `matrix3d`. |
| `frontend/static/labels.json` (same) | Where each Japanese sign and the magnifying glass are on screen, with English for each sign. |

## Rebuild it

You need Blender 5.3 (Cycles, GPU) and Python 3.11 with Pillow.

1. Fetch the CC0 kit (once): `py -3.11 -I art/scripts/fetch_polyhaven.py art/polyhaven`
2. Make the regime and ad art: `py -3.11 -I art/scripts/gen_regime.py art/regime` and `py -3.11 -I art/scripts/gen_ads.py art/regime`
3. Render (the paths below are this machine's; use your Blender and repo paths):
   ```powershell
   & "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python art/scripts/build_street.py -- plate C:/Projects/QRSLB/art/renders/plate.png
   ```
   Modes: `save` (build and save `art/street.blend`, no render, about 2 minutes), `test` (50%, 48 samples), `plate` (full size, for shipping). Each render mode renders twice: once with the flicker groups dimmed and once with everything lit. Cycles light groups then split the difference into one layer per group (`plate_g1.png` … `plate_g3.png`).
4. Make the web files: `py -3.11 -I art/scripts/make_layers.py art/renders/plate.png frontend/static 2880`
5. The English street (needs `art/street.blend` from step 3, and the English art from `py -3.11 -I art/scripts/gen_en.py art/regime_en`):
   `blender -b --factory-startup art/street.blend --python art/scripts/render_en.py -- art/renders/plate_en.png`, then save it as `frontend/static/street_en.webp`.
6. The people and cats (also over `art/street.blend`; Blender is run at most two at a time):
   - `make_cast.py` builds `art/cast.blend` with MPFB (run Blender without `--factory-startup` so the MPFB extension loads).
   - `render_walkers.py -- <who> art/renders/life` renders one passer-by; `<who>` is salaryman, office_worker, courier, grandmother or student.
   - `render_cats.py -- <black|sphynx> art/renders/life` renders one cat's loop: the black cat on its crate by the stall, the Sphynx licking its paw on the air-conditioner box 10 m down the left wall.
   - `render_hover.py -- art/renders/life` renders the patrol drone that hangs over the street (hidden in the plate, whose searchlight stays); `render_drone.py -- art/renders/life` renders the one that flies down the street now and then.
   - `render_stall.py -- art/renders/life` renders the oden stall's loop as an opaque patch.
   - `py -3.11 -I art/scripts/pack_life.py art/renders/life frontend/static/life [name ...]` packs them for the page (all, or only the names given). It writes the WebP itself and has Blender's own FFmpeg encode the WebM (`encode_webm.py`), so nothing else needs installing.

The page crops the plate to fill the window, anchored 60% down (`object-position` and `fitPoster()` agree on it). On a 16:9 window about 7% of the top and 5% of the bottom are cut, so keep anything that matters between about 10% and 92% of the frame's height.

Never ship a `test` render: it is half size, and stretching it is what makes the street look blurry.

## Where things are in `build_street.py`

- **Constants at the top:** the poster's position and size (`PX`, `PY`, `PZ`, `PW`, `PH`), the camera (`CAM`), and the stall, bench and the cats' corner (crates and a dish, waiting for the animated cats).
- **Seeds:** `rnd` (7) lays out the street, `frnd` (11) picks flicker groups and border colours, `srnd` (31) picks each shop's kind and contents, `grnd` (23) places the regime's cameras. Change a seed only to reshuffle that one thing.
- **`storefront()`:** ground-floor shops. The kinds are food, goods, game and service, and unlit ones are shuttered.
- **`sign_group()`:** puts the sign being built into a flicker group (one in two signs, on average).
- **The regime block:** telescreens, the curfew banner, notices, cameras, the patrol drone.
- **`billboard()` and `billboard_lamps()`:** the companies' light boxes, and the lamps over every box including the poster's.
- **`magnifier()`:** hangs the glass on a string from the front of the oden stall's roof; if the camera cannot see it there, it tries the window ledges on the left.
- **`EN` and `REGIME`:** the English for every sign and screen. A new Japanese sign needs an entry here, or the glass cannot read it. To check, run `save` mode: it prints `LABELS n of m`, and `art/renders/labels.json` lists every sign the camera can see.

## Other scripts

- `actors.py`: retargets the Mixamo clips onto a skeleton by bone direction. `people.py` poses the market people by hand (`aim()` points a bone in the body's own forward/left/up frame) and is called from `build_street.py`.
- `render_walkers.py`, `render_cats.py`: turn everything already in the street into a holdout and the road into a shadow catcher, so the moving layers are hidden by the stall, the board and the poster exactly as they would be. Walkers also carry a soft contact shadow under the feet, since the street's neon is too diffuse to cast a clear one.
- `render_en.py`: swaps every regime picture for its twin in `art/regime_en` and rewrites every 3D sign from the `EN` table, fitted to the space the Japanese took; vertical signs run sideways.
- `look_models.py`: renders downloaded models in a plain light, to judge them.
- `inspect_rigs.py`, `inspect_facade.py`: print what is inside a model or the facade kit.
- Patch scripts (`flicker_patch.py`, `regime_patch.py`, `glass_patch.py`, `life_patch.py`) record how `build_street.py` grew. They are already applied, so don't run them again.

Credits for everything used are in `CREDITS.md`. The story behind every sign is in `WORLD.md`.
