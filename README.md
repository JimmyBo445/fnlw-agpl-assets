# fnlw-agpl-assets

Clothes and hair from the MakeHuman community's legacy **AGPL master pack**, fitted for the FNLW Promo Studio
(a Discord Activity for the FNLW wrestling league). Licensed under the **GNU Affero General Public License v3** — see LICENSE.

- `clothes/` — 204 clothing items: each `<id>.json` is the item fitted to the FNLW bodies (vertices bound to the body,
  so it follows every body type), with its pictures; `catalog.json` lists names, slots, makers and sources; `thumbs/`.
- `hair/` — 18 hair styles in the same format; `hair.json` lists them.

The originals are in MASTER_PACK_AGPL from the MakeHuman 2 asset repositories (github.com/Makehuman-2).
Left out: anatomy pieces, copies of famous characters and brands, real guns and weapons, underwear-only items,
body parts that aren't clothes, and very heavy models.

Made with the tools in the FNLW bot (fit_bind.py, agpl_fit.py, agpl_build.py), also included here in `tools/`.
