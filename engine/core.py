"""
SaaS Explainer Video Engine - Core Renderer
Professional-grade animated video generation using Cairo + FFmpeg + espeak-ng
"""
import cairo
import numpy as np
import subprocess
import os
import json
import math
import tempfile
import shutil
from pathlib import Path
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Tuple, Any, Callable
from enum import Enum

# ─── Constants ────────────────────────────────────────────────────────────────
DEFAULT_WIDTH = 1920
DEFAULT_HEIGHT = 1080
DEFAULT_FPS = 30

# ─── Easing Functions ───────────────────────────────────────────────────────
class Easing:
    @staticmethod
    def linear(t): return t

    @staticmethod
    def ease_in(t): return t * t

    @staticmethod
    def ease_out(t): return 1 - (1 - t) ** 2

    @staticmethod
    def ease_in_out(t):
        return 3 * t * t - 2 * t * t * t

    @staticmethod
    def ease_out_back(t):
        c1 = 1.70158
        c3 = c1 + 1
        return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2

    @staticmethod
    def ease_out_elastic(t):
        if t == 0 or t == 1: return t
        c4 = (2 * math.pi) / 3
        return 2 ** (-10 * t) * math.sin((t * 10 - 0.75) * c4) + 1

    @staticmethod
    def ease_out_bounce(t):
        n1, d1 = 7.5625, 2.75
        if t < 1 / d1: return n1 * t * t
        elif t < 2 / d1:
            t -= 1.5 / d1
            return n1 * t * t + 0.75
        elif t < 2.5 / d1:
            t -= 2.25 / d1
            return n1 * t * t + 0.9375
        else:
            t -= 2.625 / d1
            return n1 * t * t + 0.984375

    @staticmethod
    def cubic_bezier(p0, p1, p2, p3, t):
        u = 1 - t
        return (u**3 * p0 + 3 * u**2 * t * p1 + 3 * u * t**2 * p2 + t**3 * p3)


# ─── Color ────────────────────────────────────────────────────────────────────
@dataclass
class Color:
    r: float
    g: float
    b: float
    a: float = 1.0

    @classmethod
    def hex(cls, h):
        h = h.lstrip('#')
        r = int(h[0:2], 16) / 255
        g = int(h[2:4], 16) / 255
        b = int(h[4:6], 16) / 255
        a = int(h[6:8], 16) / 255 if len(h) == 8 else 1.0
        return cls(r, g, b, a)

    def to_tuple(self):
        return (self.r, self.g, self.b, self.a)

    def lighter(self, amount=0.1):
        return Color(min(1, self.r + amount), min(1, self.g + amount),
                      min(1, self.b + amount), self.a)

    def darker(self, amount=0.1):
        return Color(max(0, self.r - amount), max(0, self.g - amount),
                      max(0, self.b - amount), self.a)

    def with_alpha(self, a):
        return Color(self.r, self.g, self.b, a)


# ─── Scene Element Types ──────────────────────────────────────────────────────
class ElementType(Enum):
    RECT = "rect"
    ROUNDED_RECT = "rounded_rect"
    CIRCLE = "circle"
    TEXT = "text"
    ICON = "icon"
    LINE = "line"
    PATH = "path"
    IMAGE = "image"
    GROUP = "group"
    PARTICLE = "particle"
    CHART_BAR = "chart_bar"
    CHART_LINE = "chart_line"
    PHONE_MOCKUP = "phone_mockup"
    BROWSER_MOCKUP = "browser_mockup"
    DASHBOARD_MOCKUP = "dashboard_mockup"
    RIBBON = "ribbon"
    FLOW_LINES = "flow_lines"
    EMAIL_INBOX = "email_inbox"
    AI_POPUP = "ai_popup"
    OUTBOX = "outbox"
    INTEGRATION_LOGOS = "integration_logos"


# ─── Element ──────────────────────────────────────────────────────────────────
@dataclass
class Element:
    id: str
    type: ElementType
    x: float = 0
    y: float = 0
    w: float = 200
    h: float = 100
    color: Color = field(default_factory=lambda: Color(1, 1, 1))
    text: str = ""
    font_size: float = 24
    font_family: str = "Open Sans"
    font_weight: str = "normal"
    text_color: Color = field(default_factory=lambda: Color(0.1, 0.1, 0.1))
    text_align: str = "center"
    radius: float = 0
    stroke_color: Optional[Color] = None
    stroke_width: float = 0
    opacity: float = 1.0
    rotation: float = 0
    scale: float = 1.0
    # Animation state (0=start, 1=end of entrance)
    anim_in: float = 1.0
    anim_out: float = 0.0
    anim_in_type: str = "fade"
    anim_out_type: str = "fade"
    # Extra props for complex elements
    props: Dict = field(default_factory=dict)
    # Children for groups
    children: List['Element'] = field(default_factory=list)

    def get_pos(self):
        return (self.x, self.y)

    def get_center(self):
        return (self.x + self.w / 2, self.y + self.h / 2)


# ─── Scene ────────────────────────────────────────────────────────────────────
@dataclass
class Scene:
    name: str
    duration: float  # seconds
    background: Color = field(default_factory=lambda: Color(0.98, 0.98, 0.98))
    elements: List[Element] = field(default_factory=list)
    voiceover: str = ""
    transition_in: str = "fade"
    transition_out: str = "fade"
    transition_duration: float = 0.5
    # Background gradient
    bg_gradient: Optional[Tuple[Color, Color, str]] = None  # (color1, color2, direction)
    # Particles
    particle_config: Optional[Dict] = None
    # Camera (zoom/pan) — cinematic motion
    camera_zoom: float = 1.0  # starting zoom level
    camera_zoom_end: Optional[float] = None  # ending zoom (None = no zoom)
    camera_x: float = 0.0  # camera pan offset (center)
    camera_y: float = 0.0
    camera_x_end: Optional[float] = None
    camera_y_end: Optional[float] = None
    # Ken Burns effect for screenshot/hero images
    ken_burns: bool = False


# ─── Style ────────────────────────────────────────────────────────────────────
@dataclass
class Style:
    name: str = "default"
    primary: Color = field(default_factory=lambda: Color.hex("#2563EB"))
    secondary: Color = field(default_factory=lambda: Color.hex("#7C3AED"))
    accent: Color = field(default_factory=lambda: Color.hex("#F59E0B"))
    bg_light: Color = field(default_factory=lambda: Color.hex("#F8FAFC"))
    bg_dark: Color = field(default_factory=lambda: Color.hex("#0F172A"))
    text_light: Color = field(default_factory=lambda: Color.hex("#1E293B"))
    text_dark: Color = field(default_factory=lambda: Color.hex("#F1F5F9"))
    text_muted: Color = field(default_factory=lambda: Color.hex("#64748B"))
    success: Color = field(default_factory=lambda: Color.hex("#10B981"))
    danger: Color = field(default_factory=lambda: Color.hex("#EF4444"))
    font_heading: str = "DejaVu Sans"
    font_body: str = "DejaVu Sans"
    font_mono: str = "DejaVu Sans Mono"
    corner_radius: float = 12
    shadow_blur: float = 20

    def primary_hex(self):
        return f"#{int(self.primary.r*255):02x}{int(self.primary.g*255):02x}{int(self.primary.b*255):02x}"

    def secondary_hex(self):
        return f"#{int(self.secondary.r*255):02x}{int(self.secondary.g*255):02x}{int(self.secondary.b*255):02x}"

    def accent_hex(self):
        return f"#{int(self.accent.r*255):02x}{int(self.accent.g*255):02x}{int(self.accent.b*255):02x}"


