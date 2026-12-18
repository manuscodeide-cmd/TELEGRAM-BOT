# HASSLE Market 2.0 — redesign notes

## Design systems

The Mini App now has four complete themes with independent component geometry and hierarchy:

- **Graphite** — dark, compact, technical surfaces and tighter geometry.
- **Paper** — warm editorial surface, serif display hierarchy and restrained borders.
- **Slate** — cool blue-grey palette, more spacious rounded cards and soft elevation.
- **Custom Accent** — neutral product shell with a user-selectable accent color.

Theme choice is stored in localStorage and synchronized through `/api/theme`. Legacy theme IDs remain accepted by the API and are migrated to the closest new theme in the client.

## Shared UI updates

- HASSLE Market naming and a new SVG brand mark.
- Shared semantic tokens for surfaces, text, borders, accent, status colors, radii and shadows.
- Theme-aware buttons, navigation, cards, fields, privilege badges, tags, modal surfaces and loading states.
- Skeleton shimmer for feed placeholders; the splash loader uses a restrained one-pass entrance.
- Responsive card geometry and safe-area-aware layout rules remain in place.

## Favorite button positioning

Favorite controls are now always children of the listing `.pic` media frame. The previous plate-specific placement in `.tb` and its `bottom: calc(100% + ...)` positioning workaround were removed from the render structure. The control is anchored to the media frame with `position:absolute; top/right`, so image aspect ratio, text length and grid row height do not affect its position.

## Compatibility and retained data

- Existing APIs and marketplace data model were not replaced.
- Existing theme IDs are still accepted for older clients and existing database values.
- Database, encryption key, uploads and original marketplace assets are retained in this archive.
- Server №14 restriction and Telegram-only buyer/seller contact flow remain unchanged.

## Validation performed

- `python -m py_compile webapp.py bot.py deals.py` — passed.
- Inline JavaScript blocks in `index.html` checked with `node --check` — passed.
- Full pytest suite could not be collected in this environment because `aiogram` is not installed (`ModuleNotFoundError`). Run `pip install -r requirements.txt` before running the full suite on the target machine.
- Browser smoke test is updated to expect the four new themes; it requires a local Chromium/Edge installation and the Python dependencies.
