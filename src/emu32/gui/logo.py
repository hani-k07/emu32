"""Render the Forge32 SVG for the app icon, installer, and documentation."""

from __future__ import annotations

import struct
from functools import cache
from importlib import resources

from PySide6.QtCore import QBuffer, QIODevice, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QImage, QLinearGradient, QPainter
from PySide6.QtSvg import QSvgRenderer

from emu32 import PRODUCT_NAME
from emu32.gui.theme import dark, light

SIZES = (16, 20, 24, 32, 40, 48, 64, 128, 256)


@cache
def logo_svg() -> str:
    return (resources.files("emu32.gui") / "forge32.svg").read_text(encoding="utf-8")


def draw_logo(painter: QPainter, size: float) -> None:
    renderer = QSvgRenderer(logo_svg().encode("utf-8"))
    renderer.render(painter, QRectF(0, 0, size, size))


def banner_svg(theme_name: str) -> str:
    palette = (dark if theme_name == "dark" else light).PALETTE
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="245" height="64" viewBox="0 0 245 64">\n'
        f"{logo_svg().rstrip()}\n"
        '<text x="76" y="44" font-family="Segoe UI, Helvetica, Arial, sans-serif" '
        f'font-size="38" font-weight="700" fill="{palette["text.primary"]}">{PRODUCT_NAME}</text>\n'
        "</svg>\n"
    )


@cache
def logo_image(size: int) -> QImage:
    image = QImage(size, size, QImage.Format_ARGB32_Premultiplied)
    image.fill(Qt.transparent)
    painter = QPainter(image)
    draw_logo(painter, size)
    painter.end()
    return image


def app_icon() -> QIcon:
    from PySide6.QtGui import QPixmap

    icon = QIcon()
    for size in SIZES:
        icon.addPixmap(QPixmap.fromImage(logo_image(size)))
    return icon


def ico_bytes() -> bytes:
    """The logo as a Windows .ico file with every size in SIZES (PNG entries)."""
    images = []
    for size in SIZES:
        buffer = QBuffer()
        buffer.open(QIODevice.WriteOnly)
        logo_image(size).save(buffer, "PNG")
        images.append((size, bytes(buffer.data())))
    header = struct.pack("<HHH", 0, 1, len(images))
    offset = len(header) + 16 * len(images)
    entries = b""
    for size, data in images:
        side = 0 if size == 256 else size  # 0 means 256 in an .ico directory
        entries += struct.pack("<BBBBHHII", side, side, 0, 0, 1, 32, len(data), offset)
        offset += len(data)
    return header + entries + b"".join(data for _, data in images)


def wizard_images() -> dict[str, QImage]:
    """Inno Setup wizard images at 100, 150 and 200 percent: the tall side image of the
    first and last pages (164 x 314 at 100 percent) and the small top-right image
    (55 x 55). 24-bit BMP, which every Inno Setup 6 version reads. No text: the build
    draws these offscreen, where fonts may be missing, and the wizard supplies the product name."""
    images = {}
    for scale, suffix in ((1.0, "100"), (1.5, "150"), (2.0, "200")):
        width, height = round(164 * scale), round(314 * scale)
        side = QImage(width, height, QImage.Format_RGB888)
        painter = QPainter(side)
        painter.setRenderHint(QPainter.Antialiasing)
        shade = QLinearGradient(QPointF(0, 0), QPointF(0, height))
        shade.setColorAt(0, QColor(dark.PALETTE["bg.raised"]))
        shade.setColorAt(1, QColor(dark.PALETTE["bg.base"]))
        painter.fillRect(side.rect(), shade)
        mark = round(88 * scale)
        painter.translate((width - mark) / 2, round(96 * scale))
        draw_logo(painter, mark)
        painter.end()
        images[f"side{suffix}.bmp"] = side

        size = round(55 * scale)
        small = QImage(size, size, QImage.Format_RGB888)
        small.fill(QColor(light.PALETTE["bg.base"]))  # the wizard's top bar is white
        painter = QPainter(small)
        draw_logo(painter, size)
        painter.end()
        images[f"small{suffix}.bmp"] = small
    return images
