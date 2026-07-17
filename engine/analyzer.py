"""
Auto-Analyzer — Convert crawled site data into a complete video config.
Takes raw crawl results and produces a polished, ready-to-render config.
"""
from .core import Color, Style
from .crawler import crawl_site
import os


class AutoAnalyzer:
    """Analyze crawled site data and generate video configuration."""

    def __init__(self, crawl_data):
        self.data = crawl_data
        self.config = {}

    def analyze(self):
        """Generate complete video config from crawl data."""
        self.config = {
            "name": self._clean_name(),
            "tagline": self._clean_tagline(),
            "pain_points": self._finalize_pain_points(),
            "features": self._finalize_features(),
            "proof": self._finalize_proof(),
            "cta": self._finalize_cta(),
            "url": self.data.get("url", ""),
            "stats": self.data.get("stats", []),
            "style": "custom",  # Use custom style from site colors
            "custom_style": self._build_custom_style(),
            "logo_path": os.path.abspath(self.data.get("logo_path")) if self.data.get("logo_path") else None,
            "category": self._detect_category(),
        }
        return self.config

    def _detect_category(self):
        """Detect product category from crawled content for scene selection."""
        text = " ".join([
            self.data.get("tagline", ""),
            self.data.get("product_name", ""),
            " ".join(f.get("title", "") + " " + f.get("description", "") for f in self.data.get("features", [])),
        ]).lower()

        categories = {
            "email_sales": ["email", "outbound", "sales", "outreach", "crm", "prospect", "follow-up", "followup", "cold call", "lead generation", "salesloft", "outreach"],
            "analytics": ["analytics", "dashboard", "metric", "report", "data visualization", "business intelligence", "kpi", "insight", "chart"],
            "project_management": ["project", "task", "kanban", "board", "todo", "workflow", "team collaboration", "jira", "asana", "trello"],
            "payment_fintech": ["payment", "billing", "invoice", "subscription", "fintech", "banking", "transaction", "stripe", "checkout", "pay"],
            "marketing": ["marketing", "campaign", "social media", "content", "seo", "advertising", "email marketing", "newsletter"],
        }

        scores = {}
        for cat, keywords in categories.items():
            scores[cat] = sum(1 for kw in keywords if kw in text)

        best = max(scores, key=scores.get)
        if scores[best] > 0:
            return best
        return "generic"

    def _clean_name(self):
        name = self.data.get("product_name", "").strip()
        # Remove common suffixes
        for suffix in [" - Home", " | Home", " Homepage"]:
            name = name.replace(suffix, "")
        return name or "Product"

    def _clean_tagline(self):
        tagline = self.data.get("tagline", "").strip()
        # Keep it concise
        if len(tagline) > 100:
            # Take first sentence
            for sep in [". ", "! ", "? "]:
                if sep in tagline:
                    tagline = tagline.split(sep)[0]
            if len(tagline) > 100:
                tagline = tagline[:97] + "..."
        return tagline or "The modern way to get things done"

    def _finalize_pain_points(self):
        pains = self.data.get("pain_points", [])
        # Clean and ensure 3 items
        cleaned = []
        for p in pains:
            p = p.strip().rstrip(".")
            if p and len(p) > 10 and len(p) < 120:
                cleaned.append(p)

        # If not enough from site, generate product-specific ones from features
        if len(cleaned) < 3:
            name = self.data.get("product_name", "this product")
            tagline = self.data.get("tagline", "")
            # Generate contextual pain points based on what the product does
            contextual = self._infer_pain_points(name, tagline, self.data.get("features", []))
            for d in contextual:
                if len(cleaned) < 3:
                    cleaned.append(d)

        return cleaned[:3]

    def _infer_pain_points(self, name, tagline, features):
        """Infer product-specific pain points from tagline and features."""
        text = (tagline + " " + " ".join(f.get("title","") + " " + f.get("description","") for f in features)).lower()
        pains = []

        if any(w in text for w in ["payment", "billing", "invoice", "subscription", "charge"]):
            pains = [
                "Payment systems that don't scale with your business",
                "Hours lost managing billing across disconnected tools",
                "Revenue leaks from failed transactions and manual reconciliation",
            ]
        elif any(w in text for w in ["data", "analytics", "dashboard", "report", "metric"]):
            pains = [
                "Drowning in data with no clear insights",
                "Reports that take hours to build manually",
                "Decisions made on gut feeling, not real numbers",
            ]
        elif any(w in text for w in ["team", "collaboration", "project", "task", "workflow"]):
            pains = [
                "Teams stuck in endless email threads and status meetings",
                "Projects that slip through the cracks with no clear ownership",
                "Work scattered across a dozen different tools",
            ]
        elif any(w in text for w in ["marketing", "campaign", "content", "social", "email"]):
            pains = [
                "Marketing campaigns that fail to reach the right audience",
                "Content creation eating up all your team's time",
                "No way to measure what's actually working",
            ]
        elif any(w in text for w in ["developer", "code", "api", "deploy", "build", "infrastructure"]):
            pains = [
                "Deployment pipelines that break at the worst times",
                "Infrastructure that takes a team to maintain",
                "Slow release cycles holding back your product",
            ]
        else:
            pains = [
                f"Without {name}, workflows are slow and inefficient",
                "Too many manual steps eating up your team's time",
                "Existing tools don't grow with your business",
            ]
        return pains

    def _finalize_features(self):
        features = self.data.get("features", [])
        cleaned = []

        for f in features:
            title = f.get("title", "").strip()
            desc = f.get("description", "").strip()
            icon = f.get("icon", "check")

            if not title:
                continue

            # Truncate description
            if len(desc) > 100:
                desc = desc[:97] + "..."

            cleaned.append({
                "title": title,
                "description": desc or "Built to make your work easier.",
                "icon": icon,
            })

        # Ensure 3 features
        defaults = [
            {"title": "Easy to Use", "description": "Get started in minutes, no training needed.", "icon": "check"},
            {"title": "Powerful Automation", "description": "Automate repetitive tasks and save hours.", "icon": "bolt"},
            {"title": "Secure & Reliable", "description": "Enterprise-grade security with 99.9% uptime.", "icon": "shield"},
        ]
        for d in defaults:
            if len(cleaned) < 3:
                cleaned.append(d)

        return cleaned[:4]

    def _finalize_proof(self):
        proof = self.data.get("proof", "").strip()
        if not proof:
            proof = "Trusted by teams worldwide"
        if len(proof) > 100:
            proof = proof[:97] + "..."
        return proof

    def _finalize_cta(self):
        cta = self.data.get("cta", "").strip()
        if not cta:
            cta = "Start your free trial today"
        if len(cta) > 50:
            cta = cta[:47] + "..."
        return cta

    def _build_custom_style(self):
        """Build a custom Style from the site's brand colors."""
        colors = self.data.get("colors", {})

        primary = Color.hex(colors.get("primary", "#2563EB"))
        secondary = Color.hex(colors.get("secondary", "#7C3AED"))
        accent = Color.hex(colors.get("accent", "#F59E0B"))

        # Generate derived colors
        bg_dark = self._darken(primary, 0.15)
        bg_light = Color.hex("#F8FAFC")

        # Text colors
        text_light = self._darken(primary, 0.25)
        text_dark = Color(0.95, 0.95, 0.97)
        text_muted = self._lighten(primary, 0.4)

        fonts = self.data.get("fonts", [])
        font_heading = "DejaVu Sans"
        font_body = "DejaVu Sans"

        # Try to use extracted fonts if they map to installed fonts
        installed_fonts = {"DejaVu Sans", "DejaVu Sans Mono", "DejaVu Serif",
                          "Liberation Sans", "Liberation Serif", "Liberation Mono"}
        for f in fonts:
            if "inter" in f.lower() or "sans" in f.lower():
                font_heading = "DejaVu Sans"
                font_body = "DejaVu Sans"
                break
            elif "serif" in f.lower():
                font_heading = "DejaVu Serif"
                font_body = "DejaVu Serif"
                break

        return Style(
            name="custom_site",
            primary=primary,
            secondary=secondary,
            accent=accent,
            bg_light=bg_light,
            bg_dark=bg_dark,
            text_light=text_light,
            text_dark=text_dark,
            text_muted=text_muted,
            success=Color.hex("#10B981"),
            danger=Color.hex("#EF4444"),
            font_heading=font_heading,
            font_body=font_body,
            font_mono="DejaVu Sans Mono",
            corner_radius=12,
            shadow_blur=20,
        )

    def _darken(self, color, factor=0.15):
        """Darken a color towards black."""
        r = color.r * factor
        g = color.g * factor
        b = color.b * factor
        return Color(r, g, b)

    def _lighten(self, color, factor=0.4):
        """Lighten a color towards white."""
        r = color.r + (1 - color.r) * factor
        g = color.g + (1 - color.g) * factor
        b = color.b + (1 - color.b) * factor
        return Color(r, g, b)


def analyze_site(url, workspace_dir=None):
    """Crawl a site and return a ready-to-use video config."""
    crawl_data = crawl_site(url, workspace_dir)
    analyzer = AutoAnalyzer(crawl_data)
    config = analyzer.analyze()

    # Save crawl data for reference
    if workspace_dir:
        import json
        os.makedirs(workspace_dir, exist_ok=True)
        with open(os.path.join(workspace_dir, "crawl_data.json"), "w") as f:
            json.dump(crawl_data, f, indent=2, default=str)
        with open(os.path.join(workspace_dir, "video_config.json"), "w") as f:
            json.dump(config, f, indent=2, default=str)

    return config
