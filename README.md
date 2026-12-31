# https-github.com-motiondivision-motion

## فقیر کی صدا — The Call of the Faqeer

*A stop-motion claymation short film.* The world was busy with its affairs,
and a faqeer had come to awaken it.

## Deliverables

| File | What it is |
|---|---|
| `Faqeer_Ki_Sada_Claymation.mp4` | **The final film** — 2:21, 1080×1920 (9:16), 24 fps, H.264 + AAC, ~19.5 MB, social-ready |
| `faqeer_ki_sada_final.mp4` | Master encode (visually identical, ~230 MB archival copy) |
| `title.png` | Title card (Urdu calligraphy in Amiri + English subtitle) |
| `char/faqeer_design.png` | Character design sheet — the faqeer puppet, full body |
| `env/market_set.png` | Miniature-set establishing shot — the North African clay bazaar |
| `scenes/s1…s8.png` | The 8 story frames (one per scene) |
| `audio/a1…a8.mp3` | Urdu performance clips (elderly male voice, `voice-00`) |
| `make_title.py` | Title-card generator (Pillow + arabic_reshaper + python-bidi) |
| `build_film.py` | Full film assembler: timeline, stop-motion camera, ambience synth, mix, mux |
| `fonts/Amiri-Regular.ttf` | Amiri (SIL OFL) — Naskh with full Urdu coverage |

## Shot list (final film)

| # | Time | Scene | Performance beat (from the adapted script) | Camera |
|---|---|---|---|---|
| — | 0:00–0:06 | Title card | «فقیر کی صدا» + tagline | slow push-in, fade in/out |
| 1 | 0:06 | The call | اے لوگو! اے اللہ کے بندو! ذرا ٹھہرو! میری بات سنو! اپنے رب کی طرف لوٹ آؤ! | low-angle medium-wide, finger to the sky, pedestrians cross the frame |
| 2 | 0:19¾ | Allah's mercy | تم اپنے گناہوں سے کیوں ڈرتے ہو؟ … وہ تمہیں جنت دینا چاہتا ہے! | intimate MCU, hand over heart, moist eyes |
| 3 | 0:39½ | Freedom | آزاد ہو جاؤ! … بادشاہی صرف اللہ کی ہے! | powerful low angle against blue sky, raised index finger |
| 4 | 0:57¼ | The oppressed | اے غریبو! اے کمزورو! اے مظلومو! … خوش ہو جاؤ! | eye-level "phone footage", both arms open to passing people |
| 5 | 1:14¾ | The promise of justice | اللہ کا وعدہ سچا ہے! … چاہے کوئی چاہے یا نہ چاہے! | both hands on the staff, direct confrontational framing |
| 6 | 1:30 | True allegiance | اپنے دلوں سے اللہ کی بیعت کرو! … میں تیرے فیصلے پر راضی ہوں! | close, finger to heart, tear, whispered oath |
| 7 | 1:50½ | The climax | ہم اللہ کے مددگار ہیں! لَا إِلٰهَ إِلَّا اللّٰهُ! | handheld close-up, straight into the lens |
| 8 | 2:10 | The ending | اے لوگو۔۔۔ اپنے رب کی طرف لوٹ آؤ۔۔۔ ابھی وقت ہے۔ | quiet hold, world keeps moving, fade to black |

## Craft notes

- **Stop-motion feel** — every shot is animated on twos: a 12 fps animation
  grid inside a 24 fps container, with stepped (not interpolated) camera
  moves, per-shot slow push-ins/outs, cuts every ~3.3 s, and sinusoidal
  handheld wander that gently intensifies while the faqeer is speaking.
- **Character identity** — all 8 frames were generated against the same two
  anchors (character sheet + market set) to hold face, beard, turban wrap,
  patch placement, shawl and staff constant.
- **Sound** — no music, per the brief. The bed is a synthesised marketplace:
  wind gusts, distant murmur, bicycle bells, a motorcycle pass, footsteps,
  birds, and the wooden staff tapping the ground just before each speech.
  Narration sits dominant in the mix (~0.8 vs bed ~0.05–0.09), staggered so
  each scene has a breath before the voice enters.
- **Urdu voice** — an elderly male voice auditioned in Urdu and locked as
  `voice-00` for the whole series, so the faqeer sounds identical in future
  episodes.

## Rebuilding

```bash
pip install pillow numpy imageio imageio-ffmpeg arabic_reshaper python-bidi fonttools
python3 faqeer/make_title.py      # → faqeer/title.png
python3 faqeer/build_film.py      # → faqeer/faqeer_ki_sada_final.mp4
```

`build_film.py` reads shot durations from the actual audio files, so
replacing any `audio/a*.mp3` re-times the edit automatically.

## The series — «فقیر کی صدا»

Character bible for future episodes: white sculpted beard, cream turban,
faded brown kurta with beige/olive patches, dusty-blue shawl, curved wooden
staff. His face stays gentle; his words stay powerful. When he raises his
voice, he is trying to save the crowd, not scold it.

## Respectful-adaptation note

The Urdu dialogue follows the adapted performance script supplied in the
brief (a dramatisation of a reconstructed translation of the original
recording). The religious statements belong to the original speaker;
this film renders them as supplied, translated as closely as the source
permitted.
