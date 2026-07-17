"""
SaaS Explainer Video Templates — Pre-built professional scene structures
Each template follows the proven explainer video formula: Hook → Agitate → Solution → How → Proof → CTA
"""
from .core import (
    Scene, Element, Elements, Color, Style, Easing,
    ElementType, VideoBuilder, VideoCompiler
)
import math
import os

# ─── Style Presets ────────────────────────────────────────────────────────────

STYLES = {
    "modern_blue": Style(
        name="modern_blue",
        primary=Color.hex("#2563EB"),
        secondary=Color.hex("#7C3AED"),
        accent=Color.hex("#F59E0B"),
        bg_light=Color.hex("#F8FAFC"),
        bg_dark=Color.hex("#0F172A"),
        text_light=Color.hex("#1E293B"),
        text_dark=Color.hex("#F1F5F9"),
        text_muted=Color.hex("#64748B"),
        success=Color.hex("#10B981"),
        danger=Color.hex("#EF4444"),
        font_heading="DejaVu Sans",
        font_body="DejaVu Sans",
        font_mono="DejaVu Sans Mono",
        corner_radius=12,
        shadow_blur=20,
    ),
    "dark_tech": Style(
        name="dark_tech",
        primary=Color.hex("#00D9FF"),
        secondary=Color.hex("#A855F7"),
        accent=Color.hex("#FF0080"),
        bg_light=Color.hex("#0A0E1A"),
        bg_dark=Color.hex("#050811"),
        text_light=Color.hex("#E2E8F0"),
        text_dark=Color.hex("#F8FAFC"),
        text_muted=Color.hex("#64748B"),
        success=Color.hex("#00FF88"),
        danger=Color.hex("#FF3366"),
        font_heading="DejaVu Sans",
        font_body="DejaVu Sans",
        font_mono="DejaVu Sans Mono",
        corner_radius=8,
        shadow_blur=30,
    ),
    "warm_startup": Style(
        name="warm_startup",
        primary=Color.hex("#F97316"),
        secondary=Color.hex("#EC4899"),
        accent=Color.hex("#06B6D4"),
        bg_light=Color.hex("#FFFBF5"),
        bg_dark=Color.hex("#1A0F0A"),
        text_light=Color.hex("#1C1917"),
        text_dark=Color.hex("#FEF3C7"),
        text_muted=Color.hex("#78716C"),
        success=Color.hex("#22C55E"),
        danger=Color.hex("#DC2626"),
        font_heading="DejaVu Sans",
        font_body="DejaVu Sans",
        font_mono="DejaVu Sans Mono",
        corner_radius=16,
        shadow_blur=25,
    ),
    "enterprise_green": Style(
        name="enterprise_green",
        primary=Color.hex("#059669"),
        secondary=Color.hex("#0D9488"),
        accent=Color.hex("#F59E0B"),
        bg_light=Color.hex("#F0FDF4"),
        bg_dark=Color.hex("#022C22"),
        text_light=Color.hex("#064E3B"),
        text_dark=Color.hex("#D1FAE5"),
        text_muted=Color.hex("#6B7280"),
        success=Color.hex("#10B981"),
        danger=Color.hex("#EF4444"),
        font_heading="DejaVu Sans",
        font_body="DejaVu Sans",
        font_mono="DejaVu Sans Mono",
        corner_radius=10,
        shadow_blur=18,
    ),
    "purple_sunset": Style(
        name="purple_sunset",
        primary=Color.hex("#8B5CF6"),
        secondary=Color.hex("#EC4899"),
        accent=Color.hex("#FCD34D"),
        bg_light=Color.hex("#FAF5FF"),
        bg_dark=Color.hex("#1E1043"),
        text_light=Color.hex("#2E1065"),
        text_dark=Color.hex("#F3E8FF"),
        text_muted=Color.hex("#7C3AED"),
        success=Color.hex("#10B981"),
        danger=Color.hex("#EF4444"),
        font_heading="DejaVu Sans",
        font_body="DejaVu Sans",
        font_mono="DejaVu Sans Mono",
        corner_radius=14,
        shadow_blur=22,
    ),
}


