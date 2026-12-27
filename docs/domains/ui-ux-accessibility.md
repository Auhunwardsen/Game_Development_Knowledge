# UI, UX, accessibility
Menus, HUD, input, text, contrast, subtitles, motion and translation. Primary category: `ui-ux-accessibility`. Evidence tags: **[T]** tested here, **[D]** documented (linked), **[S]** sensible starting point, not checked.

## Look up first
`python3 tools/concepts.py --brief "ui ux accessibility"`

## Rules and budgets
- Contrast: 4.5:1 text, 3:1 large text (18 pt, or 14 pt bold), 3:1 for controls and needed graphics; 7:1 high contrast mode. [D] ([WCAG 2.2](https://www.w3.org/TR/WCAG22/), [XAG 102](https://learn.microsoft.com/en-us/gaming/accessibility/xbox-accessibility-guidelines/102))
- Default text at 1080p: at least 18 px on PC, 26 px on console, scalable to 200%. [D] ([XAG 101](https://learn.microsoft.com/da-dk/gaming/accessibility/xbox-accessibility-guidelines/101))
- Allow for long translations: text grew 1.8x in a pseudo-translation; use flexible containers. [T] ([0003](../../training/suite/batches/0003/README.md))
- Every control reachable by d-pad: automatic focus missed 1 of 15 buttons; set neighbors explicitly. [T] (0003)
- Keep focus inside dialogs: in Godot it moved to all 6 buttons behind one until recursive focus was disabled on the background. [T] ([0006](../../training/suite/batches/0006/README.md))
- Subtitles: at most 2 lines of about 40 characters, speaker named at each change, size to 200%. [D] ([XAG 104](https://learn.microsoft.com/en-us/xbox/accessibility/xbox-accessibility-guidelines/104))
- At most about 3 flashes a second or 20% of the screen (swing of 10% or more); shake, blur and head bob sliders reach 0. [D] ([XAG 118](https://learn.microsoft.com/en-us/xbox/accessibility/xbox-accessibility-guidelines/118), [117](https://learn.microsoft.com/en-us/xbox/accessibility/xbox-accessibility-guidelines/117))
- Remap everything, avoid required holds or chords, at least 50% sensitivity range. [D] ([XAG 107](https://learn.microsoft.com/en-us/xbox/accessibility/xbox-accessibility-guidelines/107)) Remapping, subtitles and text size were most used by 230 disabled players. [D] ([study](https://arxiv.org/pdf/1805.11352))
- Difficulty changes at any time without losing progress ([D](https://learn.microsoft.com/en-us/xbox/accessibility/xbox-accessibility-guidelines/108)); vital cues use 2 senses, never color alone ([D](https://learn.microsoft.com/en-us/xbox/accessibility/xbox-accessibility-guidelines/103)).
- Add a view that prints what the screen reader would say (Ren’Py). [D] ([0009](../../training/suite/batches/0009/README.md))

## Across engines and text
- Godot: Control focus neighbors, containers, `tr()`; Unreal: UMG/CommonUI, `FText`; Unity: UI Toolkit or uGUI. Screen reader support differs; test with a real one. [S]
- UI origin is top left in Godot and Unreal but uGUI is Y up. [S]
- Plurals: use CLDR categories (zero, one, two, few, many, other) through [Fluent](https://projectfluent.org/fluent/guide/selectors.html) [D], or ICU or gettext [S].
- Right to left (Arabic, Hebrew): mirror layout, keep numbers and Latin runs left to right, use a font and shaper that join Arabic letters; test a real string. [S]

## Common failures
- Controller stuck -> missing neighbor -> walk the focus graph.
- Clipped text -> fixed sizes -> containers and pseudo-localization.
- Unreadable HUD on bright scenes -> contrast measured on one background -> add a backing plate.
- Reversed or disconnected Arabic -> no shaping or bidi -> engine text server, not per-glyph drawing.
- Prompt shows wrong button after remap -> hard-coded glyph -> read the binding.

## Checks
`voice/subtitle_readable`, `voice/subtitle_starts_with_speech`, `explosion/no_strobing`, `telegraph/shape_tells_them_apart`, `telegraph/visible_on_every_ground`. Engine lab `t_ui`, `t_dialog` in [`lab.gd`](../../lab/godot/lab.gd) via [`lab/run_lab.sh`](../../lab/run_lab.sh)` APPS_DIR`.

- Room for translated labels depends on the English length: up to 10 letters twice as wide, 11 to 20 about 1.7 times, 21 to 50 about 1.5, longer 1.3 to 1.4. Measured on 49,271 texts in 72 languages; 30% everywhere cut off a quarter of the short ones. [T] ([0015](../../training/suite/batches/0015/README.md))
- Give shake, bob, blur, speed lines and moving backgrounds separate switches, plus the field of view. [D] ([0015](../../training/suite/batches/0015/README.md))

## Workflow and links
[Skill guide](../../skills/game-development-systems/SKILL.md), [integration contract](../INTEGRATION_CONTRACT.md). Needs: action names, state, string IDs. Related: [narrative](single-player-narrative.md), [inventory](gameplay-progression-inventory.md), [sound](sound-design-spatial-audio.md).

## Limits
Screen readers, right-to-left layout, consoles and real users are untested. Compliance needs an actual audit. Do not copy proprietary interfaces.