# ─── Renderer ─────────────────────────────────────────────────────────────────
class Renderer:
    """Core frame renderer using Cairo"""

    def __init__(self, width=DEFAULT_WIDTH, height=DEFAULT_HEIGHT, fps=DEFAULT_FPS):
        self.width = width
        self.height = height
        self.fps = fps
        self.temp_dir = None
        self.style = Style()

    def init_temp(self, name="render"):
        self.temp_dir = tempfile.mkdtemp(prefix=f"saas_video_{name}_")
        os.makedirs(os.path.join(self.temp_dir, "frames"), exist_ok=True)
        return self.temp_dir

    def cleanup_temp(self):
        if self.temp_dir and os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)

    def create_surface(self):
        surface = cairo.ImageSurface(cairo.FORMAT_ARGB32, self.width, self.height)
        ctx = cairo.Context(surface)
        # Cairo default coordinate: top-left origin
        return surface, ctx

    def save_frame(self, surface, frame_num):
        path = os.path.join(self.temp_dir, "frames", f"frame_{frame_num:06d}.png")
        surface.write_to_png(path)
        return path

    # ── Background ───────────────────────────────────────────────────────────
    def draw_background(self, ctx, scene, progress=0):
        if scene.bg_gradient:
            c1, c2, direction = scene.bg_gradient
            self._draw_gradient(ctx, 0, 0, self.width, self.height, c1, c2, direction)
        else:
            ctx.set_source_rgba(*scene.background.to_tuple())
            ctx.rectangle(0, 0, self.width, self.height)
            ctx.fill()

    def _draw_gradient(self, ctx, x, y, w, h, c1, c2, direction="vertical"):
        if direction == "vertical":
            grad = cairo.LinearGradient(x, y, x, y + h)
        elif direction == "horizontal":
            grad = cairo.LinearGradient(x, y, x + w, y)
        elif direction == "diagonal":
            grad = cairo.LinearGradient(x, y, x + w, y + h)
        elif direction == "radial":
            grad = cairo.RadialGradient(x + w/2, y + h/2, 0, x + w/2, y + h/2, max(w, h)/2)
        else:
            grad = cairo.LinearGradient(x, y, x, y + h)

        grad.add_color_stop_rgba(0, *c1.to_tuple())
        grad.add_color_stop_rgba(1, *c2.to_tuple())
        ctx.set_source(grad)
        ctx.rectangle(x, y, w, h)
        ctx.fill()

    # ── Shadow ───────────────────────────────────────────────────────────────
    def draw_shadow(self, ctx, x, y, w, h, radius=12, blur=20, alpha=0.15, dy=4):
        """Draw a soft drop shadow"""
        for i in range(int(blur), 0, -2):
            a = alpha * (1 - i / blur) * 0.3
            ctx.set_source_rgba(0, 0, 0, a)
            self._round_rect(ctx, x - i/2, y + dy - i/2, w + i, h + i, radius + i/2)
            ctx.fill()

    def _round_rect(self, ctx, x, y, w, h, r):
        r = min(r, w/2, h/2)
        ctx.new_sub_path()
        ctx.arc(x + w - r, y + r, r, -math.pi/2, 0)
        ctx.arc(x + w - r, y + h - r, r, 0, math.pi/2)
        ctx.arc(x + r, y + h - r, r, math.pi/2, math.pi)
        ctx.arc(x + r, y + r, r, math.pi, 3*math.pi/2)
        ctx.close_path()

    # ── Element Rendering ────────────────────────────────────────────────────
    def render_element(self, ctx, el, scene_progress=0):
        ctx.save()

        cx, cy = el.get_center()
        ctx.translate(cx, cy)
        ctx.rotate(math.radians(el.rotation))
        ctx.scale(el.scale, el.scale)
        ctx.translate(-cx, -cy)

        # Apply entrance animation
        in_progress = el.anim_in
        out_progress = el.anim_out
        alpha = el.opacity

        # Entrance animation transform
        ox, oy = 0, 0
        scale_adj = 1.0

        if in_progress < 1.0:
            if el.anim_in_type == "fade":
                alpha *= in_progress
            elif el.anim_in_type == "slide_left":
                alpha *= min(1, in_progress * 1.5)
                ox = (1 - Easing.ease_out(in_progress)) * 200
            elif el.anim_in_type == "slide_right":
                alpha *= min(1, in_progress * 1.5)
                ox = -(1 - Easing.ease_out(in_progress)) * 200
            elif el.anim_in_type == "slide_up":
                alpha *= min(1, in_progress * 1.5)
                oy = (1 - Easing.ease_out(in_progress)) * 100
            elif el.anim_in_type == "slide_down":
                alpha *= min(1, in_progress * 1.5)
                oy = -(1 - Easing.ease_out(in_progress)) * 100
            elif el.anim_in_type == "scale":
                alpha *= in_progress
                scale_adj *= Easing.ease_out_back(in_progress)
            elif el.anim_in_type == "pop":
                alpha *= min(1, in_progress * 2)
                scale_adj *= Easing.ease_out_back(in_progress)
            elif el.anim_in_type == "typewriter":
                alpha = 1.0  # handled in text rendering

        # Exit animation
        if out_progress > 0:
            if el.anim_out_type == "fade":
                alpha *= (1 - out_progress)
            elif el.anim_out_type == "slide_left":
                alpha *= (1 - out_progress)
                ox -= out_progress * 200
            elif el.anim_out_type == "slide_right":
                alpha *= (1 - out_progress)
                ox += out_progress * 200
            elif el.anim_out_type == "scale":
                alpha *= (1 - out_progress)
                scale_adj *= (1 - out_progress * 0.5)

        if scale_adj != 1.0:
            ctx.translate(cx, cy)
            ctx.scale(scale_adj, scale_adj)
            ctx.translate(-cx, -cy)

        ctx.translate(ox, oy)

        if alpha <= 0.01:
            ctx.restore()
            return

        ctx.set_source_rgba(1, 1, 1, alpha)

        # Render by type
        if el.type == ElementType.ROUNDED_RECT:
            self._render_rounded_rect(ctx, el, alpha)
        elif el.type == ElementType.RECT:
            self._render_rect(ctx, el, alpha)
        elif el.type == ElementType.CIRCLE:
            self._render_circle(ctx, el, alpha)
        elif el.type == ElementType.TEXT:
            self._render_text(ctx, el, alpha)
        elif el.type == ElementType.LINE:
            self._render_line(ctx, el, alpha)
        elif el.type == ElementType.ICON:
            self._render_icon(ctx, el, alpha)
        elif el.type == ElementType.PATH:
            self._render_path(ctx, el, alpha)
        elif el.type == ElementType.BROWSER_MOCKUP:
            self._render_browser_mockup(ctx, el, alpha)
        elif el.type == ElementType.PHONE_MOCKUP:
            self._render_phone_mockup(ctx, el, alpha)
        elif el.type == ElementType.DASHBOARD_MOCKUP:
            self._render_dashboard_mockup(ctx, el, alpha)
        elif el.type == ElementType.CHART_BAR:
            self._render_chart_bar(ctx, el, alpha)
        elif el.type == ElementType.CHART_LINE:
            self._render_chart_line(ctx, el, alpha)
        elif el.type == ElementType.PARTICLE:
            self._render_particle(ctx, el, alpha)
        elif el.type == ElementType.GROUP:
            for child in el.children:
                self.render_element(ctx, child, scene_progress)
        elif el.type == ElementType.IMAGE:
            self._render_image(ctx, el, alpha)
        elif el.type == ElementType.RIBBON:
            self._render_ribbon(ctx, el, alpha)
        elif el.type == ElementType.FLOW_LINES:
            self._render_flow_lines(ctx, el, alpha)
        elif el.type == ElementType.EMAIL_INBOX:
            self._render_email_inbox(ctx, el, alpha)
        elif el.type == ElementType.AI_POPUP:
            self._render_ai_popup(ctx, el, alpha)
        elif el.type == ElementType.OUTBOX:
            self._render_outbox(ctx, el, alpha)
        elif el.type == ElementType.INTEGRATION_LOGOS:
            self._render_integration_logos(ctx, el, alpha)

        ctx.restore()

    def _render_image(self, ctx, el, alpha):
        """Render an image element (logo, screenshot, etc.)"""
        import os
        img_path = el.props.get("image_path", "")
        if not img_path or not os.path.exists(img_path):
            return
        try:
            img_surface = cairo.ImageSurface.create_from_png(img_path)
            iw, ih = img_surface.get_width(), img_surface.get_height()
            if iw == 0 or ih == 0:
                return
            # Scale to fit el.w x el.h while preserving aspect ratio
            scale = min(el.w / iw, el.h / ih)
            dw, dh = iw * scale, ih * scale
            dx = el.x + (el.w - dw) / 2
            dy = el.y + (el.h - dh) / 2

            # Optional white/rounded background behind logo
            if el.props.get("bg_padding", 0) > 0:
                pad = el.props["bg_padding"]
                bg_r = el.props.get("bg_radius", 12)
                ctx.set_source_rgba(1, 1, 1, alpha * 0.95)
                self._round_rect(ctx, dx - pad, dy - pad, dw + 2*pad, dh + 2*pad, bg_r)
                ctx.fill()

            ctx.save()
            # Clip to rounded rect for clean edges
            radius = el.props.get("radius", 0)
            if radius > 0:
                self._round_rect(ctx, dx, dy, dw, dh, radius)
                ctx.clip()
            ctx.set_source_surface(img_surface, dx, dy)
            ctx.paint_with_alpha(alpha)
            ctx.restore()
        except Exception:
            pass

    def _render_rect(self, ctx, el, alpha):
        ctx.set_source_rgba(*el.color.with_alpha(alpha).to_tuple())
        ctx.rectangle(el.x, el.y, el.w, el.h)
        ctx.fill()
        if el.stroke_color:
            ctx.set_source_rgba(*el.stroke_color.with_alpha(alpha).to_tuple())
            ctx.set_line_width(el.stroke_width)
            ctx.rectangle(el.x, el.y, el.w, el.h)
            ctx.stroke()

    def _render_rounded_rect(self, ctx, el, alpha):
        if el.props.get("shadow", True):
            self.draw_shadow(ctx, el.x, el.y, el.w, el.h,
                           el.radius, self.style.shadow_blur, 0.12, 6)
        ctx.set_source_rgba(*el.color.with_alpha(alpha).to_tuple())
        self._round_rect(ctx, el.x, el.y, el.w, el.h, el.radius)
        ctx.fill()
        if el.stroke_color:
            ctx.set_source_rgba(*el.stroke_color.with_alpha(alpha).to_tuple())
            ctx.set_line_width(el.stroke_width)
            self._round_rect(ctx, el.x, el.y, el.w, el.h, el.radius)
            ctx.stroke()
        # Gradient fill
        if el.props.get("gradient"):
            c1, c2, direction = el.props["gradient"]
            self._draw_gradient(ctx, el.x, el.y, el.w, el.h, c1, c2, direction)

    def _render_circle(self, ctx, el, alpha):
        cx, cy = el.get_center()
        r = el.w / 2
        if el.props.get("shadow", True):
            ctx.set_source_rgba(0, 0, 0, 0.1 * alpha)
            ctx.arc(cx, cy + 4, r + 3, 0, 2 * math.pi)
            ctx.fill()
        ctx.set_source_rgba(*el.color.with_alpha(alpha).to_tuple())
        ctx.arc(cx, cy, r, 0, 2 * math.pi)
        ctx.fill()
        if el.stroke_color:
            ctx.set_source_rgba(*el.stroke_color.with_alpha(alpha).to_tuple())
            ctx.set_line_width(el.stroke_width)
            ctx.arc(cx, cy, r, 0, 2 * math.pi)
            ctx.stroke()

    def _render_text(self, ctx, el, alpha):
        weight = cairo.FONT_WEIGHT_BOLD if el.font_weight == "bold" else cairo.FONT_WEIGHT_NORMAL
        slant = cairo.FONT_SLANT_ITALIC if el.font_weight == "italic" else cairo.FONT_SLANT_NORMAL
        ctx.select_font_face(el.font_family, slant, weight)
        ctx.set_font_size(el.font_size)

        display_text = el.text
        if el.anim_in_type == "typewriter" and el.anim_in < 1.0:
            char_count = int(len(el.text) * el.anim_in)
            display_text = el.text[:char_count]

        # Split into lines
        lines = display_text.split('\n')
        if len(lines) == 1 and el.w > 0:
            # Auto-wrap long text
            words = display_text.split(' ')
            wrapped = []
            current = ""
            for word in words:
                test = current + (" " if current else "") + word
                extents = ctx.text_extents(test)
                if extents.width > el.w and current:
                    wrapped.append(current)
                    current = word
                else:
                    current = test
            if current:
                wrapped.append(current)
            if len(wrapped) > 1:
                lines = wrapped

        line_height = el.font_size * 1.3
        total_h = len(lines) * line_height
        start_y = el.y + (el.h - total_h) / 2 + line_height * 0.7

        ctx.set_source_rgba(*el.text_color.with_alpha(alpha).to_tuple())

        for li, line in enumerate(lines):
            ly = start_y + li * line_height
            extents = ctx.text_extents(line)

            if el.text_align == "center":
                tx = el.x + el.w / 2 - extents.width / 2
            elif el.text_align == "right":
                tx = el.x + el.w - extents.width
            else:
                tx = el.x

            ctx.move_to(tx, ly)
            ctx.show_text(line)

        # Cursor for typewriter
        if el.anim_in_type == "typewriter" and el.anim_in < 1.0 and el.props.get("cursor", True):
            char_count = int(len(el.text) * el.anim_in)
            partial = el.text[:char_count]
            pext = ctx.text_extents(partial)
            last_line = partial.split('\n')[-1] if '\n' in partial else partial
            lext = ctx.text_extents(last_line)
            cx = tx + pext.width + 3
            cy = start_y + (len(lines) - 1) * line_height
            ctx.set_source_rgba(*el.text_color.with_alpha(alpha).to_tuple())
            ctx.set_line_width(2)
            ctx.move_to(cx, cy - line_height * 0.7)
            ctx.line_to(cx, cy + 3)
            ctx.stroke()

    def _render_line(self, ctx, el, alpha):
        ctx.set_source_rgba(*el.color.with_alpha(alpha).to_tuple())
        ctx.set_line_width(el.stroke_width if el.stroke_width > 0 else 3)
        ctx.move_to(el.x, el.y)
        if el.props.get("end"):
            ctx.line_to(*el.props["end"])
        else:
            ctx.line_to(el.x + el.w, el.y)
        ctx.stroke()
        if el.props.get("dashed"):
            ctx.set_dash([10, 6])
            ctx.stroke()

    def _render_icon(self, ctx, el, alpha):
        icon_type = el.props.get("icon_type", "check")
        cx, cy = el.get_center()
        s = min(el.w, el.h) * 0.3
        ctx.set_source_rgba(*el.color.with_alpha(alpha).to_tuple())
        ctx.set_line_width(el.stroke_width if el.stroke_width > 0 else 4)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)

        if icon_type == "check":
            ctx.move_to(cx - s, cy)
            ctx.line_to(cx - s/3, cy + s/2)
            ctx.line_to(cx + s, cy - s/2)
            ctx.stroke()
        elif icon_type == "arrow_right":
            ctx.move_to(cx - s, cy)
            ctx.line_to(cx + s, cy)
            ctx.move_to(cx + s/2, cy - s/2)
            ctx.line_to(cx + s, cy)
            ctx.line_to(cx + s/2, cy + s/2)
            ctx.stroke()
        elif icon_type == "x":
            ctx.move_to(cx - s, cy - s)
            ctx.line_to(cx + s, cy + s)
            ctx.move_to(cx + s, cy - s)
            ctx.line_to(cx - s, cy + s)
            ctx.stroke()
        elif icon_type == "plus":
            ctx.move_to(cx, cy - s)
            ctx.line_to(cx, cy + s)
            ctx.move_to(cx - s, cy)
            ctx.line_to(cx + s, cy)
            ctx.stroke()
        elif icon_type == "chart":
            ctx.move_to(cx - s, cy + s)
            ctx.line_to(cx - s, cy - s)
            ctx.move_to(cx - s, cy + s)
            ctx.line_to(cx + s, cy + s)
            ctx.move_to(cx - s/3, cy + s/3)
            ctx.line_to(cx, cy - s/4)
            ctx.line_to(cx + s/2, cy - s)
            ctx.stroke()
        elif icon_type == "bolt":
            ctx.move_to(cx + s/4, cy - s)
            ctx.line_to(cx - s/2, cy + s/4)
            ctx.line_to(cx, cy + s/4)
            ctx.line_to(cx - s/4, cy + s)
            ctx.line_to(cx + s/2, cy - s/4)
            ctx.line_to(cx, cy - s/4)
            ctx.close_path()
            ctx.fill()
        elif icon_type == "gear":
            for i in range(8):
                angle = i * math.pi / 4
                x1 = cx + math.cos(angle) * s
                y1 = cy + math.sin(angle) * s
                x2 = cx + math.cos(angle) * s * 0.7
                y2 = cy + math.sin(angle) * s * 0.7
                ctx.move_to(x1, y1)
                ctx.line_to(x2, y2)
            ctx.stroke()
            ctx.arc(cx, cy, s * 0.4, 0, 2 * math.pi)
            ctx.stroke()
        elif icon_type == "lock":
            ctx.arc(cx, cy - s/3, s/2, math.pi, 2 * math.pi)
            ctx.stroke()
            self._round_rect(ctx, cx - s*0.6, cy - s/4, s*1.2, s*0.7, 4)
            ctx.stroke()
        elif icon_type == "mail":
            self._round_rect(ctx, cx - s, cy - s*0.6, s*2, s*1.2, 4)
            ctx.stroke()
            ctx.move_to(cx - s, cy - s*0.6)
            ctx.line_to(cx, cy + s*0.1)
            ctx.line_to(cx + s, cy - s*0.6)
            ctx.stroke()
        elif icon_type == "users":
            ctx.arc(cx - s/2, cy - s/4, s/3, 0, 2*math.pi)
            ctx.stroke()
            ctx.arc(cx + s/2, cy - s/4, s/3, 0, 2*math.pi)
            ctx.stroke()
            ctx.arc(cx, cy, s*0.8, 0.2*math.pi, 0.8*math.pi)
            ctx.stroke()
        elif icon_type == "globe":
            ctx.arc(cx, cy, s, 0, 2*math.pi)
            ctx.stroke()
            ctx.move_to(cx - s, cy)
            ctx.line_to(cx + s, cy)
            ctx.move_to(cx, cy - s)
            ctx.line_to(cx, cy + s)
            ctx.ellipse(cx, cy, s, s*0.5)
            ctx.stroke()
        elif icon_type == "clock":
            ctx.arc(cx, cy, s, 0, 2*math.pi)
            ctx.stroke()
            ctx.move_to(cx, cy)
            ctx.line_to(cx, cy - s*0.6)
            ctx.move_to(cx, cy)
            ctx.line_to(cx + s*0.4, cy)
            ctx.stroke()
        elif icon_type == "play":
            ctx.move_to(cx - s*0.5, cy - s*0.7)
            ctx.line_to(cx + s*0.7, cy)
            ctx.line_to(cx - s*0.5, cy + s*0.7)
            ctx.close_path()
            ctx.fill()
        elif icon_type == "star":
            for i in range(5):
                angle = -math.pi/2 + i * 2 * math.pi / 5
                x1 = cx + math.cos(angle) * s
                y1 = cy + math.sin(angle) * s
                angle2 = angle + math.pi / 5
                x2 = cx + math.cos(angle2) * s * 0.4
                y2 = cy + math.sin(angle2) * s * 0.4
                if i == 0:
                    ctx.move_to(x1, y1)
                else:
                    ctx.line_to(x1, y1)
                ctx.line_to(x2, y2)
            ctx.close_path()
            ctx.fill()
        elif icon_type == "cloud":
            ctx.arc(cx - s*0.3, cy, s*0.4, 0, 2*math.pi)
            ctx.arc(cx + s*0.2, cy - s*0.2, s*0.5, 0, 2*math.pi)
            ctx.arc(cx + s*0.5, cy + s*0.1, s*0.35, 0, 2*math.pi)
            ctx.fill()
        elif icon_type == "search":
            ctx.arc(cx - s*0.2, cy - s*0.2, s*0.5, 0, 2*math.pi)
            ctx.stroke()
            ctx.move_to(cx + s*0.2, cy + s*0.2)
            ctx.line_to(cx + s*0.7, cy + s*0.7)
            ctx.stroke()
        elif icon_type == "bell":
            ctx.arc(cx, cy - s*0.3, s*0.6, math.pi*0.1, math.pi*0.9)
            ctx.fill()
            ctx.move_to(cx - s*0.6, cy + s*0.3)
            ctx.line_to(cx + s*0.6, cy + s*0.3)
            ctx.stroke()
            ctx.arc(cx, cy + s*0.4, s*0.15, 0, 2*math.pi)
            ctx.fill()
        elif icon_type == "database":
            ctx.ellipse(cx, cy - s*0.5, s*0.7, s*0.2)
            ctx.stroke()
            ctx.move_to(cx - s*0.7, cy - s*0.5)
            ctx.line_to(cx - s*0.7, cy + s*0.3)
            ctx.ellipse(cx, cy + s*0.3, s*0.7, s*0.2)
            ctx.stroke()
            ctx.move_to(cx + s*0.7, cy - s*0.5)
            ctx.line_to(cx + s*0.7, cy + s*0.3)
            ctx.move_to(cx - s*0.7, cy - s*0.1)
            ctx.ellipse(cx, cy - s*0.1, s*0.7, s*0.2)
            ctx.stroke()
        elif icon_type == "shield":
            ctx.move_to(cx, cy - s)
            ctx.line_to(cx + s*0.8, cy - s*0.5)
            ctx.line_to(cx + s*0.8, cy + s*0.3)
            ctx.curve_to(cx + s*0.8, cy + s*0.7, cx + s*0.3, cy + s, cx, cy + s)
            ctx.curve_to(cx - s*0.3, cy + s, cx - s*0.8, cy + s*0.7, cx - s*0.8, cy + s*0.3)
            ctx.line_to(cx - s*0.8, cy - s*0.5)
            ctx.close_path()
            ctx.fill()

    def _render_path(self, ctx, el, alpha):
        path_data = el.props.get("path_data", [])
        if not path_data:
            return
        ctx.set_source_rgba(*el.color.with_alpha(alpha).to_tuple())
        ctx.set_line_width(el.stroke_width if el.stroke_width > 0 else 3)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)

        for cmd in path_data:
            if cmd[0] == "move":
                ctx.move_to(*cmd[1:])
            elif cmd[0] == "line":
                ctx.line_to(*cmd[1:])
            elif cmd[0] == "curve":
                ctx.curve_to(*cmd[1:])
            elif cmd[0] == "close":
                ctx.close_path()

        if el.props.get("fill", False):
            ctx.fill()
        else:
            ctx.stroke()

    # ── Mockup Renderers ─────────────────────────────────────────────────────
    def _render_browser_mockup(self, ctx, el, alpha):
        x, y, w, h = el.x, el.y, el.w, el.h
        r = el.radius if el.radius > 0 else 8

        # Shadow
        self.draw_shadow(ctx, x, y, w, h, r, 30, 0.15, 8)

        # Browser frame
        ctx.set_source_rgba(0.95, 0.95, 0.97, alpha)
        self._round_rect(ctx, x, y, w, h, r)
        ctx.fill()

        # Title bar
        bar_h = 40
        ctx.set_source_rgba(0.88, 0.88, 0.92, alpha)
        self._round_rect(ctx, x, y, w, bar_h, r)
        ctx.fill()
        # Cover bottom corners of title bar
        ctx.rectangle(x, y + bar_h - r, w, r)
        ctx.fill()

        # Traffic light buttons
        for i, color in enumerate([Color.hex("#FF5F57"), Color.hex("#FEBC2E"), Color.hex("#28C840")]):
            ctx.set_source_rgba(*color.with_alpha(alpha).to_tuple())
            ctx.arc(x + 18 + i * 22, y + bar_h/2, 6, 0, 2 * math.pi)
            ctx.fill()

        # URL bar
        url_y = y + bar_h + 15
        url_w = w - 80
        ctx.set_source_rgba(1, 1, 1, alpha * 0.9)
        self._round_rect(ctx, x + 40, url_y, url_w, 25, 6)
        ctx.fill()

        url_text = el.props.get("url", "https://myapp.com")
        ctx.select_font_face(el.font_family, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
        ctx.set_font_size(12)
        ctx.set_source_rgba(0.5, 0.5, 0.55, alpha)
        ctx.move_to(x + 55, url_y + 17)
        ctx.show_text(url_text)

        # Content area
        content_y = url_y + 40
        content_h = h - bar_h - 55
        content_els = el.props.get("content", [])

        for cel in content_els:
            cel.opacity = alpha
            self.render_element(ctx, cel)

    def _render_phone_mockup(self, ctx, el, alpha):
        x, y, w, h = el.x, el.y, el.w, el.h

        # Shadow
        self.draw_shadow(ctx, x - 5, y, w + 10, h, 30, 30, 0.2, 8)

        # Phone body
        ctx.set_source_rgba(0.15, 0.15, 0.17, alpha)
        self._round_rect(ctx, x - 8, y - 8, w + 16, h + 16, 30)
        ctx.fill()

        # Screen
        ctx.set_source_rgba(0.98, 0.98, 1.0, alpha)
        self._round_rect(ctx, x, y, w, h, 22)
        ctx.fill()

        # Notch
        ctx.set_source_rgba(0.15, 0.15, 0.17, alpha)
        self._round_rect(ctx, x + w/2 - 40, y + 5, 80, 18, 9)
        ctx.fill()

        # Content
        content_els = el.props.get("content", [])
        for cel in content_els:
            cel.opacity = alpha
            self.render_element(ctx, cel)

    def _render_dashboard_mockup(self, ctx, el, alpha):
        x, y, w, h = el.x, el.y, el.w, el.h
        r = el.radius if el.radius > 0 else 10

        self.draw_shadow(ctx, x, y, w, h, r, 25, 0.12, 6)

        # Sidebar
        sidebar_w = el.props.get("sidebar_width", 200)
        sidebar_color = el.props.get("sidebar_color", self.style.bg_dark)
        ctx.set_source_rgba(*sidebar_color.with_alpha(alpha).to_tuple())
        self._round_rect(ctx, x, y, w, h, r)
        ctx.fill()
        # Cover right corners of sidebar
        ctx.rectangle(x + sidebar_w, y, r, h)
        ctx.set_source_rgba(*sidebar_color.with_alpha(alpha).to_tuple())
        ctx.fill()

        # Sidebar items
        nav_items = el.props.get("nav_items", ["Dashboard", "Analytics", "Users", "Settings"])
        ctx.select_font_face(el.font_family, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
        ctx.set_font_size(14)
        for i, item in enumerate(nav_items):
            iy = y + 80 + i * 35
            if i == 0:
                # Active item
                ctx.set_source_rgba(1, 1, 1, alpha * 0.1)
                self._round_rect(ctx, x + 15, iy - 5, sidebar_w - 30, 28, 6)
                ctx.fill()
                ctx.set_source_rgba(1, 1, 1, alpha * 0.9)
            else:
                ctx.set_source_rgba(1, 1, 1, alpha * 0.5)
            ctx.move_to(x + 30, iy + 15)
            ctx.show_text(item)

        # Main content area
        main_x = x + sidebar_w + 20
        main_w = w - sidebar_w - 40

        # Title
        ctx.set_source_rgba(*self.style.text_light.with_alpha(alpha).to_tuple())
        ctx.select_font_face(el.font_family, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(22)
        ctx.move_to(main_x, y + 50)
        ctx.show_text(el.props.get("title", "Dashboard"))

        # Stat cards
        stat_cards = el.props.get("stat_cards", [
            {"label": "Revenue", "value": "$24.5k", "color": self.style.primary},
            {"label": "Users", "value": "1,842", "color": self.style.secondary},
            {"label": "Growth", "value": "+12%", "color": self.style.success},
        ])
        card_w = (main_w - 40) // 3
        for i, stat in enumerate(stat_cards):
            cx = main_x + i * (card_w + 20)
            ctx.set_source_rgba(1, 1, 1, alpha * 0.95)
            self._round_rect(ctx, cx, y + 80, card_w, 90, 8)
            ctx.fill()
            # Label
            ctx.set_source_rgba(*self.style.text_muted.with_alpha(alpha).to_tuple())
            ctx.select_font_face(el.font_family, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
            ctx.set_font_size(12)
            ctx.move_to(cx + 15, y + 105)
            ctx.show_text(stat["label"])
            # Value
            ctx.set_source_rgba(*stat["color"].with_alpha(alpha).to_tuple())
            ctx.select_font_face(el.font_family, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            ctx.set_font_size(24)
            ctx.move_to(cx + 15, y + 140)
            ctx.show_text(stat["value"])
            # Color bar
            ctx.set_source_rgba(*stat["color"].with_alpha(alpha * 0.8).to_tuple())
            self._round_rect(ctx, cx, y + 155, card_w, 4, 2)
            ctx.fill()

        # Chart area
        chart_y = y + 200
        chart_h = h - 240
        ctx.set_source_rgba(1, 1, 1, alpha * 0.95)
        self._round_rect(ctx, main_x, chart_y, main_w, chart_h, 8)
        ctx.fill()

        # Mini bar chart
        bars = el.props.get("chart_bars", [40, 65, 50, 80, 60, 90, 70])
        bar_area_w = main_w - 60
        bar_w = bar_area_w / (len(bars) * 1.5)
        max_val = max(bars)
        for i, val in enumerate(bars):
            bx = main_x + 30 + i * bar_w * 1.5
            bh = (val / max_val) * (chart_h - 60)
            ctx.set_source_rgba(*self.style.primary.with_alpha(alpha * (0.5 + i * 0.05)).to_tuple())
            self._round_rect(ctx, bx, chart_y + chart_h - 30 - bh, bar_w, bh, 4)
            ctx.fill()

    # ── Chart Renderers ──────────────────────────────────────────────────────
    def _render_chart_bar(self, ctx, el, alpha):
        bars = el.props.get("bars", [50, 70, 45, 85, 60])
        labels = el.props.get("labels", ["A", "B", "C", "D", "E"])
        bar_color = el.props.get("bar_color", self.style.primary)
        max_val = max(bars) if bars else 1
        bar_count = len(bars)
        gap = 10
        total_gap = gap * (bar_count + 1)
        bar_w = (el.w - total_gap) / bar_count
        anim_progress = el.props.get("anim_progress", 1.0)

        for i, val in enumerate(bars):
            bx = el.x + gap + i * (bar_w + gap)
            bh = (val / max_val) * el.h * anim_progress
            ctx.set_source_rgba(*bar_color.with_alpha(alpha).to_tuple())
            self._round_rect(ctx, bx, el.y + el.h - bh, bar_w, bh, 6)
            ctx.fill()

            # Labels
            if el.props.get("show_labels", True):
                ctx.select_font_face(el.font_family, cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
                ctx.set_font_size(12)
                ctx.set_source_rgba(*self.style.text_muted.with_alpha(alpha).to_tuple())
                extents = ctx.text_extents(labels[i] if i < len(labels) else "")
                ctx.move_to(bx + bar_w/2 - extents.width/2, el.y + el.h + 20)
                ctx.show_text(labels[i] if i < len(labels) else "")

    def _render_chart_line(self, ctx, el, alpha):
        points = el.props.get("points", [(0, 0.5), (0.25, 0.3), (0.5, 0.7), (0.75, 0.5), (1, 0.9)])
        line_color = el.props.get("line_color", self.style.primary)
        anim_progress = el.props.get("anim_progress", 1.0)

        total_points = len(points)
        visible_points = int(total_points * anim_progress)

        if visible_points < 2:
            return

        # Area fill
        ctx.set_source_rgba(*line_color.with_alpha(alpha * 0.1).to_tuple())
        ctx.move_to(el.x, el.y + el.h)
        for i in range(visible_points):
            px, py = points[i]
            abs_x = el.x + px * el.w
            abs_y = el.y + (1 - py) * el.h
            ctx.line_to(abs_x, abs_y)
        ctx.line_to(el.x + points[visible_points-1][0] * el.w, el.y + el.h)
        ctx.close_path()
        ctx.fill()

        # Line
        ctx.set_source_rgba(*line_color.with_alpha(alpha).to_tuple())
        ctx.set_line_width(3)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.move_to(el.x + points[0][0] * el.w, el.y + (1 - points[0][1]) * el.h)
        for i in range(1, visible_points):
            px, py = points[i]
            ctx.line_to(el.x + px * el.w, el.y + (1 - py) * el.h)
        ctx.stroke()

        # Dots
        for i in range(visible_points):
            px, py = points[i]
            abs_x = el.x + px * el.w
            abs_y = el.y + (1 - py) * el.h
            ctx.set_source_rgba(1, 1, 1, alpha)
            ctx.arc(abs_x, abs_y, 5, 0, 2 * math.pi)
            ctx.fill()
            ctx.set_source_rgba(*line_color.with_alpha(alpha).to_tuple())
            ctx.arc(abs_x, abs_y, 3, 0, 2 * math.pi)
            ctx.fill()

    # ── Ribbon Renderer ────────────────────────────────────────────────────
    def _render_ribbon(self, ctx, el, alpha):
        """Flowing animated ribbons that converge/diverge — like the reference video opening."""
        x, y, w, h = el.x, el.y, el.w, el.h
        ribbons = el.props.get("ribbons", [])
        anim_progress = el.props.get("_anim_progress", 0)
        if not ribbons:
            return

        for ribbon in ribbons:
            color = ribbon.get("color", self.style.primary)
            thickness = ribbon.get("thickness", 12)
            wave_amp = ribbon.get("wave_amp", 30)
            wave_freq = ribbon.get("wave_freq", 3)
            phase = ribbon.get("phase", 0) + anim_progress * 6.28 * ribbon.get("speed", 1)
            start_y = y + ribbon.get("start_y_pct", 0.5) * h
            end_y = y + ribbon.get("end_y_pct", 0.5) * h
            converge = ribbon.get("converge", True)

            # Draw ribbon as a filled bezier path
            ctx.set_source_rgba(*color.with_alpha(alpha * ribbon.get("opacity", 0.7)).to_tuple())

            segments = 40
            top_points = []
            bot_points = []
            for i in range(segments + 1):
                t = i / segments
                px = x + t * w
                # Interpolate Y position (converge or diverge)
                if converge:
                    py = start_y * (1 - t) + end_y * t
                else:
                    py = start_y * t + end_y * (1 - t)
                # Add wave
                wave = math.sin(t * wave_freq * math.pi + phase) * wave_amp * (1 - abs(t - 0.5) * 0.5)
                py += wave
                top_points.append((px, py - thickness/2))
                bot_points.append((px, py + thickness/2))

            # Build filled path
            ctx.move_to(*top_points[0])
            for i in range(1, len(top_points)):
                ctx.line_to(*top_points[i])
            for i in range(len(bot_points) - 1, -1, -1):
                ctx.line_to(*bot_points[i])
            ctx.close_path()
            ctx.fill()

    # ── Flow Lines Renderer ───────────────────────────────────────────────
    def _render_flow_lines(self, ctx, el, alpha):
        """Lines radiating from a source point — represents data flow / connections."""
        x, y, w, h = el.x, el.y, el.w, el.h
        lines = el.props.get("lines", 8)
        color = el.props.get("color", self.style.primary)
        anim_progress = el.props.get("_anim_progress", 0)
        source_x = x + el.props.get("source_x", 0.1) * w
        source_y = y + el.props.get("source_y", 0.5) * h
        line_width = el.props.get("line_width", 2)
        dashed = el.props.get("dashed", True)

        ctx.set_source_rgba(*color.with_alpha(alpha * 0.8).to_tuple())
        ctx.set_line_width(line_width)
        if dashed:
            ctx.set_dash([8, 6])

        for i in range(lines):
            angle = -math.pi/2 + (i / max(lines - 1, 1)) * math.pi
            # Animated length
            length = (w * 0.8) * anim_progress
            end_x = source_x + math.cos(angle) * length
            end_y = source_y + math.sin(angle) * length * 0.6

            # Curved line
            ctrl_x = source_x + (end_x - source_x) * 0.5
            ctrl_y = source_y + (end_y - source_y) * 0.3 - 20

            ctx.move_to(source_x, source_y)
            ctx.curve_to(ctrl_x, ctrl_y, ctrl_x, end_y, end_x, end_y)
            ctx.stroke()

        # Source dot
        ctx.set_dash([])
        ctx.set_source_rgba(*color.with_alpha(alpha).to_tuple())
        ctx.arc(source_x, source_y, 8, 0, 2 * math.pi)
        ctx.fill()

    # ── Email Inbox Renderer ──────────────────────────────────────────────
    def _render_email_inbox(self, ctx, el, alpha):
        """Gmail-style inbox mockup with sidebar and email list."""
        x, y, w, h = el.x, el.y, el.w, el.h
        r = el.radius if el.radius > 0 else 12

        # Shadow
        self.draw_shadow(ctx, x, y, w, h, r, 30, 0.1, 8)

        # Main background (white)
        ctx.set_source_rgba(1, 1, 1, alpha)
        self._round_rect(ctx, x, y, w, h, r)
        ctx.fill()

        # Top bar
        top_h = 50
        ctx.set_source_rgba(0.96, 0.97, 0.98, alpha)
        self._round_rect(ctx, x, y, w, top_h, r)
        ctx.fill()
        # Cover bottom corners of top bar
        ctx.rectangle(x, y + top_h - r, w, r)
        ctx.fill()

        # Search bar
        search_w = 300
        ctx.set_source_rgba(0.93, 0.94, 0.96, alpha)
        self._round_rect(ctx, x + 60, y + 12, search_w, 26, 13)
        ctx.fill()
        ctx.set_source_rgba(0.5, 0.5, 0.55, alpha)
        ctx.set_font_size(12)
        ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
        ctx.move_to(x + 80, y + 29)
        ctx.show_text("Search mail")

        # Sidebar
        sidebar_w = el.props.get("sidebar_width", 200)
        sidebar_color = el.props.get("sidebar_color", Color(0.95, 0.96, 0.98))
        ctx.set_source_rgba(*sidebar_color.with_alpha(alpha).to_tuple())
        ctx.rectangle(x, y + top_h, sidebar_w, h - top_h)
        ctx.fill()

        # Sidebar items
        nav_items = el.props.get("nav_items", ["Compose", "Inbox", "Starred", "Sent", "Drafts", "Trash"])
        item_h = 32
        for i, item in enumerate(nav_items):
            iy = y + top_h + 15 + i * item_h
            if item == "Inbox" or (i == 1):
                # Active item
                ctx.set_source_rgba(*self.style.primary.with_alpha(alpha * 0.12).to_tuple())
                self._round_rect(ctx, x + 10, iy, sidebar_w - 20, item_h - 4, 8)
                ctx.fill()
                ctx.set_source_rgba(*self.style.primary.with_alpha(alpha).to_tuple())
                ctx.set_font_size(13)
                ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            else:
                ctx.set_source_rgba(0.4, 0.42, 0.48, alpha)
                ctx.set_font_size(13)
                ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
            ctx.move_to(x + 25, iy + 20)
            ctx.show_text(item)
            # Badge for inbox
            if i == 1 and el.props.get("unread_count"):
                badge = str(el.props["unread_count"])
                bw = max(24, len(badge) * 9)
                ctx.set_source_rgba(*self.style.primary.with_alpha(alpha).to_tuple())
                self._round_rect(ctx, x + sidebar_w - bw - 15, iy + 5, bw, 18, 9)
                ctx.fill()
                ctx.set_source_rgba(1, 1, 1, alpha)
                ctx.set_font_size(11)
                ctx.move_to(x + sidebar_w - bw/2 - 15 + (bw - len(badge)*6)/2, iy + 17)
                ctx.show_text(badge)

        # Email list
        emails = el.props.get("emails", [])
        list_x = x + sidebar_w + 20
        list_w = w - sidebar_w - 40
        row_h = 52

        for i, email in enumerate(emails[:8]):
            ry = y + top_h + 10 + i * row_h
            if i % 2 == 0:
                ctx.set_source_rgba(0.97, 0.98, 0.99, alpha)
                self._round_rect(ctx, list_x, ry, list_w, row_h - 4, 6)
                ctx.fill()

            # Sender
            ctx.set_source_rgba(0.15, 0.15, 0.2, alpha)
            ctx.set_font_size(13)
            ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            ctx.move_to(list_x + 15, ry + 22)
            ctx.show_text(email.get("sender", "John Doe")[:20])

            # Subject
            ctx.set_source_rgba(0.35, 0.38, 0.42, alpha)
            ctx.set_font_size(12)
            ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
            ctx.move_to(list_x + 15, ry + 40)
            ctx.show_text(email.get("subject", "Lorem ipsum dolor sit amet")[:45])

            # Time
            ctx.set_source_rgba(0.5, 0.52, 0.55, alpha)
            ctx.set_font_size(11)
            ctx.move_to(list_x + list_w - 60, ry + 22)
            ctx.show_text(email.get("time", "10:30"))

            # Unread dot
            if email.get("unread", True):
                ctx.set_source_rgba(*self.style.primary.with_alpha(alpha).to_tuple())
                ctx.arc(list_x + 8, ry + 22, 3, 0, 2 * math.pi)
                ctx.fill()

    # ── AI Popup Renderer ─────────────────────────────────────────────────
    def _render_ai_popup(self, ctx, el, alpha):
        """Floating AI-drafted message popup with action buttons."""
        x, y, w, h = el.x, el.y, el.w, el.h
        r = el.radius if el.radius > 0 else 16

        # Shadow
        self.draw_shadow(ctx, x, y, w, h, r, 35, 0.15, 10)

        # Popup background
        ctx.set_source_rgba(1, 1, 1, alpha)
        self._round_rect(ctx, x, y, w, h, r)
        ctx.fill()

        # Top bar
        top_h = 40
        recipient = el.props.get("recipient", "prospect@example.com")
        ctx.set_source_rgba(0.96, 0.97, 0.99, alpha)
        self._round_rect(ctx, x, y, w, top_h, r)
        ctx.fill()
        ctx.rectangle(x, y + top_h - r, w, r)
        ctx.fill()

        # Back arrow
        ctx.set_source_rgba(0.4, 0.45, 0.5, alpha)
        ctx.set_line_width(2)
        ctx.move_to(x + 15, y + 20)
        ctx.line_to(x + 22, y + 13)
        ctx.move_to(x + 15, y + 20)
        ctx.line_to(x + 22, y + 27)
        ctx.stroke()

        # Recipient
        ctx.set_source_rgba(0.3, 0.33, 0.38, alpha)
        ctx.set_font_size(13)
        ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
        ctx.move_to(x + 40, y + 25)
        ctx.show_text(recipient)

        # AI badge
        badge_text = el.props.get("ai_badge", "AI Draft")
        bw = len(badge_text) * 8 + 16
        ctx.set_source_rgba(*self.style.primary.with_alpha(alpha * 0.12).to_tuple())
        self._round_rect(ctx, x + w - bw - 15, y + 12, bw, 20, 10)
        ctx.fill()
        ctx.set_source_rgba(*self.style.primary.with_alpha(alpha).to_tuple())
        ctx.set_font_size(11)
        ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.move_to(x + w - bw - 7, y + 26)
        ctx.show_text(badge_text)

        # Message body
        message = el.props.get("message", "")
        msg_x = x + 25
        msg_y = y + top_h + 25
        msg_w = w - 50

        ctx.set_source_rgba(0.15, 0.17, 0.22, alpha)
        ctx.set_font_size(14)
        ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)

        # Word wrap
        words = message.split()
        line = ""
        line_y = msg_y
        max_chars = int(msg_w / 7.5)
        for word in words:
            test = (line + " " + word).strip()
            if len(test) > max_chars:
                ctx.move_to(msg_x, line_y)
                ctx.show_text(line)
                line = word
                line_y += 22
            else:
                line = test
        if line:
            ctx.move_to(msg_x, line_y)
            ctx.show_text(line)

        # Signature
        sig = el.props.get("signature", "")
        if sig:
            line_y += 30
            ctx.set_source_rgba(0.4, 0.43, 0.48, alpha)
            ctx.move_to(msg_x, line_y)
            ctx.show_text(sig)

        # Action buttons
        btn_y = y + h - 55
        btn_h = 38
        buttons = el.props.get("buttons", ["Insert", "Edit", "Dismiss"])
        btn_colors = [self.style.primary, Color(0.9, 0.92, 0.95), Color(0.9, 0.92, 0.95)]
        btn_text_colors = [Color(1, 1, 1), Color(0.3, 0.33, 0.38), Color(0.3, 0.33, 0.38)]
        btn_w = (w - 60) / len(buttons)

        for i, btn in enumerate(buttons):
            bx = x + 20 + i * (btn_w + 10)
            ctx.set_source_rgba(*btn_colors[i].with_alpha(alpha).to_tuple())
            self._round_rect(ctx, bx, btn_y, btn_w, btn_h, 8)
            ctx.fill()
            ctx.set_source_rgba(*btn_text_colors[i].with_alpha(alpha).to_tuple())
            ctx.set_font_size(13)
            ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            tw = len(btn) * 7
            ctx.move_to(bx + (btn_w - tw) / 2, btn_y + 24)
            ctx.show_text(btn)

    # ── Outbox Dashboard Renderer ─────────────────────────────────────────
    def _render_outbox(self, ctx, el, alpha):
        """Outbox dashboard with sidebar nav and queued email list."""
        x, y, w, h = el.x, el.y, el.w, el.h
        r = el.radius if el.radius > 0 else 12

        self.draw_shadow(ctx, x, y, w, h, r, 30, 0.1, 8)

        # Background
        ctx.set_source_rgba(1, 1, 1, alpha)
        self._round_rect(ctx, x, y, w, h, r)
        ctx.fill()

        # Sidebar
        sidebar_w = el.props.get("sidebar_width", 220)
        sidebar_color = el.props.get("sidebar_color", Color(0.12, 0.14, 0.2))
        ctx.set_source_rgba(*sidebar_color.with_alpha(alpha).to_tuple())
        self._round_rect(ctx, x, y, sidebar_w, h, r)
        ctx.fill()
        ctx.rectangle(x + sidebar_w - r, y, r, h)
        ctx.fill()

        # Logo
        logo = el.props.get("logo", "ProductX")
        ctx.set_source_rgba(1, 1, 1, alpha * 0.95)
        ctx.set_font_size(18)
        ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.move_to(x + 20, y + 35)
        ctx.show_text(logo)

        # Nav items
        nav_items = el.props.get("nav_items", ["New Outbound", "Reply Outbox", "Follow-up Outbox", "Sent", "Analytics", "Integrations"])
        active_idx = el.props.get("active_nav", 2)
        item_h = 38
        for i, item in enumerate(nav_items):
            iy = y + 65 + i * item_h
            if i == active_idx:
                ctx.set_source_rgba(*self.style.primary.with_alpha(alpha * 0.2).to_tuple())
                self._round_rect(ctx, x + 10, iy, sidebar_w - 20, item_h - 6, 8)
                ctx.fill()
                ctx.set_source_rgba(1, 1, 1, alpha * 0.95)
                ctx.set_font_size(13)
                ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            else:
                ctx.set_source_rgba(1, 1, 1, alpha * 0.5)
                ctx.set_font_size(13)
                ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
            ctx.move_to(x + 25, iy + 22)
            ctx.show_text(item)

        # Main content header
        header = el.props.get("header", "Follow-Ups ready to send")
        main_x = x + sidebar_w + 30
        main_w = w - sidebar_w - 60
        ctx.set_source_rgba(0.1, 0.12, 0.18, alpha)
        ctx.set_font_size(20)
        ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.move_to(main_x, y + 40)
        ctx.show_text(header)

        # Queued items list
        items = el.props.get("items", [])
        row_h = 72
        for i, item in enumerate(items[:6]):
            ry = y + 65 + i * row_h
            # Divider line
            ctx.set_source_rgba(0.93, 0.94, 0.96, alpha)
            ctx.set_line_width(1)
            ctx.move_to(main_x, ry + row_h - 4)
            ctx.line_to(main_x + main_w, ry + row_h - 4)
            ctx.stroke()

            # Name
            ctx.set_source_rgba(0.1, 0.12, 0.18, alpha)
            ctx.set_font_size(14)
            ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            ctx.move_to(main_x, ry + 22)
            ctx.show_text(item.get("name", "John Doe")[:25])

            # Subject
            ctx.set_source_rgba(0.35, 0.38, 0.42, alpha)
            ctx.set_font_size(12)
            ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
            ctx.move_to(main_x, ry + 42)
            ctx.show_text(item.get("subject", "")[:40])

            # Preview
            ctx.set_source_rgba(0.55, 0.57, 0.6, alpha)
            ctx.set_font_size(11)
            ctx.move_to(main_x, ry + 58)
            ctx.show_text(item.get("preview", "")[:55])

            # Time
            ctx.set_source_rgba(0.5, 0.52, 0.55, alpha)
            ctx.set_font_size(11)
            ctx.move_to(main_x + main_w - 60, ry + 22)
            ctx.show_text(item.get("time", "5:30 PM"))

    # ── Integration Logos Renderer ────────────────────────────────────────
    def _render_integration_logos(self, ctx, el, alpha):
        """Floating app logos/badges showing integrations."""
        x, y, w, h = el.x, el.y, el.w, el.h
        apps = el.props.get("apps", ["Gmail", "LinkedIn", "Salesforce", "Slack", "Outreach"])
        anim_progress = el.props.get("_anim_progress", 0)
        logo_size = el.props.get("logo_size", 60)

        cols = min(len(apps), 4)
        rows = math.ceil(len(apps) / cols)
        gap_x = w / (cols + 1)
        gap_y = h / (rows + 1) if rows > 1 else h / 2

        app_colors = [
            Color.hex("#EA4335"),  # Gmail red
            Color.hex("#0A66C2"),  # LinkedIn blue
            Color.hex("#00A1E0"),  # Salesforce blue
            Color.hex("#4A154B"),  # Slack purple
            Color.hex("#2563EB"),  # Generic blue
            Color.hex("#059669"),  # Green
        ]

        for i, app in enumerate(apps):
            col = i % cols
            row = i // cols
            cx = x + gap_x * (col + 1)
            cy = y + gap_y * (row + 0.5)
            color = app_colors[i % len(app_colors)]

            # Float animation
            float_y = math.sin(anim_progress * 3.14 + i * 0.8) * 6
            cy += float_y

            # Circle background
            ctx.set_source_rgba(*color.with_alpha(alpha * 0.15).to_tuple())
            ctx.arc(cx, cy, logo_size / 2 + 8, 0, 2 * math.pi)
            ctx.fill()

            # Circle
            ctx.set_source_rgba(*color.with_alpha(alpha).to_tuple())
            ctx.arc(cx, cy, logo_size / 2, 0, 2 * math.pi)
            ctx.fill()

            # First letter
            ctx.set_source_rgba(1, 1, 1, alpha)
            ctx.set_font_size(logo_size * 0.4)
            ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
            letter = app[0].upper()
            tw = ctx.text_extents(letter)
            ctx.move_to(cx - tw.width / 2 - tw.x_bearing, cy - tw.height / 2 - tw.y_bearing)
            ctx.show_text(letter)

            # App name below
            ctx.set_source_rgba(0.2, 0.23, 0.28, alpha)
            ctx.set_font_size(12)
            ctx.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
            tw = ctx.text_extents(app)
            ctx.move_to(cx - tw.width / 2, cy + logo_size / 2 + 22)
            ctx.show_text(app)

    def _render_particle(self, ctx, el, alpha):
        ptype = el.props.get("ptype", "dot")
        cx, cy = el.get_center()
        size = el.props.get("size", 4)

        ctx.set_source_rgba(*el.color.with_alpha(alpha * 0.6).to_tuple())

        if ptype == "dot":
            ctx.arc(cx, cy, size, 0, 2 * math.pi)
            ctx.fill()
        elif ptype == "sparkle":
            for i in range(4):
                angle = i * math.pi / 2
                ctx.move_to(cx, cy)
                ctx.line_to(cx + math.cos(angle) * size * 2, cy + math.sin(angle) * size * 2)
                ctx.set_line_width(1)
                ctx.stroke()

    # ── Particles System ──────────────────────────────────────────────────────
    def draw_particles(self, ctx, config, time):
        count = config.get("count", 30)
        color = config.get("color", Color(1, 1, 1))
        speed = config.get("speed", 1.0)
        ptype = config.get("type", "dot")
        size_range = config.get("size", [2, 6])
        seed = config.get("seed", 42)
        np.random.seed(seed)

        for i in range(count):
            # Pseudo-random but deterministic
            t_offset = (i * 0.7 + seed)
            phase = (time * speed + t_offset) % 4.0
            phase_ratio = phase / 4.0

            x = (np.random.RandomState(i * 17 + seed).rand() * self.width)
            base_y = np.random.RandomState(i * 31 + seed).rand() * self.height
            y = base_y + math.sin(time * speed + i) * 20
            drift = math.sin(time * 0.5 + i * 0.3) * 10
            x += drift

            s = np.random.RandomState(i * 53 + seed).uniform(size_range[0], size_range[1])
            opacity = (1 - phase_ratio) * 0.4

            ctx.set_source_rgba(*color.with_alpha(opacity).to_tuple())
            if ptype == "dot":
                ctx.arc(x, y, s, 0, 2 * math.pi)
                ctx.fill()
            elif ptype == "sparkle":
                ctx.set_line_width(1)
                for j in range(4):
                    angle = j * math.pi / 2
                    ctx.move_to(x, y)
                    ctx.line_to(x + math.cos(angle) * s * 2, y + math.sin(angle) * s * 2)
                    ctx.stroke()

    # ── Scene Rendering ───────────────────────────────────────────────────────
    def render_scene_frame(self, ctx, scene, time, scene_duration, prev_scene=None, next_scene=None):
        """Render a single frame of a scene at given time"""
        scene_progress = time / scene_duration if scene_duration > 0 else 1.0

        # Transition in
        trans_in_dur = scene.transition_duration
        trans_out_dur = scene.transition_duration

        bg_alpha = 1.0
        if scene_progress < trans_in_dur / scene_duration:
            bg_alpha = scene_progress / (trans_in_dur / scene_duration)
            bg_alpha = Easing.ease_out(bg_alpha)

        # === Camera motion (zoom/pan) — cinematic ===
        cx, cy, zoom = 0.0, 0.0, 1.0
        if scene.camera_zoom_end is not None or scene.camera_x_end is not None or scene.camera_y_end is not None:
            t = Easing.ease_in_out(scene_progress)
            zoom = scene.camera_zoom + (scene.camera_zoom_end - scene.camera_zoom) * t if scene.camera_zoom_end else scene.camera_zoom
            cx = scene.camera_x + (scene.camera_x_end - scene.camera_x) * t if scene.camera_x_end else scene.camera_x
            cy = scene.camera_y + (scene.camera_y_end - scene.camera_y) * t if scene.camera_y_end else scene.camera_y

        # Apply camera transform BEFORE drawing
        if zoom != 1.0 or cx != 0.0 or cy != 0.0:
            w, h = self.width, self.height
            ctx.translate(w / 2 + cx, h / 2 + cy)
            ctx.scale(zoom, zoom)
            ctx.translate(-w / 2, -h / 2)

        # Background
        self.draw_background(ctx, scene, scene_progress)

        # Particles
        if scene.particle_config:
            self.draw_particles(ctx, scene.particle_config, time)

        # Update element animations
        for el in scene.elements:
            self._update_element_anim(el, time, scene_duration)

        # Render elements
        for el in scene.elements:
            self.render_element(ctx, el, scene_progress)

    def _update_element_anim(self, el, time, scene_duration):
        anim_in_start = el.props.get("anim_in_start", 0)
        anim_in_end = el.props.get("anim_in_end", 0.5)
        anim_out_start = el.props.get("anim_out_start", scene_duration - 0.3)
        anim_out_end = el.props.get("anim_out_end", scene_duration)

        if time < anim_in_start:
            el.anim_in = 0.0
        elif time < anim_in_end:
            t = (time - anim_in_start) / (anim_in_end - anim_in_start) if anim_in_end > anim_in_start else 1.0
            el.anim_in = min(1.0, max(0.0, t))
        else:
            el.anim_in = 1.0

        if time < anim_out_start:
            el.anim_out = 0.0
        elif time < anim_out_end:
            t = (time - anim_out_start) / (anim_out_end - anim_out_start) if anim_out_end > anim_out_start else 1.0
            el.anim_out = min(1.0, max(0.0, t))
        else:
            el.anim_out = 1.0

        # Update child elements if group
        if el.type == ElementType.GROUP:
            for child in el.children:
                self._update_element_anim(child, time, scene_duration)

        # Chart animation progress
        if el.type in (ElementType.CHART_BAR, ElementType.CHART_LINE):
            chart_start = el.props.get("chart_anim_start", anim_in_end)
            chart_end = el.props.get("chart_anim_end", chart_start + 1.0)
            if time < chart_start:
                el.props["anim_progress"] = 0.0
            elif time < chart_end:
                t = (time - chart_start) / (chart_end - chart_start)
                el.props["anim_progress"] = Easing.ease_out(t)
            else:
                el.props["anim_progress"] = 1.0

        # Ribbon/flow/integration continuous animation progress
        if el.type in (ElementType.RIBBON, ElementType.FLOW_LINES, ElementType.INTEGRATION_LOGOS):
            el.props["_anim_progress"] = time / scene_duration if scene_duration > 0 else 0


# ─── Video Compiler ────────────────────────────────────────────────────────────
class VideoCompiler:
    """Compiles frames + audio into final video using FFmpeg"""

    # Voice model paths
    VOICE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "voices")
    VOICES = {
        "female": os.path.join(VOICE_DIR, "en_US-lessac-medium.onnx"),
        "male": os.path.join(VOICE_DIR, "en_US-ryan-medium.onnx"),
    }
    PIPER_BIN = "/usr/local/bin/piper"

    @classmethod
    def generate_voiceover(cls, text, output_path, voice="female", speed=150, pitch=50):
        """Generate voiceover using Piper neural TTS (human-quality)"""
        clean = text.replace('\n', ' ').strip()
        if not clean:
            clean = " "

        # Map voice param to model path
        if voice in ("female", "male", "en-us", "en-us-female"):
            model = cls.VOICES.get("female" if voice in ("female", "en-us", "en-us-female") else "male")
        elif voice == "male":
            model = cls.VOICES.get("male")
        else:
            model = cls.VOICES.get("female")

        # Fallback to espeak-ng if Piper voice model missing
        if not model or not os.path.exists(model) or not os.path.exists(cls.PIPER_BIN):
            cmd = [
                "espeak-ng", "-v", "en-us",
                "-s", str(speed), "-p", str(pitch),
                "-w", output_path, clean.replace('"', '\\"')
            ]
            subprocess.run(cmd, capture_output=True, check=True)
            return output_path

        # Piper neural TTS — natural human voice
        env = os.environ.copy()
        env["ESPEAK_DATA_PATH"] = "/usr/local/share/espeak-ng-data"
        # Piper uses sentence_silence (sec between sentences) and length_scale (speed)
        # speed param maps: espeak wpm -> piper length_scale (1.0=normal, higher=slower)
        length_scale = max(0.5, min(2.0, 240.0 / max(speed, 80)))
        cmd = [
            cls.PIPER_BIN,
            "-m", model,
            "-f", output_path,
            "--sentence_silence", "0.2",
            "--length_scale", f"{length_scale:.2f}",
        ]
        proc = subprocess.run(cmd, input=clean, capture_output=True, text=True, env=env)
        if not os.path.exists(output_path):
            # Fallback to espeak
            subprocess.run(["espeak-ng", "-v", "en-us", "-w", output_path, clean.replace('"', '\\"')],
                           capture_output=True, check=True)
        return output_path

    @staticmethod
    def get_audio_duration(audio_path):
        """Get duration of audio file in seconds"""
        cmd = [
            "ffprobe", "-v", "error", "-show_entries",
            "format=duration", "-of",
            "default=noprint_wrappers=1:nokey=1", audio_path
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
        try:
            return float(result.stdout.strip())
        except:
            return 0.0

    @staticmethod
    def add_silence(audio_path, duration, output_path):
        """Add silence to the end of audio"""
        cmd = [
            "ffmpeg", "-y", "-i", audio_path,
            "-af", f"apad=pad_dur={duration}",
            "-t", str(duration + 5),
            output_path
        ]
        subprocess.run(cmd, capture_output=True, check=True)

    @staticmethod
    def concat_audio(audio_files, output_path):
        """Concatenate multiple audio files"""
        list_file = os.path.join(os.path.dirname(output_path), "audio_list.txt")
        with open(list_file, 'w') as f:
            for af in audio_files:
                f.write(f"file '{af}'\n")
        cmd = [
            "ffmpeg", "-y", "-f", "concat", "-safe", "0",
            "-i", list_file, "-c", "copy", output_path
        ]
        subprocess.run(cmd, capture_output=True, check=True)
        os.remove(list_file)
        return output_path

    @staticmethod
    def frames_to_video(frames_dir, audio_path, output_path, fps=30, width=1920, height=1080):
        """Convert PNG frames + audio to MP4 video"""
        frames_pattern = os.path.join(frames_dir, "frame_%06d.png")
        cmd = [
            "ffmpeg", "-y",
            "-framerate", str(fps),
            "-i", frames_pattern,
            "-i", audio_path,
            "-c:v", "libx264",
            "-preset", "fast",
            "-crf", "23",
            "-pix_fmt", "yuv420p",
            "-c:a", "aac",
            "-b:a", "192k",
            "-shortest",
            "-movflags", "+faststart",
            "-s", f"{width}x{height}",
            output_path
        ]
        subprocess.run(cmd, capture_output=True, check=True)
        return output_path

    @staticmethod
    def frames_to_video_no_audio(frames_dir, output_path, fps=30, width=1920, height=1080):
        """Convert PNG frames to MP4 without audio"""
        frames_pattern = os.path.join(frames_dir, "frame_%06d.png")
        cmd = [
            "ffmpeg", "-y",
            "-framerate", str(fps),
            "-i", frames_pattern,
            "-c:v", "libx264",
            "-preset", "fast",
            "-crf", "23",
            "-pix_fmt", "yuv420p",
            "-movflags", "+faststart",
            "-s", f"{width}x{height}",
            output_path
        ]
        subprocess.run(cmd, capture_output=True, check=True)
        return output_path

    @staticmethod
    def extract_audio_from_video(video_path, output_path):
        cmd = ["ffmpeg", "-y", "-i", video_path, "-vn", "-acodec", "pcm_s16le", output_path]
        subprocess.run(cmd, capture_output=True, check=True)

    @staticmethod
    def replace_audio(video_path, audio_path, output_path):
        cmd = [
            "ffmpeg", "-y",
            "-i", video_path, "-i", audio_path,
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
            "-map", "0:v:0", "-map", "1:a:0",
            "-shortest", output_path
        ]
        subprocess.run(cmd, capture_output=True, check=True)


# ─── Video Builder ────────────────────────────────────────────────────────────
class VideoBuilder:
    """High-level video builder: scenes → frames → video"""

    def __init__(self, width=DEFAULT_WIDTH, height=DEFAULT_HEIGHT, fps=DEFAULT_FPS):
        self.width = width
        self.height = height
        self.fps = fps
        self.renderer = Renderer(width, height, fps)
        self.scenes: List[Scene] = []
        self.style = Style()
        self.renderer.style = self.style
        self.voiceover_enabled = True
        self.voiceover_voice = "en-us"
        self.voiceover_speed = 150
        self.voiceover_pitch = 50

    def set_style(self, style: Style):
        self.style = style
        self.renderer.style = style

    def add_scene(self, scene: Scene):
        self.scenes.append(scene)

    def build(self, output_path, with_voiceover=True, progress_callback=None):
        """Build the complete video"""
        self.renderer.init_temp("build")
        temp_dir = self.renderer.temp_dir
        frames_dir = os.path.join(temp_dir, "frames")

        total_frames = 0
        audio_segments = []

        for si, scene in enumerate(self.scenes):
            if progress_callback:
                progress_callback(f"Rendering scene {si+1}/{len(self.scenes)}: {scene.name}")

            # Determine scene duration
            if with_voiceover and scene.voiceover:
                # Generate voiceover and use its duration
                audio_path = os.path.join(temp_dir, f"voice_{si}.wav")
                VideoCompiler.generate_voiceover(
                    scene.voiceover, audio_path,
                    self.voiceover_voice, self.voiceover_speed, self.voiceover_pitch
                )
                audio_dur = VideoCompiler.get_audio_duration(audio_path)
                # Add small padding
                scene_duration = audio_dur + 0.5
                audio_segments.append(audio_path)
            else:
                scene_duration = scene.duration

            scene.duration = scene_duration

            # Render frames
            num_frames = int(scene_duration * self.fps)
            for fi in range(num_frames):
                time = fi / self.fps
                surface, ctx = self.renderer.create_surface()
                self.renderer.render_scene_frame(ctx, scene, time, scene_duration)
                self.renderer.save_frame(surface, total_frames + fi)
                surface.finish()

                if progress_callback and fi % 30 == 0:
                    pct = fi / num_frames * 100
                    progress_callback(f"  Scene {si+1} frame {fi}/{num_frames} ({pct:.0f}%)")

            total_frames += num_frames

        if progress_callback:
            progress_callback("Encoding video with FFmpeg...")

        # Combine audio
        if with_voiceover and audio_segments:
            # Concat all audio segments
            combined_audio = os.path.join(temp_dir, "combined_audio.wav")
            if len(audio_segments) > 1:
                # Need to add silence between scenes based on scene durations
                # First, let's create a padded version of each
                padded = []
                for i, af in enumerate(audio_segments):
                    scene = self.scenes[i]
                    padded_path = os.path.join(temp_dir, f"padded_{i}.wav")
                    # Get audio duration and pad to scene duration
                    audio_dur = VideoCompiler.get_audio_duration(af)
                    pad_needed = scene.duration - audio_dur
                    if pad_needed > 0:
                        cmd = ["ffmpeg", "-y", "-i", af, "-af",
                               f"apad=pad_dur={pad_needed}", padded_path]
                        subprocess.run(cmd, capture_output=True, check=True)
                    else:
                        shutil.copy(af, padded_path)
                    padded.append(padded_path)

                VideoCompiler.concat_audio(padded, combined_audio)
            else:
                shutil.copy(audio_segments[0], combined_audio)

            VideoCompiler.frames_to_video(frames_dir, combined_audio, output_path, self.fps,
                                           self.width, self.height)
        else:
            VideoCompiler.frames_to_video_no_audio(frames_dir, output_path, self.fps,
                                                    self.width, self.height)

        if progress_callback:
            progress_callback(f"Video saved to {output_path}")

        self.renderer.cleanup_temp()

        return output_path

    def build_frames_only(self, output_dir, progress_callback=None):
        """Render all frames without encoding (useful for preview)"""
        self.renderer.init_temp("frames")
        temp_dir = self.renderer.temp_dir
        frames_dir = os.path.join(temp_dir, "frames")

        total_frames = 0
        for si, scene in enumerate(self.scenes):
            num_frames = int(scene.duration * self.fps)
            for fi in range(num_frames):
                time = fi / self.fps
                surface, ctx = self.renderer.create_surface()
                self.renderer.render_scene_frame(ctx, scene, time, scene.duration)
                frame_path = os.path.join(output_dir, f"scene_{si:02d}_frame_{fi:06d}.png")
                surface.write_to_png(frame_path)
                surface.finish()
            total_frames += num_frames

        self.renderer.cleanup_temp()
        return total_frames


# ─── Element Factory Helpers ─────────────────────────────────────────────────
class Elements:
    """Helper factory for creating common elements"""

    @staticmethod
    def text(id, text, x, y, w, h, font_size=24, color=None, font_family="DejaVu Sans",
             weight="normal", align="center", anim_in="fade", anim_in_start=0, anim_in_end=0.5):
        return Element(
            id=id, type=ElementType.TEXT, x=x, y=y, w=w, h=h,
            text=text, font_size=font_size,
            text_color=color or Color.hex("#1E293B"),
            font_family=font_family, font_weight=weight, text_align=align,
            anim_in_type=anim_in,
            props={"anim_in_start": anim_in_start, "anim_in_end": anim_in_end}
        )

    @staticmethod
    def rect(id, x, y, w, h, color=None, radius=0, anim_in="fade",
             anim_in_start=0, anim_in_end=0.5, **kwargs):
        el = Element(
            id=id, type=ElementType.ROUNDED_RECT if radius > 0 else ElementType.RECT,
            x=x, y=y, w=w, h=h,
            color=color or Color.hex("#FFFFFF"), radius=radius,
            anim_in_type=anim_in,
            props={"anim_in_start": anim_in_start, "anim_in_end": anim_in_end, **kwargs}
        )
        return el

    @staticmethod
    def circle(id, cx, cy, r, color=None, anim_in="scale",
               anim_in_start=0, anim_in_end=0.5, **kwargs):
        return Element(
            id=id, type=ElementType.CIRCLE,
            x=cx - r, y=cy - r, w=r * 2, h=r * 2,
            color=color or Color.hex("#2563EB"),
            anim_in_type=anim_in,
            props={"anim_in_start": anim_in_start, "anim_in_end": anim_in_end, **kwargs}
        )

    @staticmethod
    def icon(id, x, y, w, h, icon_type="check", color=None,
             anim_in="scale", anim_in_start=0, anim_in_end=0.5, **kwargs):
        return Element(
            id=id, type=ElementType.ICON, x=x, y=y, w=w, h=h,
            color=color or Color.hex("#2563EB"),
            props={"icon_type": icon_type, "anim_in_start": anim_in_start,
                   "anim_in_end": anim_in_end, **kwargs},
            anim_in_type=anim_in
        )

    @staticmethod
    def image(id, x, y, w, h, image_path, anim_in="fade",
              anim_in_start=0, anim_in_end=0.5, **kwargs):
        return Element(
            id=id, type=ElementType.IMAGE, x=x, y=y, w=w, h=h,
            props={"image_path": image_path, "anim_in_start": anim_in_start,
                   "anim_in_end": anim_in_end, **kwargs},
            anim_in_type=anim_in
        )

    @staticmethod
    def line(id, x1, y1, x2, y2, color=None, width=3, anim_in="fade",
             anim_in_start=0, anim_in_end=0.5, **kwargs):
        return Element(
            id=id, type=ElementType.LINE, x=x1, y=y1, w=x2-x1, h=0,
            color=color or Color.hex("#2563EB"), stroke_width=width,
            props={"end": (x2, y2), "anim_in_start": anim_in_start,
                   "anim_in_end": anim_in_end, **kwargs},
            anim_in_type=anim_in
        )

    @staticmethod
    def browser(id, x, y, w, h, url="https://myapp.com", content=None,
                anim_in="scale", anim_in_start=0, anim_in_end=0.6):
        return Element(
            id=id, type=ElementType.BROWSER_MOCKUP, x=x, y=y, w=w, h=h,
            props={"url": url, "content": content or [],
                   "anim_in_start": anim_in_start, "anim_in_end": anim_in_end},
            anim_in_type=anim_in
        )

    @staticmethod
    def phone(id, x, y, w, h, content=None,
              anim_in="scale", anim_in_start=0, anim_in_end=0.6):
        return Element(
            id=id, type=ElementType.PHONE_MOCKUP, x=x, y=y, w=w, h=h,
            props={"content": content or [],
                   "anim_in_start": anim_in_start, "anim_in_end": anim_in_end},
            anim_in_type=anim_in
        )

    @staticmethod
    def dashboard(id, x, y, w, h, **kwargs):
        anim_in = kwargs.pop("anim_in", "scale")
        anim_in_start = kwargs.pop("anim_in_start", 0)
        anim_in_end = kwargs.pop("anim_in_end", 0.8)
        return Element(
            id=id, type=ElementType.DASHBOARD_MOCKUP, x=x, y=y, w=w, h=h,
            props={**kwargs, "anim_in_start": anim_in_start, "anim_in_end": anim_in_end},
            anim_in_type=anim_in
        )

    @staticmethod
    def chart_bar(id, x, y, w, h, bars=None, labels=None, bar_color=None,
                  anim_in="scale", anim_in_start=0, anim_in_end=0.5, **kwargs):
        return Element(
            id=id, type=ElementType.CHART_BAR, x=x, y=y, w=w, h=h,
            props={"bars": bars or [50, 70, 45, 85, 60],
                   "labels": labels or [], "bar_color": bar_color or Color.hex("#2563EB"),
                   "anim_in_start": anim_in_start, "anim_in_end": anim_in_end,
                   **kwargs},
            anim_in_type=anim_in
        )

    @staticmethod
    def chart_line(id, x, y, w, h, points=None, line_color=None,
                   anim_in="scale", anim_in_start=0, anim_in_end=0.5, **kwargs):
        return Element(
            id=id, type=ElementType.CHART_LINE, x=x, y=y, w=w, h=h,
            props={"points": points or [(0, 0.5), (0.25, 0.3), (0.5, 0.7), (0.75, 0.5), (1, 0.9)],
                   "line_color": line_color or Color.hex("#2563EB"),
                   "anim_in_start": anim_in_start, "anim_in_end": anim_in_end,
                   **kwargs},
            anim_in_type=anim_in
        )

    @staticmethod
    def group(id, children, anim_in="fade", anim_in_start=0, anim_in_end=0.5):
        el = Element(id=id, type=ElementType.GROUP, anim_in_type=anim_in,
                     props={"anim_in_start": anim_in_start, "anim_in_end": anim_in_end})
        el.children = children
        return el

    @staticmethod
    def ribbon(id, x, y, w, h, ribbons=None, anim_in="fade",
               anim_in_start=0, anim_in_end=1.0, **kwargs):
        return Element(
            id=id, type=ElementType.RIBBON, x=x, y=y, w=w, h=h,
            props={"ribbons": ribbons or [], "anim_in_start": anim_in_start,
                   "anim_in_end": anim_in_end, **kwargs},
            anim_in_type=anim_in
        )

    @staticmethod
    def flow_lines(id, x, y, w, h, lines=8, color=None, anim_in="fade",
                   anim_in_start=0, anim_in_end=1.0, **kwargs):
        return Element(
            id=id, type=ElementType.FLOW_LINES, x=x, y=y, w=w, h=h,
            color=color or Color.hex("#80a8f0"),
            props={"lines": lines, "anim_in_start": anim_in_start,
                   "anim_in_end": anim_in_end, **kwargs},
            anim_in_type=anim_in
        )

    @staticmethod
    def email_inbox(id, x, y, w, h, anim_in="scale",
                    anim_in_start=0, anim_in_end=0.8, **kwargs):
        return Element(
            id=id, type=ElementType.EMAIL_INBOX, x=x, y=y, w=w, h=h,
            props={"anim_in_start": anim_in_start, "anim_in_end": anim_in_end, **kwargs},
            anim_in_type=anim_in
        )

    @staticmethod
    def ai_popup(id, x, y, w, h, anim_in="slide_up",
                 anim_in_start=0.2, anim_in_end=0.8, **kwargs):
        return Element(
            id=id, type=ElementType.AI_POPUP, x=x, y=y, w=w, h=h,
            props={"anim_in_start": anim_in_start, "anim_in_end": anim_in_end, **kwargs},
            anim_in_type=anim_in
        )

    @staticmethod
    def outbox(id, x, y, w, h, anim_in="scale",
               anim_in_start=0, anim_in_end=0.8, **kwargs):
        return Element(
            id=id, type=ElementType.OUTBOX, x=x, y=y, w=w, h=h,
            props={"anim_in_start": anim_in_start, "anim_in_end": anim_in_end, **kwargs},
            anim_in_type=anim_in
        )

    @staticmethod
    def integration_logos(id, x, y, w, h, apps=None, anim_in="fade",
                          anim_in_start=0, anim_in_end=1.0, **kwargs):
        return Element(
            id=id, type=ElementType.INTEGRATION_LOGOS, x=x, y=y, w=w, h=h,
            props={"apps": apps or ["Gmail", "LinkedIn", "Salesforce"],
                   "anim_in_start": anim_in_start, "anim_in_end": anim_in_end, **kwargs},
            anim_in_type=anim_in
        )
