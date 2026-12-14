---
name: QRSLB
description: Whisper a link to the cat; it brings it to this screen.
colors:
  poster-white: "#FFFFFF"
  ink: "#0B0B0F"
  ink-soft: "#4A4A52"
  this-screen: "#00B8E6"
  the-phone: "#F0287A"
  the-link: "#FFB000"
  night: "#05070D"
  bar-track: "#EDEDF0"
  note-paper: "#FFFDF5"
typography:
  display:
    fontFamily: "Pixelify Sans, DotGothic16, ui-monospace, monospace"
    fontSize: "18cqw"
    fontWeight: 700
    lineHeight: 0.92
  headline:
    fontFamily: "Pixelify Sans, DotGothic16, ui-monospace, monospace"
    fontSize: "12cqw"
    fontWeight: 700
    lineHeight: 0.92
  title:
    fontFamily: "Pixelify Sans, DotGothic16, ui-monospace, monospace"
    fontSize: "8cqw"
    fontWeight: 500
    lineHeight: 0.92
  body:
    fontFamily: "Pixelify Sans, DotGothic16, ui-monospace, monospace"
    fontSize: "4.6cqw"
    fontWeight: 400
    lineHeight: 1.3
  button:
    fontFamily: "Pixelify Sans, DotGothic16, ui-monospace, monospace"
    fontSize: "4.4cqw"
    fontWeight: 600
  label:
    fontFamily: "Pixelify Sans, DotGothic16, ui-monospace, monospace"
    fontSize: "3.6cqw"
    fontWeight: 400
    letterSpacing: "0.1em"
rounded:
  none: "0"
spacing:
  pixel: "4px"
  edge: "6cqw"
  gap-sm: "2cqw"
  gap-md: "2.4cqw"
  gap-lg: "4cqw"
components:
  button-outline:
    backgroundColor: "{colors.poster-white}"
    textColor: "{colors.ink}"
    rounded: "{rounded.none}"
    padding: "1.8cqw 3.4cqw"
    typography: "{typography.button}"
  button-solid:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.poster-white}"
    rounded: "{rounded.none}"
    padding: "1.8cqw 3.4cqw"
    typography: "{typography.button}"
  button-hover:
    backgroundColor: "{colors.the-link}"
    textColor: "{colors.ink}"
  qr-sticker:
    backgroundColor: "{colors.poster-white}"
    rounded: "{rounded.none}"
    padding: "1.4cqw"
    width: "37cqw"
  countdown-bar:
    backgroundColor: "{colors.bar-track}"
    height: "1.6cqw"
  link-note:
    backgroundColor: "{colors.note-paper}"
    textColor: "{colors.ink}"
    padding: "2.4cqw"
    width: "44cqw"
---

# Design System: QRSLB

## Overview

**Creative North Star: "The Only Honest Light"**

The page is a rendered night street in a future Tokyo run by a state that watches everyone. Every light on it sells something or watches someone: telescreens, curfew banners, the approved companies' billboards, cameras with red eyes. One light box, hung off a building on the right, tells the truth. It is pure white, hand-made in pixels, with a cat at its centre and a QR code taped beside it. That box is the app.

The system has two materials that never mix. The street is hyper-real: a static Cycles render with wet asphalt, haze, depth of field and neon. The poster is flat 2D pixel work, projected onto the rendered light box so it sits in the scene. Nothing on the poster is glossy, gradiented or rounded, and nothing in the street is pixelated. The poster's layout is loose on purpose: things are placed by hand, tilted a few degrees and taped down, never centred on a grid.

The cat leads the poster, the QR follows. Copy is short and plain; the one line of character is "The cat brought you something." The poster lives in the same light as the street: lamps above it, a soft bloom, falloff to the frame and a rare buzz, while the street's signs flicker less often than real neon so the two meet in the middle.

