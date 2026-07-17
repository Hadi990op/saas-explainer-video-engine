"""
SaaS Explainer Video Templates V2 — Product-category-aware dynamic scenes
Each product gets scenes tailored to its category with realistic UI mockups.
Inspired by top explainer videos (Flike.ai reference style).
"""
from .core import (
    Scene, Element, Elements, Color, Style, Easing,
    ElementType, VideoBuilder, VideoCompiler
)
from .templates import STYLES
import math
import os
import random


class ExplainerVideoV2:
    """
    Next-gen explainer video builder with:
    - Product category detection
    - Realistic UI mockups (inbox, outbox, AI popup, dashboard)
    - Ribbon/flow animations
    - Dynamic scene composition based on product type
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
        self.logo_path = None

    def build_video(self, product, output_path, with_voiceover=True, progress_callback=None):
        self.logo_path = product.get("logo_path")
        category = product.get("category", "generic")
        scenes = self._compose_scenes(product, category)

        for scene in scenes:
            self.builder.add_scene(scene)

        return self.builder.build(output_path, with_voiceover, progress_callback)

    def _compose_scenes(self, product, category):
        """Compose scenes based on product category."""
        # Common scenes: Hook, Solution Intro, CTA
        # Category-specific: middle scenes
        scenes = []

        # 1. Hook — always the problem statement
        scenes.append(self._scene_hook(product))

        # 2. Solution Intro — always introduce the product
        scenes.append(self._scene_solution_intro(product))

        # 3-5. Category-specific demo scenes
        if category == "email_sales":
            scenes.append(self._scene_inbox_demo(product))
            scenes.append(self._scene_ai_popup_demo(product))
            scenes.append(self._scene_outbox_demo(product))
        elif category == "analytics":
            scenes.append(self._scene_dashboard_demo(product))
            scenes.append(self._scene_charts_demo(product))
            scenes.append(self._scene_features_cards(product))
        elif category == "project_management":
            scenes.append(self._scene_kanban_demo(product))
            scenes.append(self._scene_features_cards(product))
        elif category == "payment_fintech":
            scenes.append(self._scene_payment_flow(product))
            scenes.append(self._scene_features_cards(product))
        else:
            scenes.append(self._scene_flow_demo(product))
            scenes.append(self._scene_features_cards(product))

        # 6. Proof
        scenes.append(self._scene_proof(product))

        # 7. CTA
        scenes.append(self._scene_cta(product))

        return scenes

    # ── Scene 1: Hook ──────────────────────────────────────────────────────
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

        # Main problem text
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

        scene.elements.append(Elements.text(
            "hook_sub", "Sound familiar?", 150, self.cy + 130,
            self.W - 300, 60, font_size=30, color=s.primary, align="center",
            anim_in="fade", anim_in_start=4.0, anim_in_end=5.0
        ))

        return scene

    # ── Scene 2: Solution Intro ───────────────────────────────────────────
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
            camera_zoom=1.0,
            camera_zoom_end=1.12,
        )
        scene.particle_config = {
            "count": 35, "color": s.accent.with_alpha(0.4),
            "speed": 0.7, "type": "sparkle", "size": [3, 8], "seed": 25
        }

        # Logo
        if self.logo_path and os.path.exists(self.logo_path):
            logo_w, logo_h = 280, 140
            scene.elements.append(Elements.image(
                "logo_img", self.cx - logo_w/2, self.cy - 200, logo_w, logo_h,
                self.logo_path,
                anim_in="scale", anim_in_start=0.2, anim_in_end=0.9,
                bg_padding=20, bg_radius=16, radius=0
            ))
        else:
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

        scene.elements.append(Elements.text(
            "product_name", name, 150, self.cy - 30, self.W - 300, 100,
            font_size=76, color=s.text_dark, weight="bold", align="center",
            anim_in="slide_up", anim_in_start=0.9, anim_in_end=1.6
        ))

        scene.elements.append(Elements.text(
            "tagline", tagline, 200, self.cy + 80, self.W - 400, 80,
            font_size=34, color=s.text_dark.with_alpha(0.85), align="center",
            anim_in="fade", anim_in_start=1.6, anim_in_end=2.5
        ))

        return scene

    # ── Scene: Inbox Demo (email/sales tools) ─────────────────────────────
    def _scene_inbox_demo(self, product):
        s = self.style
        name = product.get("name", "ProductX")
        features = product.get("features", [])

        scene = Scene(
            name="Inbox Demo",
            duration=10,
            background=Color(0.94, 0.96, 0.99),
            bg_gradient=(Color(0.94, 0.96, 0.99), Color(0.88, 0.92, 0.98), "diagonal"),
            voiceover=f"{name} deep dives into all your conversations, CRM activity, and prospect intentions to craft highly personalized messages.",
            transition_in="fade",
            transition_out="fade",
        )

        # Title
        scene.elements.append(Elements.text(
            "inbox_title", "Deep dive into every conversation", self.cx - 400, 40, 800, 60,
            font_size=36, color=s.text_light, weight="bold", align="center",
            anim_in="slide_down", anim_in_start=0.2, anim_in_end=0.8
        ))

        # Inbox mockup
        inbox_w = 1100
        inbox_h = 680
        inbox_x = (self.W - inbox_w) / 2
        inbox_y = 120

        senders = ["Leslie Alexander", "Theresa Webb", "Slack", "LinkedIn", "Google", "Ronald Jones", "Emily Chen", "Devon Lane"]
        subjects = [
            "Re: Q4 partnership proposal",
            "Following up on our demo call",
            "New message from your channel",
            "You have 3 new connection requests",
            "Security alert: new sign-in",
            "Re: Budget approval needed",
            "Welcome to the platform!",
            "Re: Contract review",
        ]

        emails = [{"sender": senders[i], "subject": subjects[i], "time": f"{10-i}:{30-i*3} PM", "unread": i < 5}
                   for i in range(8)]

        scene.elements.append(Elements.email_inbox(
            "inbox", inbox_x, inbox_y, inbox_w, inbox_h,
            sidebar_width=200,
            nav_items=["Compose", "Inbox", "Starred", "Sent", "Drafts", "Trash"],
            unread_count=34,
            emails=emails,
            anim_in="scale", anim_in_start=0.3, anim_in_end=1.2,
            radius=12
        ))

        return scene

    # ── Scene: AI Popup Demo (email/sales tools) ──────────────────────────
    def _scene_ai_popup_demo(self, product):
        s = self.style
        name = product.get("name", "ProductX")

        scene = Scene(
            name="AI Popup Demo",
            duration=9,
            background=Color(0.92, 0.95, 0.98),
            bg_gradient=(Color(0.92, 0.95, 0.98), Color(0.85, 0.90, 0.96), "diagonal"),
            voiceover=f"Like a wizard, {name} automatically detects which emails need the most attention and suggests a ready-to-use message. One click, and boom.",
            transition_in="fade",
            transition_out="fade",
        )

        # Title
        scene.elements.append(Elements.text(
            "ai_title", "AI suggests the perfect reply", self.cx - 400, 40, 800, 60,
            font_size=36, color=s.text_light, weight="bold", align="center",
            anim_in="slide_down", anim_in_start=0.2, anim_in_end=0.8
        ))

        # Faded inbox background
        scene.elements.append(Elements.rect(
            "bg_inbox", 200, 120, self.W - 400, 700,
            color=Color(1, 1, 1, 0.4), radius=12,
            anim_in="fade", anim_in_start=0.3, anim_in_end=0.8,
            shadow=False
        ))

        # Faded email rows
        for i in range(5):
            scene.elements.append(Elements.rect(
                f"bg_row_{i}", 230, 150 + i * 60, self.W - 460, 48,
                color=Color(0.95, 0.96, 0.98, 0.5), radius=6,
                anim_in="fade", anim_in_start=0.4 + i * 0.05, anim_in_end=0.6 + i * 0.05,
                shadow=False
            ))

        # AI Popup
        popup_w = 700
        popup_h = 400
        popup_x = (self.W - popup_w) / 2
        popup_y = 250

        message = product.get("ai_message", f"Hi there — I noticed your team is scaling fast. With {name}, you can automate the busywork and focus on what matters. Want to see how it works? Let's find 15 minutes this week.")

        scene.elements.append(Elements.ai_popup(
            "ai_popup", popup_x, popup_y, popup_w, popup_h,
            recipient="prospect@company.com",
            message=message,
            signature=f"— sent via {name}",
            buttons=["Insert", "Edit", "Dismiss"],
            ai_badge="AI Draft",
            anim_in="slide_up", anim_in_start=1.0, anim_in_end=1.8,
            radius=16
        ))

        return scene

    # ── Scene: Outbox Demo (email/sales tools) ────────────────────────────
    def _scene_outbox_demo(self, product):
        s = self.style
        name = product.get("name", "ProductX")

        scene = Scene(
            name="Outbox Demo",
            duration=10,
            background=Color(0.94, 0.96, 0.99),
            bg_gradient=(Color(0.94, 0.96, 0.99), Color(0.88, 0.92, 0.98), "diagonal"),
            voiceover=f"And the best part — {name}'s AI curated outbox composes targeted follow-ups and replies, ready for dispatch.",
            transition_in="fade",
            transition_out="fade",
        )

        # Title
        scene.elements.append(Elements.text(
            "outbox_title", "Follow-ups ready to send", self.cx - 400, 40, 800, 60,
            font_size=36, color=s.text_light, weight="bold", align="center",
            anim_in="slide_down", anim_in_start=0.2, anim_in_end=0.8
        ))

        # Outbox dashboard
        dash_w = 1200
        dash_h = 700
        dash_x = (self.W - dash_w) / 2
        dash_y = 120

        names = ["Ashley Phillips", "James Cohen", "Paige Richards", "Lori White", "Cynthia Walsh", "Michael Jones"]
        items = []
        for i, n in enumerate(names):
            items.append({
                "name": n,
                "subject": f"Re: Proposal for {n.split()[-1]} Corp",
                "preview": f"Hi {n.split()[0]}, following up on our last conversation...",
                "time": f"{5+i}:{30-i*3} PM"
            })

        scene.elements.append(Elements.outbox(
            "outbox", dash_x, dash_y, dash_w, dash_h,
            logo=name,
            sidebar_width=220,
            nav_items=["New Outbound", "Reply Outbox", "Follow-up Outbox", "Sent", "Analytics", "Integrations"],
            active_nav=2,
            header="Follow-Ups ready to send",
            items=items,
            anim_in="scale", anim_in_start=0.3, anim_in_end=1.2,
            radius=12
        ))

        return scene

    # ── Scene: Dashboard Demo (analytics tools) ──────────────────────────
    def _scene_dashboard_demo(self, product):
        s = self.style
        name = product.get("name", "ProductX")

        scene = Scene(
            name="Dashboard Demo",
            duration=9,
            background=Color(0.96, 0.97, 0.99),
            voiceover=f"See all your key metrics in one beautiful dashboard.",
            transition_in="fade",
            transition_out="fade",
        )

        scene.elements.append(Elements.text(
            "dash_title", "Everything at a glance", self.cx - 400, 40, 800, 60,
            font_size=36, color=s.text_light, weight="bold", align="center",
            anim_in="slide_down", anim_in_start=0.2, anim_in_end=0.8
        ))

        scene.elements.append(Elements.dashboard(
            "dashboard", 200, 120, self.W - 400, 700,
            title=name,
            nav_items=["Dashboard", "Analytics", "Reports", "Team", "Settings"],
            stat_cards=[
                {"label": "Total Revenue", "value": "$48.2k", "color": s.primary},
                {"label": "Active Users", "value": "2,847", "color": s.secondary},
                {"label": "Conversion", "value": "+18%", "color": s.success},
            ],
            chart_bars=[40, 65, 50, 80, 60, 90, 70, 85, 55, 75],
            anim_in="scale", anim_in_start=0.3, anim_in_end=1.2
        ))

        return scene

    # ── Scene: Charts Demo (analytics tools) ─────────────────────────────
    def _scene_charts_demo(self, product):
        s = self.style
        scene = Scene(
            name="Charts Demo",
            duration=8,
            background=Color(0.96, 0.97, 0.99),
            voiceover="Track trends, spot anomalies, and make data-driven decisions.",
            transition_in="fade",
            transition_out="fade",
        )

        scene.elements.append(Elements.text(
            "chart_title", "Beautiful insights, instantly", self.cx - 400, 40, 800, 60,
            font_size=36, color=s.text_light, weight="bold", align="center",
            anim_in="slide_down", anim_in_start=0.2, anim_in_end=0.8
        ))

        # Bar chart
        scene.elements.append(Elements.rect(
            "chart_bg", 200, 120, 700, 700,
            color=Color(1, 1, 1), radius=12,
            anim_in="scale", anim_in_start=0.3, anim_in_end=0.8,
            shadow=True
        ))
        scene.elements.append(Elements.chart_bar(
            "bar_chart", 240, 160, 620, 620,
            bars=[45, 68, 52, 85, 62, 90, 75, 88, 58, 78],
            labels=["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct"],
            bar_color=s.primary,
            anim_in="scale", anim_in_start=0.8, anim_in_end=1.5
        ))

        # Line chart
        scene.elements.append(Elements.rect(
            "chart_bg2", 940, 120, 780, 340,
            color=Color(1, 1, 1), radius=12,
            anim_in="scale", anim_in_start=0.5, anim_in_end=1.0,
            shadow=True
        ))
        scene.elements.append(Elements.chart_line(
            "line_chart", 970, 150, 720, 280,
            points=[(0, 0.3), (0.15, 0.5), (0.3, 0.35), (0.45, 0.65), (0.6, 0.5), (0.75, 0.8), (0.9, 0.7), (1, 0.95)],
            line_color=s.secondary,
            anim_in="scale", anim_in_start=1.2, anim_in_end=2.0
        ))

        # Stats below
        scene.elements.append(Elements.rect(
            "stat_bg", 940, 480, 780, 340,
            color=Color(1, 1, 1), radius=12,
            anim_in="scale", anim_in_start=0.7, anim_in_end=1.2,
            shadow=True
        ))
        scene.elements.append(Elements.text(
            "stat_label", "Revenue Growth", 970, 520, 300, 40,
            font_size=18, color=s.text_muted, align="left",
            anim_in="fade", anim_in_start=1.5, anim_in_end=2.0
        ))
        scene.elements.append(Elements.text(
            "stat_val", "+128%", 970, 560, 300, 80,
            font_size=64, color=s.success, weight="bold", align="left",
            anim_in="scale", anim_in_start=2.0, anim_in_end=2.5
        ))

        return scene

    # ── Scene: Flow Demo (generic/integration products) ──────────────────
    def _scene_flow_demo(self, product):
        s = self.style
        name = product.get("name", "ProductX")

        scene = Scene(
            name="Flow Demo",
            duration=8,
            background=Color(0.93, 0.95, 0.99),
            bg_gradient=(Color(0.93, 0.95, 0.99), Color(0.86, 0.91, 0.97), "diagonal"),
            voiceover=f"{name} connects everything together seamlessly.",
            transition_in="fade",
            transition_out="fade",
        )

        scene.elements.append(Elements.text(
            "flow_title", "How it works", self.cx - 400, 50, 800, 60,
            font_size=40, color=s.text_light, weight="bold", align="center",
            anim_in="slide_down", anim_in_start=0.2, anim_in_end=0.8
        ))

        # Flow lines animation
        scene.elements.append(Elements.flow_lines(
            "flow", 200, 150, self.W - 400, 600,
            lines=7,
            color=s.primary,
            source_x=0.1,
            source_y=0.5,
            dashed=True,
            anim_in="fade", anim_in_start=0.5, anim_in_end=2.0,
        ))

        # Step labels
        steps = product.get("features", [])[:3]
        if not steps:
            steps = [
                {"title": "Connect", "description": "Link your tools"},
                {"title": "Automate", "description": "Set up workflows"},
                {"title": "Scale", "description": "Grow with confidence"},
            ]

        for i, step in enumerate(steps):
            x_pos = 500 + i * 450
            scene.elements.append(Elements.circle(
                f"step_bg_{i}", x_pos, 400, 50,
                color=s.primary.with_alpha(0.15),
                anim_in="scale", anim_in_start=1.0 + i * 0.4, anim_in_end=1.5 + i * 0.4
            ))
            scene.elements.append(Elements.text(
                f"step_num_{i}", str(i+1), x_pos - 15, 385, 30, 30,
                font_size=24, color=s.primary, weight="bold", align="center",
                anim_in="fade", anim_in_start=1.2 + i * 0.4, anim_in_end=1.7 + i * 0.4
            ))
            scene.elements.append(Elements.text(
                f"step_title_{i}", step.get("title", f"Step {i+1}"), x_pos - 100, 470, 200, 40,
                font_size=22, color=s.text_light, weight="bold", align="center",
                anim_in="slide_up", anim_in_start=1.5 + i * 0.4, anim_in_end=2.0 + i * 0.4
            ))

        return scene

    # ── Scene: Kanban Demo (project management) ──────────────────────────
    def _scene_kanban_demo(self, product):
        s = self.style
        name = product.get("name", "ProductX")

        scene = Scene(
            name="Kanban Demo",
            duration=9,
            background=Color(0.96, 0.97, 0.99),
            voiceover=f"Visualize your work and keep everything moving forward.",
            transition_in="fade",
            transition_out="fade",
        )

        scene.elements.append(Elements.text(
            "kanban_title", "Visual project management", self.cx - 400, 40, 800, 60,
            font_size=36, color=s.text_light, weight="bold", align="center",
            anim_in="slide_down", anim_in_start=0.2, anim_in_end=0.8
        ))

        columns = [
            {"title": "To Do", "cards": ["Design homepage", "Write blog post", "Review metrics"], "color": s.text_muted},
            {"title": "In Progress", "cards": ["Build API", "User testing"], "color": s.primary},
            {"title": "Done", "cards": ["Logo design", "Launch plan", "Team onboarding"], "color": s.success},
        ]

        col_w = 340
        col_gap = 40
        total_w = col_w * 3 + col_gap * 2
        start_x = (self.W - total_w) / 2
        col_y = 130
        col_h = 700

        for i, col in enumerate(columns):
            cx = start_x + i * (col_w + col_gap)

            # Column background
            scene.elements.append(Elements.rect(
                f"col_bg_{i}", cx, col_y, col_w, col_h,
                color=Color(0.93, 0.95, 0.98), radius=10,
                anim_in="slide_up", anim_in_start=0.3 + i * 0.2, anim_in_end=0.8 + i * 0.2,
                shadow=False
            ))

            # Column header
            scene.elements.append(Elements.text(
                f"col_title_{i}", col["title"], cx + 20, col_y + 25, col_w - 40, 30,
                font_size=18, color=col["color"], weight="bold", align="left",
                anim_in="fade", anim_in_start=0.5 + i * 0.2, anim_in_end=0.9 + i * 0.2
            ))

            # Cards
            for j, card_text in enumerate(col["cards"]):
                card_y = col_y + 70 + j * 90
                scene.elements.append(Elements.rect(
                    f"card_{i}_{j}", cx + 15, card_y, col_w - 30, 75,
                    color=Color(1, 1, 1), radius=8,
                    anim_in="slide_left", anim_in_start=0.7 + i * 0.2 + j * 0.15,
                    anim_in_end=1.0 + i * 0.2 + j * 0.15,
                    shadow=True
                ))
                scene.elements.append(Elements.text(
                    f"card_text_{i}_{j}", card_text, cx + 30, card_y + 15, col_w - 60, 50,
                    font_size=15, color=s.text_light, align="left",
                    anim_in="fade", anim_in_start=0.9 + i * 0.2 + j * 0.15,
                    anim_in_end=1.2 + i * 0.2 + j * 0.15
                ))

        return scene

    # ── Scene: Payment Flow (fintech) ────────────────────────────────────
    def _scene_payment_flow(self, product):
        s = self.style
        name = product.get("name", "ProductX")

        scene = Scene(
            name="Payment Flow",
            duration=9,
            background=Color(0.96, 0.97, 0.99),
            voiceover=f"Accept payments globally with a single integration.",
            transition_in="fade",
            transition_out="fade",
        )

        scene.elements.append(Elements.text(
            "pay_title", "Global payments, one integration", self.cx - 400, 40, 800, 60,
            font_size=36, color=s.text_light, weight="bold", align="center",
            anim_in="slide_down", anim_in_start=0.2, anim_in_end=0.8
        ))

        # Flow: Customer → Product → Bank
        flow_y = 400
        box_w = 250
        box_h = 120
        gap = 100
        total = box_w * 3 + gap * 2
        sx = (self.W - total) / 2

        boxes = [
            {"label": "Customer", "icon": "user", "color": s.primary},
            {"label": name, "icon": "check", "color": s.secondary},
            {"label": "Bank", "icon": "check", "color": s.success},
        ]

        for i, box in enumerate(boxes):
            bx = sx + i * (box_w + gap)
            # Box
            scene.elements.append(Elements.rect(
                f"pay_box_{i}", bx, flow_y - box_h/2, box_w, box_h,
                color=Color(1, 1, 1), radius=12,
                anim_in="scale", anim_in_start=0.5 + i * 0.5, anim_in_end=1.0 + i * 0.5,
                shadow=True
            ))
            # Icon
            scene.elements.append(Elements.circle(
                f"pay_icon_bg_{i}", bx + box_w/2, flow_y - 10, 30,
                color=box["color"].with_alpha(0.15),
                anim_in="scale", anim_in_start=0.7 + i * 0.5, anim_in_end=1.2 + i * 0.5
            ))
            scene.elements.append(Elements.icon(
                f"pay_icon_{i}", bx + box_w/2 - 20, flow_y - 30, 40, 40,
                icon_type=box["icon"], color=box["color"],
                anim_in="scale", anim_in_start=0.9 + i * 0.5, anim_in_end=1.4 + i * 0.5
            ))
            # Label
            scene.elements.append(Elements.text(
                f"pay_label_{i}", box["label"], bx, flow_y + 25, box_w, 30,
                font_size=20, color=s.text_light, weight="bold", align="center",
                anim_in="fade", anim_in_start=1.1 + i * 0.5, anim_in_end=1.6 + i * 0.5
            ))

            # Arrow
            if i < 2:
                ax = bx + box_w + 10
                ay = flow_y
                scene.elements.append(Elements.line(
                    f"pay_arrow_{i}", ax, ay, ax + gap - 20, ay,
                    color=s.text_muted, width=3,
                    anim_in="fade", anim_in_start=1.3 + i * 0.5, anim_in_end=1.8 + i * 0.5
                ))

        return scene

    # ── Scene: Feature Cards (generic fallback) ──────────────────────────
    def _scene_features_cards(self, product):
        s = self.style
        features = product.get("features", [])[:3]

        feature_vo = ". ".join([f"{f.get('title', '')}. {f.get('description', '')}" for f in features])

        scene = Scene(
            name="Features",
            duration=12,
            background=s.bg_light,
            voiceover=feature_vo if feature_vo else "Here is how it works.",
            transition_in="fade",
            transition_out="fade",
        )

        scene.elements.append(Elements.text(
            "features_title", "How it works", self.cx - 400, 60, 800, 70,
            font_size=42, color=s.text_light, weight="bold", align="center",
            anim_in="slide_down", anim_in_start=0.2, anim_in_end=0.8
        ))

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

                scene.elements.append(Elements.rect(
                    f"feat_card_{i}", x, card_y, card_w, card_h,
                    color=Color(1, 1, 1), radius=s.corner_radius,
                    anim_in="slide_up", anim_in_start=0.5 + i * 0.5, anim_in_end=1.2 + i * 0.5,
                    shadow=True
                ))
                scene.elements.append(Elements.rect(
                    f"feat_top_{i}", x, card_y, card_w, 6,
                    color=colors[i], radius=0,
                    anim_in="slide_right", anim_in_start=0.7 + i * 0.5, anim_in_end=1.0 + i * 0.5,
                    shadow=False
                ))
                scene.elements.append(Elements.circle(
                    f"feat_icon_bg_{i}", x + card_w / 2, card_y + 130, 50,
                    color=colors[i].with_alpha(0.12),
                    anim_in="scale", anim_in_start=0.8 + i * 0.5, anim_in_end=1.3 + i * 0.5
                ))
                scene.elements.append(Elements.icon(
                    f"feat_icon_{i}", x + card_w / 2 - 30, card_y + 100, 60, 60,
                    icon_type=feat.get("icon", "check"), color=colors[i],
                    anim_in="scale", anim_in_start=1.0 + i * 0.5, anim_in_end=1.5 + i * 0.5
                ))
                scene.elements.append(Elements.text(
                    f"feat_title_{i}", feat.get("title", f"Feature {i+1}"),
                    x + 20, card_y + 210, card_w - 40, 60,
                    font_size=30, color=s.text_light, weight="bold", align="center",
                    anim_in="fade", anim_in_start=1.2 + i * 0.5, anim_in_end=1.8 + i * 0.5
                ))
                scene.elements.append(Elements.text(
                    f"feat_desc_{i}", feat.get("description", ""),
                    x + 30, card_y + 290, card_w - 60, 160,
                    font_size=22, color=s.text_muted, align="center",
                    anim_in="fade", anim_in_start=1.5 + i * 0.5, anim_in_end=2.2 + i * 0.5
                ))

        return scene

    # ── Scene: Proof ─────────────────────────────────────────────────────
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

        star_y = 180
        star_gap = 55
        star_start = self.cx - 2 * star_gap
        for i in range(5):
            scene.elements.append(Elements.icon(
                f"star_{i}", star_start + i * star_gap, star_y, 45, 45,
                icon_type="star", color=s.accent,
                anim_in="pop", anim_in_start=0.2 + i * 0.12, anim_in_end=0.5 + i * 0.12
            ))

        scene.elements.append(Elements.text(
            "proof_text", proof, 150, 290, self.W - 300, 180,
            font_size=46, color=s.text_dark, weight="bold", align="center",
            anim_in="fade", anim_in_start=1.2, anim_in_end=2.2
        ))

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
            scene.elements.append(Elements.rect(
                f"stat_card_{i}", x, stat_y, stat_w, 130,
                color=Color(1, 1, 1, 0.08), radius=s.corner_radius,
                anim_in="scale", anim_in_start=2.0 + i * 0.3, anim_in_end=2.6 + i * 0.3,
                shadow=False
            ))
            scene.elements.append(Elements.text(
                f"stat_val_{i}", stat["value"], x, stat_y + 20, stat_w, 60,
                font_size=52, color=s.primary, weight="bold", align="center",
                anim_in="scale", anim_in_start=2.1 + i * 0.3, anim_in_end=2.7 + i * 0.3
            ))
            scene.elements.append(Elements.text(
                f"stat_label_{i}", stat["label"], x, stat_y + 85, stat_w, 35,
                font_size=22, color=s.text_muted, align="center",
                anim_in="fade", anim_in_start=2.4 + i * 0.3, anim_in_end=3.0 + i * 0.3
            ))

        return scene

    # ── Scene: CTA ───────────────────────────────────────────────────────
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
            camera_zoom=1.1,
            camera_zoom_end=1.0,
            particle_config={
                "count": 40, "color": Color(1, 1, 1, 0.25),
                "speed": 0.9, "type": "dot", "size": [2, 7], "seed": 99
            }
        )

        scene.elements.append(Elements.text(
            "cta_name", name, 150, 180, self.W - 300, 80,
            font_size=56, color=s.text_dark, weight="bold", align="center",
            anim_in="slide_down", anim_in_start=0.2, anim_in_end=0.8
        ))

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
        scene.elements.append(Elements.text(
            "cta_btn_text", cta, btn_x, btn_y, btn_w, btn_h,
            font_size=30, color=s.primary, weight="bold", align="center",
            anim_in="fade", anim_in_start=1.2, anim_in_end=1.8
        ))
        scene.elements.append(Elements.text(
            "cta_url", url, 150, 480, self.W - 300, 50,
            font_size=28, color=s.text_dark.with_alpha(0.8), align="center",
            anim_in="fade", anim_in_start=1.8, anim_in_end=2.5
        ))

        return scene