class ExplainerVideo:
    """
    Complete SaaS explainer video builder.
    Input: product info (name, tagline, features, pain points, etc.)
    Output: Professional animated video with voiceover
    """

    def __init__(self, style_name="modern_blue", width=1920, height=1080, fps=30, custom_style=None):
        self.builder = VideoBuilder(width, height, fps)
        if custom_style:
            self.style = custom_style
        else:
            self.style = STYLES.get(style_name, STYLES["modern_blue"])
        self.builder.set_style(self.style)
        self.W = width
        self.H = height
        self.cx = width / 2
        self.cy = height / 2
        self.logo_path = None  # set by analyzer

    def build_video(self, product, output_path, with_voiceover=True, progress_callback=None):
        self.logo_path = product.get("logo_path")
        scenes = []
        scenes.append(self._scene_hook(product))
        scenes.append(self._scene_agitate(product))
        scenes.append(self._scene_solution_intro(product))
        scenes.append(self._scene_features(product))
        scenes.append(self._scene_proof(product))
        scenes.append(self._scene_cta(product))

        for scene in scenes:
            self.builder.add_scene(scene)

        return self.builder.build(output_path, with_voiceover, progress_callback)

    # ── Scene 1: Hook ───────────────────────────────────────────────────────
    def _scene_hook(self, product):
        s = self.style
        pain = product.get("pain_points", ["Wasting time on manual tasks"])[0]

        scene = Scene(
            name="Hook",
            duration=6,
            background=s.bg_dark,
            bg_gradient=(s.bg_dark, s.bg_dark.darker(0.08), "diagonal"),
            voiceover=f"{pain}. Sound familiar?",
            transition_in="fade",
            transition_out="fade",
            # Slow zoom in for tension
            camera_zoom=1.05,
            camera_zoom_end=1.15,
            particle_config={
                "count": 25, "color": s.primary.with_alpha(0.25),
                "speed": 0.4, "type": "dot", "size": [2, 6], "seed": 10
            }
        )

        # Top accent bar
        scene.elements.append(Elements.rect(
            "hook_bar", 0, 0, self.W, 6,
            color=s.primary, radius=0,
            anim_in="slide_right", anim_in_start=0, anim_in_end=0.4,
            shadow=False
        ))

        # Main problem text — large, bold, centered
        scene.elements.append(Elements.text(
            "hook_text", pain, 150, self.cy - 120, self.W - 300, 200,
            font_size=64, color=s.text_dark, weight="bold", align="center",
            anim_in="typewriter", anim_in_start=0.3, anim_in_end=3.5
        ))

        # Accent line
        line_w = 120
        scene.elements.append(Elements.rect(
            "hook_line", self.cx - line_w/2, self.cy + 100, line_w, 4,
            color=s.primary, radius=2,
            anim_in="scale", anim_in_start=3.5, anim_in_end=4.2,
            shadow=False
        ))

        # "Sound familiar?" text
        scene.elements.append(Elements.text(
            "hook_sub", "Sound familiar?", 150, self.cy + 130,
            self.W - 300, 60, font_size=30, color=s.primary, align="center",
            anim_in="fade", anim_in_start=4.0, anim_in_end=5.0
        ))

        return scene

    # ── Scene 2: Agitate ───────────────────────────────────────────────────
    def _scene_agitate(self, product):
        s = self.style
        pains = product.get("pain_points", ["Problem 1", "Problem 2", "Problem 3"])[:3]

        scene = Scene(
            name="Agitate",
            duration=8,
            background=s.bg_light,
            voiceover=f"And it gets worse. {'. '.join(pains)}. There has to be a better way.",
            transition_in="fade",
            transition_out="fade",
        )

        # Title
        scene.elements.append(Elements.text(
            "agitate_title", "The real cost?", self.cx - 400, 60, 800, 70,
            font_size=42, color=s.text_light, weight="bold", align="center",
            anim_in="slide_down", anim_in_start=0.2, anim_in_end=0.8
        ))

        # Pain cards
        card_h = 140
        card_gap = 30
        start_y = 190
        card_x = 250
        card_w = self.W - 500

        for i, pain in enumerate(pains):
            y = start_y + i * (card_h + card_gap)

            # Card
            scene.elements.append(Elements.rect(
                f"pain_card_{i}", card_x, y, card_w, card_h,
                color=Color(1, 1, 1), radius=s.corner_radius,
                anim_in="slide_left", anim_in_start=0.5 + i * 0.7, anim_in_end=1.2 + i * 0.7,
                shadow=True
            ))

            # Red accent bar on left
            scene.elements.append(Elements.rect(
                f"pain_bar_{i}", card_x, y, 6, card_h,
                color=s.danger, radius=0,
                anim_in="slide_up", anim_in_start=0.7 + i * 0.7, anim_in_end=1.0 + i * 0.7,
                shadow=False
            ))

            # X icon in circle
            icon_size = 70
            icon_cx = card_x + 60 + icon_size/2
            icon_cy = y + card_h/2
            scene.elements.append(Elements.circle(
                f"pain_icon_bg_{i}", icon_cx, icon_cy, 30,
                color=s.danger.with_alpha(0.12),
                anim_in="scale", anim_in_start=0.8 + i * 0.7, anim_in_end=1.3 + i * 0.7
            ))
            scene.elements.append(Elements.icon(
                f"pain_icon_{i}", icon_cx - 20, icon_cy - 20, 40, 40,
                icon_type="x", color=s.danger,
                anim_in="scale", anim_in_start=1.0 + i * 0.7, anim_in_end=1.5 + i * 0.7
            ))

            # Pain text — vertically centered in card
            scene.elements.append(Elements.text(
                f"pain_text_{i}", pain, card_x + 130, y, card_w - 160, card_h,
                font_size=32, color=s.text_light, weight="bold", align="left",
                anim_in="fade", anim_in_start=1.0 + i * 0.7, anim_in_end=1.6 + i * 0.7
            ))

        return scene

    # ── Scene 3: Solution Intro ────────────────────────────────────────────
    def _scene_solution_intro(self, product):
        s = self.style
        name = product.get("name", "ProductX")
        tagline = product.get("tagline", "The modern way to get things done")

        scene = Scene(
            name="Solution Intro",
            duration=6,
            background=s.bg_dark,
            bg_gradient=(s.primary.darker(0.2), s.secondary.darker(0.3), "diagonal"),
            voiceover=f"Meet {name}. {tagline}.",
            transition_in="fade",
            transition_out="fade",
            # Cinematic: slow zoom in from 1.0 to 1.12
            camera_zoom=1.0,
            camera_zoom_end=1.12,
        )
        scene.particle_config = {
            "count": 35, "color": s.accent.with_alpha(0.4),
            "speed": 0.7, "type": "sparkle", "size": [3, 8], "seed": 25
        }

        # Actual logo image (if available) — replaces generic circle
        if self.logo_path and os.path.exists(self.logo_path):
            logo_w, logo_h = 280, 140
            scene.elements.append(Elements.image(
                "logo_img", self.cx - logo_w/2, self.cy - 200, logo_w, logo_h,
                self.logo_path,
                anim_in="scale", anim_in_start=0.2, anim_in_end=0.9,
                bg_padding=20, bg_radius=16, radius=0
            ))
        else:
            # Fallback: Logo circle with gradient feel
            scene.elements.append(Elements.circle(
                "logo_outer", self.cx, self.cy - 130, 90,
                color=s.accent.with_alpha(0.2),
                anim_in="scale", anim_in_start=0.2, anim_in_end=0.9
            ))
            scene.elements.append(Elements.circle(
                "logo_circle", self.cx, self.cy - 130, 65,
                color=s.accent,
                anim_in="scale", anim_in_start=0.4, anim_in_end=1.1
            ))

        # Product name — big
        scene.elements.append(Elements.text(
            "product_name", name, 150, self.cy - 30, self.W - 300, 100,
            font_size=76, color=s.text_dark, weight="bold", align="center",
            anim_in="slide_up", anim_in_start=0.9, anim_in_end=1.6
        ))

        # Tagline
        scene.elements.append(Elements.text(
            "tagline", tagline, 200, self.cy + 80, self.W - 400, 80,
            font_size=34, color=s.text_dark.with_alpha(0.85), align="center",
            anim_in="fade", anim_in_start=1.6, anim_in_end=2.5
        ))

        return scene

    # ── Scene 4: Features ─────────────────────────────────────────────────
    def _scene_features(self, product):
        s = self.style
        features = product.get("features", [])[:3]

        feature_vo = ". ".join([f"{f.get('title', '')}. {f.get('description', '')}" for i, f in enumerate(features)])

        scene = Scene(
            name="Features",
            duration=12,
            background=s.bg_light,
            voiceover=feature_vo if feature_vo else "Here is how it works.",
            transition_in="fade",
            transition_out="fade",
        )

        # Title
        scene.elements.append(Elements.text(
            "features_title", "How it works", self.cx - 400, 60, 800, 70,
            font_size=42, color=s.text_light, weight="bold", align="center",
            anim_in="slide_down", anim_in_start=0.2, anim_in_end=0.8
        ))

        # Feature cards
        if len(features) <= 3:
            card_w = 440
            gap = 40
            total_w = card_w * 3 + gap * 2
            start_x = (self.W - total_w) / 2
            card_y = 190
            card_h = 520

            colors = [s.primary, s.secondary, s.accent]

            for i, feat in enumerate(features):
                x = start_x + i * (card_w + gap)
                ci = i

                # Card
                scene.elements.append(Elements.rect(
                    f"feat_card_{i}", x, card_y, card_w, card_h,
                    color=Color(1, 1, 1), radius=s.corner_radius,
                    anim_in="slide_up", anim_in_start=0.5 + i * 0.5, anim_in_end=1.2 + i * 0.5,
                    shadow=True
                ))

                # Top accent bar
                scene.elements.append(Elements.rect(
                    f"feat_top_{i}", x, card_y, card_w, 6,
                    color=colors[ci], radius=0,
                    anim_in="slide_right", anim_in_start=0.7 + i * 0.5, anim_in_end=1.0 + i * 0.5,
                    shadow=False
                ))

                # Icon circle background
                icon_cx = x + card_w / 2
                icon_cy = card_y + 130
                scene.elements.append(Elements.circle(
                    f"feat_icon_bg_{i}", icon_cx, icon_cy, 50,
                    color=colors[ci].with_alpha(0.12),
                    anim_in="scale", anim_in_start=0.8 + i * 0.5, anim_in_end=1.3 + i * 0.5
                ))

                # Icon
                scene.elements.append(Elements.icon(
                    f"feat_icon_{i}", icon_cx - 30, icon_cy - 30, 60, 60,
                    icon_type=feat.get("icon", "check"), color=colors[ci],
                    anim_in="scale", anim_in_start=1.0 + i * 0.5, anim_in_end=1.5 + i * 0.5
                ))

                # Title
                scene.elements.append(Elements.text(
                    f"feat_title_{i}", feat.get("title", f"Feature {i+1}"),
                    x + 20, card_y + 210, card_w - 40, 60,
                    font_size=30, color=s.text_light, weight="bold", align="center",
                    anim_in="fade", anim_in_start=1.2 + i * 0.5, anim_in_end=1.8 + i * 0.5
                ))

                # Description
                scene.elements.append(Elements.text(
                    f"feat_desc_{i}", feat.get("description", ""),
                    x + 30, card_y + 290, card_w - 60, 160,
                    font_size=22, color=s.text_muted, align="center",
                    anim_in="fade", anim_in_start=1.5 + i * 0.5, anim_in_end=2.2 + i * 0.5
                ))

                # Number badge at bottom
                scene.elements.append(Elements.circle(
                    f"feat_num_bg_{i}", x + card_w / 2, card_y + card_h - 50, 22,
                    color=colors[ci].with_alpha(0.15),
                    anim_in="scale", anim_in_start=1.8 + i * 0.5, anim_in_end=2.3 + i * 0.5
                ))
                scene.elements.append(Elements.text(
                    f"feat_num_{i}", str(i + 1),
                    x + card_w / 2 - 15, card_y + card_h - 65, 30, 30,
                    font_size=20, color=colors[ci], weight="bold", align="center",
                    anim_in="fade", anim_in_start=2.0 + i * 0.5, anim_in_end=2.5 + i * 0.5
                ))

        return scene

    # ── Scene 5: Proof ────────────────────────────────────────────────────
    def _scene_proof(self, product):
        s = self.style
        proof = product.get("proof", "Trusted by thousands of teams worldwide")

        scene = Scene(
            name="Proof",
            duration=6,
            background=s.bg_dark,
            bg_gradient=(s.primary.darker(0.3), s.bg_dark, "vertical"),
            voiceover=proof,
            transition_in="fade",
            transition_out="fade",
            particle_config={
                "count": 30, "color": s.success.with_alpha(0.25),
                "speed": 0.5, "type": "dot", "size": [2, 6], "seed": 50
            }
        )

        # Star rating
        star_y = 180
        star_gap = 55
        star_start = self.cx - 2 * star_gap
        for i in range(5):
            scene.elements.append(Elements.icon(
                f"star_{i}", star_start + i * star_gap, star_y, 45, 45,
                icon_type="star", color=s.accent,
                anim_in="pop", anim_in_start=0.2 + i * 0.12, anim_in_end=0.5 + i * 0.12
            ))

        # Proof text
        scene.elements.append(Elements.text(
            "proof_text", proof, 150, 290, self.W - 300, 180,
            font_size=46, color=s.text_dark, weight="bold", align="center",
            anim_in="fade", anim_in_start=1.2, anim_in_end=2.2
        ))

        # Stats row
        stats = product.get("stats", [
            {"value": "10k+", "label": "Active Users"},
            {"value": "99.9%", "label": "Uptime"},
            {"value": "4.9/5", "label": "Rating"},
        ])

        stat_w = 280
        stat_gap = 50
        total_sw = stat_w * 3 + stat_gap * 2
        sx = (self.W - total_sw) / 2
        stat_y = 530

        for i, stat in enumerate(stats[:3]):
            x = sx + i * (stat_w + stat_gap)

            # Background card
            scene.elements.append(Elements.rect(
                f"stat_card_{i}", x, stat_y, stat_w, 130,
                color=Color(1, 1, 1, 0.08), radius=s.corner_radius,
                anim_in="scale", anim_in_start=2.0 + i * 0.3, anim_in_end=2.6 + i * 0.3,
                shadow=False
            ))

            # Value
            scene.elements.append(Elements.text(
                f"stat_val_{i}", stat["value"], x, stat_y + 20, stat_w, 60,
                font_size=52, color=s.primary, weight="bold", align="center",
                anim_in="scale", anim_in_start=2.1 + i * 0.3, anim_in_end=2.7 + i * 0.3
            ))
            # Label
            scene.elements.append(Elements.text(
                f"stat_label_{i}", stat["label"], x, stat_y + 85, stat_w, 35,
                font_size=22, color=s.text_muted, align="center",
                anim_in="fade", anim_in_start=2.4 + i * 0.3, anim_in_end=3.0 + i * 0.3
            ))

        return scene

    # ── Scene 6: CTA ──────────────────────────────────────────────────────
    def _scene_cta(self, product):
        s = self.style
        name = product.get("name", "ProductX")
        cta = product.get("cta", "Start your free trial today")
        url = product.get("url", "https://productx.com")

        scene = Scene(
            name="CTA",
            duration=5,
            background=s.bg_dark,
            bg_gradient=(s.primary, s.secondary, "diagonal"),
            voiceover=f"{cta}. Visit {url} to get started.",
            transition_in="fade",
            transition_out="fade",
            # Slow zoom out for grand finale
            camera_zoom=1.1,
            camera_zoom_end=1.0,
            particle_config={
                "count": 40, "color": Color(1, 1, 1, 0.25),
                "speed": 0.9, "type": "dot", "size": [2, 7], "seed": 99
            }
        )

        # Product name
        scene.elements.append(Elements.text(
            "cta_name", name, 150, 180, self.W - 300, 80,
            font_size=56, color=s.text_dark, weight="bold", align="center",
            anim_in="slide_down", anim_in_start=0.2, anim_in_end=0.8
        ))

        # CTA button
        btn_w = 460
        btn_h = 85
        btn_x = (self.W - btn_w) / 2
        btn_y = 340
        scene.elements.append(Elements.rect(
            "cta_btn", btn_x, btn_y, btn_w, btn_h,
            color=Color(1, 1, 1), radius=42,
            anim_in="scale", anim_in_start=0.8, anim_in_end=1.4,
            shadow=True
        ))

        # Button text
        scene.elements.append(Elements.text(
            "cta_btn_text", cta, btn_x, btn_y, btn_w, btn_h,
            font_size=30, color=s.primary, weight="bold", align="center",
            anim_in="fade", anim_in_start=1.2, anim_in_end=1.8
        ))

        # URL
        scene.elements.append(Elements.text(
            "cta_url", url, 150, 480, self.W - 300, 50,
            font_size=28, color=s.text_dark.with_alpha(0.8), align="center",
            anim_in="fade", anim_in_start=1.8, anim_in_end=2.5
        ))

        return scene


