# Forge32 brand mark

![Forge32 chip and anvil mark](images/logo.svg)

The mark combines an anvil with a chip outline. Its three colors stay the same in light
and dark themes. Keep the Forge32 wordmark separate so the icon is readable at 16 pixels.

The [architecture](../ARCHITECTURE.md#ui-and-execution-boundaries) lists the SVG source
and exports. Run the exporter after changing the source.

```bash
python scripts/make_icon.py docs/images/logo.svg
python scripts/make_icon.py docs/images/logo.png 256
python scripts/make_icon.py docs/images/banner-light.svg
python scripts/make_icon.py docs/images/banner-dark.svg
python scripts/make_icon.py build/emu32.ico
python scripts/make_icon.py build/wizard
```

The icon is part of Forge32 and is covered by the [project license](../LICENSE).
