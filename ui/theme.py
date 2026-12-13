import functools
import math
import os
import pygame

from config import DATA_DIR
from ui.localization import LocalizedFont, translate


BACKGROUND = (14, 21, 29)
TOPBAR = (20, 29, 38)
PANEL = (22, 32, 41)
PANEL_ALT = (28, 40, 50)
CARD = (32, 46, 57)
CARD_HOVER = (42, 59, 69)
EDGE = (62, 81, 91)
TEXT = (231, 234, 227)
MUTED = (154, 171, 177)
GOLD = (218, 180, 103)
GREEN = (111, 164, 129)
RED = (191, 107, 100)
BLUE = (91, 145, 171)


_FONT_SCALE = 1.0


def set_scale(scale):
    global _FONT_SCALE
    value = max(0.85, min(1.4, scale))
    if value != _FONT_SCALE:
        _FONT_SCALE = value
        _cached_font.cache_clear()


@functools.lru_cache(maxsize=48)
def _cached_font(size, bold):
    family = pygame.font.match_font("segoeui") or pygame.font.match_font("arial")
    typeface = pygame.font.Font(family, size) if family else pygame.font.Font(None, size)
    typeface.set_bold(bold)
    return typeface


def font(size, bold=False):
    return LocalizedFont(_cached_font(max(9, round(size * _FONT_SCALE)), bold))


def rounded_panel(surface, rect, fill=PANEL, border=EDGE, radius=8, width=1):
    pygame.draw.rect(surface, fill, rect, border_radius=radius)
    if border:
        pygame.draw.rect(surface, border, rect, width, border_radius=radius)


@functools.lru_cache(maxsize=256)
def _load_flag(country_id):
    path = os.path.join(DATA_DIR, "flags", f"{country_id}.png")
    if not os.path.isfile(path):
        return None
    return pygame.image.load(path)


def _draw_flag_stripes(surface, colors, vertical=False, weights=None):
    extent = surface.get_width() if vertical else surface.get_height()
    weights = weights or [1] * len(colors)
    total_weight = sum(weights)
    offset = 0
    for color, weight in zip(colors, weights):
        next_offset = offset + weight
        start = round(extent * offset / total_weight)
        end = round(extent * next_offset / total_weight)
        rect = (
            pygame.Rect(start, 0, end - start, surface.get_height())
            if vertical
            else pygame.Rect(0, start, surface.get_width(), end - start)
        )
        pygame.draw.rect(surface, color, rect)
        offset = next_offset


def _draw_flag_star(surface, center, outer_radius, inner_radius, color):
    points = []
    for index in range(10):
        angle = -math.pi / 2 + index * math.pi / 5
        radius = outer_radius if index % 2 == 0 else inner_radius
        points.append((
            round(center[0] + math.cos(angle) * radius),
            round(center[1] + math.sin(angle) * radius),
        ))
    pygame.draw.polygon(surface, color, points)


@functools.lru_cache(maxsize=32)
def _load_ww1_flag(country_id):
    width, height = 180, 120
    surface = pygame.Surface((width, height))
    # Austria-Hungary had no single national flag; use Habsburg imperial colors.
    stripe_flags = {
        "austria": ([(24, 25, 28), (242, 195, 53)], False, None),
        "belgium": ([(20, 20, 20), (246, 205, 51), (190, 41, 48)], True, None),
        "france": ([(35, 83, 163), (245, 245, 236), (206, 50, 55)], True, None),
        "germany": ([(26, 27, 29), (244, 241, 229), (181, 47, 49)], False, None),
        "italy": ([(48, 132, 79), (245, 245, 236), (191, 47, 51)], True, None),
        "portugal": ([(13, 105, 62), (195, 41, 46)], True, [2, 3]),
        "russia": ([(245, 245, 238), (52, 85, 151), (190, 48, 53)], False, None),
        "spain": ([(186, 39, 43), (243, 197, 50), (186, 39, 43)], False, [1, 2, 1]),
        "serbia": ([(187, 43, 48), (59, 82, 143), (245, 242, 228)], False, None),
    }
    if country_id in stripe_flags:
        colors, vertical, weights = stripe_flags[country_id]
        _draw_flag_stripes(surface, colors, vertical, weights)
        if country_id == "portugal":
            pygame.draw.circle(surface, (237, 193, 62), (72, height // 2), 18)
            pygame.draw.ellipse(surface, (193, 41, 46), (65, 47, 15, 26))
            pygame.draw.rect(surface, (241, 238, 221), (68, 51, 9, 17))
        return surface

    if country_id == "japan":
        surface.fill((245, 245, 238))
        pygame.draw.circle(surface, (183, 41, 48), (width // 2, height // 2), 34)
        return surface

    if country_id == "turkey":
        surface.fill((190, 39, 48))
        pygame.draw.circle(surface, (245, 245, 238), (69, 60), 29)
        pygame.draw.circle(surface, (190, 39, 48), (82, 52), 24)
        _draw_flag_star(surface, (111, 43), 12, 5, (245, 245, 238))
        return surface

    if country_id == "usa":
        surface.fill((245, 245, 238))
        stripe_height = height / 13
        for index in range(13):
            if index % 2 == 0:
                pygame.draw.rect(
                    surface, (183, 43, 48),
                    (0, round(index * stripe_height), width,
                     round(stripe_height * (index + 1)) - round(index * stripe_height)),
                )
        canton = pygame.Rect(0, 0, 72, round(stripe_height * 7))
        pygame.draw.rect(surface, (48, 69, 118), canton)
        for row in range(6):
            for column in range(8):
                _draw_flag_star(
                    surface,
                    (
                        round(5 + column * (canton.width - 10) / 7),
                        round(5 + row * (canton.height - 10) / 5),
                    ),
                    3, 1, (245, 245, 238),
                )
        return surface

    return None


@functools.lru_cache(maxsize=512)
def _scaled_flag(country_id, size, scenario_id=None):
    source = _load_ww1_flag(country_id) if scenario_id == "ww1" else None
    if source is None:
        source = _load_flag(country_id)
    return pygame.transform.smoothscale(source, size)


def draw_flag(surface, rect, country_id, color, scenario_id=None):
    pygame.draw.rect(surface, color, rect, border_radius=3)
    source = _load_ww1_flag(country_id) if scenario_id == "ww1" else None
    if source is None:
        source = _load_flag(country_id)
    if source is None:
        pygame.draw.rect(surface, (225, 228, 219), rect, 1, border_radius=3)
        pygame.draw.rect(surface, (8, 14, 19), rect, 1, border_radius=3)
        return

    scale = min(rect.width / source.get_width(), rect.height / source.get_height())
    size = (
        max(1, round(source.get_width() * scale)),
        max(1, round(source.get_height() * scale)),
    )
    flag_rect = pygame.Rect((0, 0), size)
    flag_rect.center = rect.center

    surface.blit(_scaled_flag(country_id, size, scenario_id), flag_rect)
    pygame.draw.rect(surface, (225, 228, 219), flag_rect, 1, border_radius=2)
    pygame.draw.rect(surface, (8, 14, 19), flag_rect, 1, border_radius=2)


def section_label(surface, text, position, size=11, color=GOLD):
    label = font(size, True).render(translate(text).upper(), True, color)
    surface.blit(label, position)
    return label.get_rect(topleft=position)


def fit_text(surface, text, max_width, size, color=TEXT, bold=False):
    text = translate(text)
    current_size = size
    typeface = font(current_size, bold)
    while current_size > 9 and typeface.size(text)[0] > max_width:
        current_size -= 1
        typeface = font(current_size, bold)
    return typeface.render(text, True, color)
