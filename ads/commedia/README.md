# Dante's Liquors · The Commedia

![The nine posters](overview.jpg)

Nine ads, one story: the store is called Dante's, so every bottle gets its own place in Dante's *Divine Comedy*. Each one is an old book engraving printed in two inks on coloured paper, with the store's real bottle in full colour in the middle of it.

Captions, hashtags and alt text are in **[`social-media-descriptions.txt`](social-media-descriptions.txt)**.

## Prices

Every price was read off the handwritten shelf tag in the store photos in [`../_build/photos`](../_build/photos). "Sale" is only on the ones whose tag says SALE. **Check them against the shelf before you post.**

| # | Headline | Product | Price | Tag seen in |
|---|---|---|---|---|
| 01 | Enter here. | La Puerta Negra Reposado, 1 L | **$14.99** | IMG_6663, 6664, 6718 |
| 02 | The silver key. | La Puerta Negra Blanco, 1 L | **$13.99** | IMG_6718 |
| 03 | Two souls, one price. | Patrón Reposado, 375 mL | **2 for $41.99** | IMG_6713 |
| 04 | Never travel alone. | Casamigos 2-Pack, 2 × 375 mL | **$39.99** · Sale | IMG_6718 |
| 05 | First light. | Teremana Blanco, 1 L | **$29.99** | IMG_6717 |
| 06 | Heaven-sized. | Absolut Vodka, 1.75 L | **$32.99** | IMG_6717 |
| 07 | Hell froze over. | Frïs Vodka, 1.75 L | **$10.99** · Sale | IMG_6717, 6718 |
| 08 | The lowest circle. | Barton Vodka, 1.75 L | **$10.49** · Sale | IMG_6718 |
| 09 | All ye who enter here pay these prices. | All eight | the list | all of the above |

## Files in each folder

| File | Size | Use for |
|---|---|---|
| `feed_4x5.jpg` | 1080×1350 | Instagram / Facebook feed (use this first) |
| `square_1x1.jpg` | 1080×1080 | Grid, Facebook, Google Business Profile |
| `story_9x16.jpg` | 1080×1920 | Stories, WhatsApp Status (top and bottom kept clear for the app's buttons) |
| `reel_9x16.mp4` | 1080×1920, 30 fps | Reels / TikTok / Shorts, 6 s (price list 8 s). Silent, so add a sound in the app |
| `wide_16x9.jpg` | 1920×1080 | X, Facebook link posts |
| `window_display_3840x2160.png` | 3840×2160 | In-store window monitors (same rotated layout as the current ones) |

## Where each scene comes from

| Ad | In the poem |
|---|---|
| Enter here. | *Inferno* III: the gate of Hell, "abandon all hope, ye who enter here" |
| The silver key. | *Purgatorio* IX: the angel at the gate holds a gold key and a silver key |
| Two souls, one price. | *Inferno* V: Paolo and Francesca, blown around together by the wind |
| Never travel alone. | *Inferno* I: Dante meets Virgil, his guide |
| First light. | *Purgatorio* I: dawn on the shore under the mountain |
| Heaven-sized. | *Paradiso* XXVIII: nine rings of light |
| Hell froze over. | *Inferno* XXXII: the bottom of Hell is a frozen lake |
| The lowest circle. | *Inferno* XI: Virgil explains the circles below |

## How they're made

The Forge puts type and effects over a photo. This set is built the other way round:

1. **The bottles** are cut out of the store photos by hand-tuned outlines, straightened and upscaled (`products.py`). They are the real bottles. Print too small for the camera was re-set or softened, the Barton cap was borrowed from the bottle next to it, and the soccer event emblem on the Casamigos box was left out.
2. **The worlds** are real 3D scenes (`scenes.py`): gate, keyhole, agave field, island, clouds, ice, pit.
3. **The engraving** (`engrave.py`, `press.py`) turns the light in each scene into ink: every shadow is made of lines that follow the shape and get thicker as it gets darker. There is no filter and no AI picture.
4. **The Reels** (`reel.py`) re-engrave every frame, so the light, wind and water move through the lines.

## Changing a price

Prices and words are in [`_build/series.py`](_build/series.py). Change the number there (and in the price list lower down), then rebuild. Needs Python 3.11+, Node with Playwright, and ffmpeg:

```sh
cd ads/commedia/_build
sh setup.sh                             # Python packages + fonts, once
python3 gb.py all p45,sq,st,wide,win    # 3D scenes (about 30 minutes, once per layout)
python3 ads.py all all                  # the still ads
python3 reel.py barton                  # one Reel
python3 finish.py stills,window,reels,overview
```

Working files go to `_build/work/`, which git ignores.
