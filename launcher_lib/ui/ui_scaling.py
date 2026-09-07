"""Pure conversions for the launcher's existing screen-height baseline.

This policy preserves screen proportions, not centimetres across monitors.
Qt converts the resulting logical lengths to device pixels exactly once.
"""

from dataclasses import dataclass
import math


BASE_LOGICAL_HEIGHT = 1600.0 / 1.5


def _positive(value, fallback):
    try:
        value = float(value)
    except (TypeError, ValueError):
        return fallback
    return value if math.isfinite(value) and value > 0 else fallback


def scaled_size(base_size, scale_factor):
    """Compatibility conversion for positive control dimensions."""
    return max(1, round(base_size * scale_factor))


@dataclass(frozen=True)
class VisualScale:
    logical_height: float
    logical_dpi: float = 96.0
    dpr: float = 1.0
    screen_width: int = 0

    def __post_init__(self):
        object.__setattr__(self, 'logical_height',
                           _positive(self.logical_height, BASE_LOGICAL_HEIGHT))
        object.__setattr__(self, 'logical_dpi', _positive(self.logical_dpi, 96.0))
        object.__setattr__(self, 'dpr', _positive(self.dpr, 1.0))

    @classmethod
    def from_screen(cls, screen):
        """Snapshot QScreen once; retain no Qt objects in the scale value."""
        geometry = screen.geometry()
        return cls(geometry.height(), screen.logicalDotsPerInchY(),
                   screen.devicePixelRatio(), geometry.width())

    @property
    def scale_factor(self):
        return self.logical_height / BASE_LOGICAL_HEIGHT

    def as_legacy_context(self):
        return dict(logical_height=self.logical_height,
                    logical_dpi=self.logical_dpi, dpr=self.dpr,
                    scale_factor=self.scale_factor, screen_width=self.screen_width)

    def scaled_font(self, base_pt):
        """Return points compensating for Qt's logical DPI interpretation."""
        return base_pt * self.scale_factor * 96.0 / self.logical_dpi


@dataclass(frozen=True)
class ThemeMetrics:
    scale: VisualScale

    @classmethod
    def from_scale(cls, scale):
        return cls(scale)

    def scaled_size(self, base_size):
        return scaled_size(base_size, self.scale.scale_factor)

    def scaled_spacing(self, base_size):
        """Unlike control dimensions, spacing may legitimately be zero."""
        return max(0, round(base_size * self.scale.scale_factor))

    def scaled_font(self, base_pt):
        return self.scale.scaled_font(base_pt)