**Key Characteristics:**
- Pure white poster (#FFFFFF), never cream or beige.
- Pixel type and a pixel cat; hard square edges everywhere on the poster.
- Three accents with fixed meanings: cyan for this screen, magenta for the phone, amber for the link and the time left.
- A loose, hand-placed composition with small rotations (-4° to +5°).
- A real rendered street around it, lit by neon that flickers, with the regime's world in every sign.

## Colors

A white poster and black ink, with three accents that each mean one thing and only that thing.

### Primary
- **This Screen** (#00B8E6): the desktop's side of the exchange. The waiting dot, focus rings, one piece of tape on the QR. If it is cyan, it is about this computer.

### Secondary
- **The Phone** (#F0287A): the phone's side. The word "cat." in the headline (the cat is how the phone reaches you), the paired dot, link hover, errors.

### Tertiary
- **The Link** (#FFB000): the thing being carried and the time it has left. The countdown bar, the dashed border of the received link, button hover, text selection, the other piece of tape.

### Neutral
- **Poster White** (#FFFFFF): the light box face. The whole poster ground, nothing else.
- **Ink** (#0B0B0F): headline, QR modules, button borders, the cat's outline.
- **Soft Ink** (#4A4A52): the secondary line of the headline, the poster number, status, time, links.
- **Bar Track** (#EDEDF0): the empty part of the countdown.
- **Note Paper** (#FFFDF5): the slip of paper the received link is written on. The one warm surface, and only for that.
- **Night** (#05070D): behind the street plate before it loads, and the flat fallback.

### Named Rules
**The One Meaning Rule.** Each accent stands for one thing (this screen, the phone, the link). Never use an accent for decoration or to make something "pop".

**The White Means White Rule.** The poster is #FFFFFF. No beige, cream, paper texture or off-white ground on the poster face.

**The No Violet Rule.** No violet or lavender anywhere in the page's own design, including the neon of the rendered street.

## Typography

**Display Font:** Pixelify Sans (with DotGothic16, then the system monospace)
**Body Font:** Pixelify Sans
**Japanese on the street:** Zen Kaku Gothic New, Dela Gothic One, Reggae One, RocknRoll One, M PLUS Rounded 1c (rendered into the plate, never live text)

**Character:** One pixel face does everything on the poster, as if one person lettered it. Weight and size carry the hierarchy, not a second family.

### Hierarchy
All poster sizes are in `cqw`, a share of the poster's own width, so the poster scales as one picture wherever it hangs.
- **Display** (700, 18cqw, 0.92): the last word of the headline ("cat."), in The Phone.
- **Headline** (700, 12cqw, 0.92): the first word ("Whisper").
- **Title** (500, 8cqw, 0.92): the connecting words ("to the"), in Soft Ink, indented.
- **Body** (400, 4.6cqw): the status line.
- **Button** (600, 4.4cqw): every button on the poster.
- **Label** (400, 3.2 to 3.6cqw, 0.1em when vertical): the poster number, the time left, the about and source links.

### Named Rules
**The One Hand Rule.** One family on the poster. A second face appears only inside the rendered street.

## Layout

The street fills the window (`object-fit: cover` on a 1920×1200 plate) and drifts up to 10px sideways and 6px vertically against the pointer. The poster is projected onto the rendered light box with a CSS `matrix3d` built from the box's four corners (`board_quad.json`), so it sits in the street's perspective at any window size.

Inside the poster (3:4), every piece is placed absolutely in `cqw` from a 6cqw edge: headline top left, the QR sticker right of centre, the cat lower left overlapping the middle, status and countdown along the bottom, links bottom left. Pieces overlap and tilt; the eye goes cat, headline, QR.

When the projected poster would be narrower than 280px or its corners leave the screen (phones, short windows), it comes off the wall: centred, flat, `min(92vw, 64vh)` wide, with an 8px dark frame and two hanging rods.

### Named Rules
**The Hand-Placed Rule.** Nothing on the poster is centred or aligned to a grid. Every element gets its own position and a small rotation.

## Elevation & Depth

Depth belongs to the street. It comes from the render: perspective, haze, depth of field (f/4, focused on the poster), wet reflections and light. The poster itself is flat. Its only shadow is light: a white bloom around the box (`0 0 40px 4px rgba(255,255,255,.22), 0 0 110px 30px rgba(255,244,228,.1)`) and an amber flare when a link arrives.

Signs flicker in three groups, each a separate additive light layer (`mix-blend-mode: plus-lighter`) over the steady street, so a sign's reflection in the wet road flickers with it. The poster buzzes very rarely and much more gently. Under reduced motion everything rests.

### Named Rules
**The Light Not Shadow Rule.** Poster elements never cast drop shadows. Depth on the poster is light falling on it, nothing else.

## Shapes

Square. Every corner on the poster is 0: sticker, buttons, dots, bar, the link note. A dot is a 2.4cqw square, the loading indicator is three square pixels. Borders are solid ink or dashed amber, never hairlines. The only round shapes on the page are objects in the world: the magnifying glass, lanterns, the street.

## Components

### Buttons
Blocky and pressable, like a key on an old machine.
- **Shape:** square corners (0), a thick ink border (0.8cqw).
- **Outline:** Poster White ground, Ink text, 600 weight.
- **Solid:** Ink ground, Poster White text; the main action ("Open link").
- **Hover / Focus:** hover fills with The Link (amber); press drops the button 0.5cqw; focus shows a 3px This Screen (cyan) ring, 3px out.

### Text Links
The about and source links: Soft Ink, underlined, turning The Phone (magenta) on hover, with the same cyan focus ring as buttons. Links go magenta, buttons go amber; the two never swap.

### The QR Sticker
The QR printed on a white sticker taped to the poster: 37cqw square, 1.4cqw padding, a 0.6cqw ink outline, turned 5°. One amber and one cyan strip of tape on opposite corners. When the cat bats it, it wobbles in five steps. Once the phone connects it fades to 35%.

### Status Line and Countdown
A square dot then a short sentence, tilted -1°. The dot's colour says whose move it is (cyan waiting, magenta paired, amber done). The countdown is a 1.6cqw amber bar that empties in steps of a quarter second, with the time beside it in tabular figures.

### The Link Note
The received link on a slip of Note Paper with a dashed amber border, turned 2.5°, the full URL breaking anywhere so it never overflows.

### The Cat (signature)
A 48×48 pixel sprite drawn by code at 10fps: idle with a paw that bats the QR, alert when a phone arrives, listening with cyan whisper arcs, curled up asleep across the whole bottom of the poster once something arrives (the one pose added to the original drawing; the envelope pose is no longer used on the poster), asleep sitting up with z's when the session expires. It is the centre of the poster and the first thing the eye lands on.

### The Phone Page (`/phone`)
The poster's other half, in the hand that scanned it: the whole screen is Poster White, with no street behind it. The same pixel face and the same accents, sized in px for a phone (headline 52 to 76px, "cat." 72 to 112px). The headline sits top left, hand-tilted like the poster's. The link box and the main button sit at the bottom, in thumb reach, with the session number top right.
- **The cat** is the same sprite (`/static/cat.js`), mirrored to face the words, and it sits on whatever is below it: the link box while you write, the sent link afterwards, the note when something goes wrong. It waits while the screens find each other, perks up when they are paired, listens with cyan whisper arcs while you type, carries the envelope once the link has gone, and sleeps on any error.
- **Link box:** a 3px ink border, square, with a Paste button beside its label where the phone allows reading the clipboard. Enter sends.
- **Main button:** "Whisper the link", solid ink, full width, 52px tall.
- **Sent:** the link on a dashed amber slip, turned 1.5°. Copy is plain: "The cat has your link." and "You can close this tab."

### The Magnifying Glass (signature)
It hangs on a string from the oden stall's roof and glints once every 14 seconds. Picking it up swings it off the string into your hand (it turns and grows on the way; only the empty string is left hanging) and turns the pointer into a brass lens (190px, 9px brass rim, wooden handle). Through it the street is shown at 2× from a second render in which every sign, screen, ad and notice is itself in English. Over the poster the glass goes clear. Escape or a click puts it back. Translations are also announced to screen readers.

## Do's and Don'ts

### Do:
- **Do** keep the poster face #FFFFFF and the street the only source of colour atmosphere.
- **Do** give each accent its one meaning: cyan this screen, magenta the phone, amber the link and time.
- **Do** size poster content in `cqw` so it scales with the poster as one image.
- **Do** tilt and overlap poster elements by hand (within about ±5°).
- **Do** keep everything the regime owns (screens, ads, notices) inside the render, in Japanese, with its English reachable through the glass.
- **Do** let every animation stop under `prefers-reduced-motion`.

### Don't:
- **Don't** use beige, cream or off-white on the poster.
- **Don't** centre the QR or make it the hero; the cat leads.
- **Don't** add taglines or slogans to the poster beyond the headline and "The cat brought you something."
- **Don't** round corners, add gradients or drop shadows on the poster.
- **Don't** use violet or lavender anywhere.
- **Don't** pixelate the street or render the poster realistically; the two materials stay apart.

### The received poster

Top to bottom: the heading ("The cat brought you something."), then one wide dashed amber box with the start of what came (two lines at most, cut with an ellipsis), then a row of small buttons (Open link or Copy text, and New whisper). The sleeping cat fills the lower half. A footer runs along the bottom of the poster in every state: one plain line ("Nothing you send is kept, not even by the cat.") with the about and source links on the right.

### The paper pages (About, The street)

Motion lives in `/static/sheet.js`, in pixel steps (`steps()`), and is decoration only: with no JavaScript or under reduced motion every word is simply there. The title drops in letter by letter, sections step in once as they come into view, heading squares blink on, and the header cat wakes under the pointer and carries a letter when tapped. About: the small cat carries an envelope from a pink phone to a cyan screen along a dashed amber line. The street: a full-bleed band of the real street and poster (`og.jpg`) pans slowly under rain; the timeline line draws down through the years; the night's message is typed onto a dashed amber note, held seven seconds, then forgotten, with "read it again".
