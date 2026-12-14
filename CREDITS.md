# Credits

QRSLB's own code and original art (the poster, the pixel cat, the regime and company art, the scripts) are under the MIT licence in `LICENSE`.

## In the street render now

**Poly Haven** (CC0, no credit required, credited with thanks): https://polyhaven.com
Modular urban apartments facade, roller shutters, aircon units, electricity poles and cables, street lamps, street seating, utility boxes, trash can, crates, potted plants and planters, shrub, security cameras, street rat, gutters, manhole cover, trash bag, air duct; textures worn asphalt, concrete pavement, herringbone pavement, asphalt 02; HDRIs Shanghai Bund and Modern Buildings Night. The full list of links is in `art/polyhaven/SOURCES.txt`.

**Fonts** (SIL Open Font License 1.1), from Google Fonts:
- Pixelify Sans and DotGothic16, on the poster (served by Google Fonts, not shipped in this repo).
- Zen Kaku Gothic New, Dela Gothic One, Reggae One, RocknRoll One and M PLUS Rounded 1c, rendered into the street's signs. The font files stay in the gitignored `art/fonts`; only the rendered pictures ship.

All regime and company art (the Bureau's eye, screens, notices, the ads for Annei, Hikari, Wako, Gaisen and Tonari, the vending front) is original to this project, made by `art/scripts/gen_regime.py` and `art/scripts/gen_ads.py`.

## For the street's people and cats (not in the render yet)

These are CC-BY 4.0 and **must be credited** once they appear in the site (https://creativecommons.org/licenses/by/4.0/). The credits will be on the About page, linked from the poster, and stay here:

- "An Animated Cat" by Evil_Katz: https://sketchfab.com/3d-models/an-animated-cat-aec25699660043a29595f9572149d1e8
- "Sphynx Cat – Rigged & Animated (10 Anims)" by Animal Animator: https://sketchfab.com/3d-models/sphynx-cat-rigged-animated-10-anims-0b86bde7a8b64fd7a459035b339a790f
- "Walk-japanese-man" by ddd (endonoriko): https://sketchfab.com/3d-models/walk-japanese-man-76b94edd6770459b8ae144ba11135775
- "Melon Scan (Lowpoly remesh and enhancement)" by Dawnstar-Chronicles: https://sketchfab.com/3d-models/melon-scan-lowpoly-remesh-and-enhancement-07c6f2cff0444c8e9bbd71a7967d8a49

Animations from **Mixamo** (Adobe), used under Mixamo's licence: Walking, Walking With Shopping Bag, Talking On Phone. Only rendered frames ship; the FBX files are never redistributed (they stay in the gitignored `art/incoming`).

Characters made with **MPFB / MakeHuman** (exports CC0), with the MakeHuman system assets (CC0).

Not used: "Japanese Spiderman Walking 3d model fts" (the character is Marvel's).

## Tools

- Blender 5.3 (Cycles) renders the street; Pillow (HPND licence) makes the regime art and the web layers.
- FastAPI (MIT) and Uvicorn (BSD-3-Clause) run the backend.
- QR codes by QRCode.js 1.0.0 by davidshimjs (MIT), loaded from cdnjs.