# ─── Dashboard Demo Scene ──────────────────────────────────────────────────
class DashboardScene:
    @staticmethod
    def create(builder, product, style):
        W, H = builder.width, builder.height
        scene = Scene(
            name="Dashboard Demo",
            duration=8,
            background=style.bg_light,
            voiceover=f"See {product.get('name', 'ProductX')} in action.",
            transition_in="fade",
            transition_out="fade",
        )
        dash = Elements.dashboard(
            "dash", 200, 150, W - 400, H - 300,
            title=product.get("name", "Dashboard"),
            nav_items=["Dashboard", "Analytics", "Projects", "Team", "Settings"],
            stat_cards=[
                {"label": "Total Revenue", "value": "$48.2k", "color": style.primary},
                {"label": "Active Users", "value": "2,847", "color": style.secondary},
                {"label": "Conversion", "value": "+18%", "color": style.success},
            ],
            chart_bars=[40, 65, 50, 80, 60, 90, 70, 85, 55, 75],
            anim_in="scale", anim_in_start=0.3, anim_in_end=1.5
        )
        scene.elements.append(dash)
        return scene


# ─── Browser Demo Scene ────────────────────────────────────────────────────
class BrowserScene:
    @staticmethod
    def create(builder, product, style):
        W, H = builder.width, builder.height
        scene = Scene(
            name="Browser Demo",
            duration=7,
            background=style.bg_light,
            voiceover=f"Visit {product.get('url', 'https://myapp.com')} to get started in minutes.",
            transition_in="fade",
            transition_out="fade",
        )
        content = [
            Elements.rect("hero_bg", 40, 100, W - 400 - 80, 250,
                         color=style.primary, radius=12,
                         anim_in="fade", anim_in_start=0.5, anim_in_end=1.0),
            Elements.text("hero_title", product.get("name", "MyApp"),
                          40, 140, W - 400 - 80, 60,
                          font_size=36, color=style.text_dark, weight="bold", align="center",
                          anim_in="fade", anim_in_start=0.8, anim_in_end=1.3),
            Elements.text("hero_sub", product.get("tagline", ""),
                          40, 220, W - 400 - 80, 40,
                          font_size=20, color=style.text_dark.with_alpha(0.8), align="center",
                          anim_in="fade", anim_in_start=1.0, anim_in_end=1.5),
        ]
        browser = Elements.browser(
            "browser", 200, 100, W - 400, H - 250,
            url=product.get("url", "https://myapp.com"),
            content=content,
            anim_in="scale", anim_in_start=0.2, anim_in_end=1.0
        )
        scene.elements.append(browser)
        return scene
