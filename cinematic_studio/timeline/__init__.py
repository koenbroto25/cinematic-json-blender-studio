"""Timeline modules — W5.

Shared rational FPS, frame-accurate timing, scene/shot sequencing,
layer ordering, 2D/3D synchronization, transitions, duration validation.
"""

from .timebase import Timebase
from .composer import Timeline, Scene, Shot, Composer

__all__ = ["Timebase", "Timeline", "Scene", "Shot", "Composer"]
