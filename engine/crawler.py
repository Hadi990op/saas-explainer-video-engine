"""
Site Crawler — Automatically extract brand identity & content from any SaaS website.
Extracts: logo, brand colors, fonts, product name, tagline, features, pain points, pricing, screenshots.
"""
import re
import os
import json
import requests
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
from PIL import Image
from io import BytesIO
from collections import Counter


class SiteCrawler:
    def __init__(self, url, workspace_dir=None):
        self.url = url
        self.parsed = urlparse(url)
        self.domain = self.parsed.netloc
        self.base_url = f"{self.parsed.scheme}://{self.domain}"
        self.workspace = workspace_dir or os.path.join(os.path.dirname(__file__), "..", "output")
        self.assets_dir = os.path.join(self.workspace, "site_assets")
        os.makedirs(self.assets_dir, exist_ok=True)

        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }

        self.html = None
        self.soup = None
        self.extracted = {}

    def crawl(self):
        """Main method — crawl site and extract everything."""
        result = {
            "url": self.url,
            "domain": self.domain,
            "product_name": "",
            "tagline": "",
            "description": "",
            "features": [],
            "pain_points": [],
            "proof": "",
            "cta": "",
            "colors": {},
            "fonts": [],
            "logo_path": None,
            "screenshot_refs": [],
            "stats": [],
            "pricing": {},
            "nav_links": [],
        }

        # Fetch homepage
        try:
            resp = requests.get(self.url, headers=self.headers, timeout=15, verify=True)
            resp.raise_for_status()
            self.html = resp.text
            self.soup = BeautifulSoup(self.html, "lxml")
        except Exception as e:
            print(f"[Crawler] Error fetching {self.url}: {e}")
            return result

        # Extract everything
        result["product_name"] = self._extract_name()
        result["tagline"] = self._extract_tagline()
        result["description"] = self._extract_description()
        result["features"] = self._extract_features()
        result["pain_points"] = self._extract_pain_points()
        result["colors"] = self._extract_colors()
        result["fonts"] = self._extract_fonts()
        result["logo_path"] = self._extract_logo()
        result["cta"] = self._extract_cta()
        result["proof"] = self._extract_proof()
        result["stats"] = self._extract_stats()
        result["pricing"] = self._extract_pricing()
        result["nav_links"] = self._extract_nav()

        # Try crawling subpages for more features
        self._crawl_subpages(result)

        # === Playwright enhancement: accurate colors, screenshots, real feature cards ===
        try:
            self._enhance_with_playwright(result)
        except Exception as e:
            print(f"[Crawler] Playwright enhancement skipped: {e}")

        return result

    def _enhance_with_playwright(self, result):
        """Use headless browser for accurate colors, real screenshots, and DOM-based feature extraction."""
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            return

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 1280, "height": 800}, device_scale_factor=2)
            try:
                page.goto(self.url, timeout=30000, wait_until="domcontentloaded")
            except Exception:
                browser.close()
                return
            page.wait_for_timeout(2500)

            # --- 1. Accurate brand colors via computed styles ---
            # Priority: CTA buttons first, then links, then headings
            computed = page.evaluate("""() => {
                const cols = {};
                // Priority 1: Buttons & CTAs (background-color = brand color)
                document.querySelectorAll('button, a[class*=btn], a[class*=cta], a[class*=primary], [class*=button], [class*=Button]').forEach(el => {
                    const s = window.getComputedStyle(el);
                    const bg = s['background-color'];
                    if (bg && bg !== 'rgba(0, 0, 0, 0)' && bg !== 'transparent') {
                        cols[bg] = (cols[bg]||0) + 3;  // weight buttons higher
                    }
                });
                // Priority 2: Links (color = brand color)
                document.querySelectorAll('a').forEach(el => {
                    const s = window.getComputedStyle(el);
                    const c = s['color'];
                    if (c && c !== 'rgb(0, 0, 0)' && c !== 'rgb(255, 255, 255)') {
                        cols[c] = (cols[c]||0) + 2;
                    }
                });
                // Priority 3: Headings & hero text
                document.querySelectorAll('h1, h2, [class*=hero], [class*=title], [class*=accent]').forEach(el => {
                    const s = window.getComputedStyle(el);
                    ['background-color','color'].forEach(p => {
                        const v = s[p];
                        if (v && v !== 'rgba(0, 0, 0, 0)' && v !== 'transparent' && v !== 'rgb(255, 255, 255)') {
                            cols[v] = (cols[v]||0) + 1;
                        }
                    });
                });
                return Object.entries(cols).sort((a,b)=>b[1]-a[1]).slice(0,15).map(e=>e[0]);
            }""")

            def rgb_to_hex(rgb_str):
                m = re.match(r'rgba?\((\d+),\s*(\d+),\s*(\d+)', rgb_str)
                if m:
                    return f"#{int(m.group(1)):02x}{int(m.group(2)):02x}{int(m.group(3)):02x}".lower()
                return None

            def color_saturation(h):
                if not h or len(h) != 7: return 0
                r, g, b = int(h[1:3],16), int(h[3:5],16), int(h[5:7],16)
                mx, mn = max(r,g,b), min(r,g,b)
                return (mx - mn) / 255.0

            def is_brand_color(h):
                if not h or len(h) != 7: return False
                return color_saturation(h) > 0.12  # skip grays/blacks/whites

            brand_hexes = [rgb_to_hex(c) for c in computed if rgb_to_hex(c)]
            # Sort by saturation (most vivid first) - brand colors are saturated
            brand_colors_all = [h for h in brand_hexes if is_brand_color(h)]
            # Deduplicate preserving order
            seen_c = set(); brand_colors = []
            for h in brand_colors_all:
                if h not in seen_c:
                    seen_c.add(h); brand_colors.append(h)
                if len(brand_colors) >= 4: break

            if brand_colors:
                result["colors"]["primary"] = brand_colors[0]
                if len(brand_colors) > 1:
                    result["colors"]["secondary"] = brand_colors[1]
                if len(brand_colors) > 2:
                    result["colors"]["accent"] = brand_colors[2]
                result["colors"]["_source"] = "playwright-computed"

            # --- 2. Real feature cards from DOM ---
            feature_cards = page.evaluate("""() => {
                const cards = [];
                const seen = new Set();
                // Strategy 1: sections with heading + description paragraph
                document.querySelectorAll('section, [class*=product], [class*=feature], [class*=solution]').forEach(sec => {
                    if (cards.length >= 5) return;
                    const h = sec.querySelector('h2, h3');
                    const d = sec.querySelector('p');
                    if (h && d) {
                        const title = (h.innerText||'').trim().slice(0,80);
                        const desc = (d.innerText||'').trim().slice(0,200);
                        // Filter out nav items, generic CTAs
                        if (title.length > 8 && title.length < 80 && desc.length > 15 && !seen.has(title)
                            && !title.match(/^(Sign|View|Get|Contact|Learn|Read|What)/i)
                            && !desc.match(/^(See the|Learn more)/i)) {
                            seen.add(title);
                            cards.push({title, description: desc});
                        }
                    }
                });
                // Strategy 2: fallback to card-like elements
                if (cards.length < 3) {
                    document.querySelectorAll('[class*=card], [class*=Card], [class*=benefit]').forEach(el => {
                        if (cards.length >= 5) return;
                        const h = el.querySelector('h2,h3,h4,strong');
                        const d = el.querySelector('p');
                        if (h && d) {
                            const title = (h.innerText||'').trim().slice(0,80);
                            const desc = (d.innerText||'').trim().slice(0,200);
                            if (title.length > 8 && title.length < 80 && desc.length > 15 && !seen.has(title)) {
                                seen.add(title);
                                cards.push({title, description: desc});
                            }
                        }
                    });
                }
                return cards.slice(0, 5);
            }""")
            if feature_cards and len(feature_cards) >= 2:
                result["features"] = feature_cards

            # --- 3. Hero screenshot ---
            try:
                shot_path = os.path.join(self.assets_dir, "hero_screenshot.png")
                page.screenshot(path=shot_path, full_page=False)
                result["screenshot_refs"].append(shot_path)
            except Exception:
                pass

            # --- 4. Logo screenshot - tight crop of actual logo element ---
            try:
                logo_el = page.query_selector('a[href="/"] svg, a[href="/"] img, header svg, header img, nav svg, nav img, img[alt*=logo i], svg[class*=logo i]')
                if logo_el:
                    logo_shot = os.path.join(self.assets_dir, "logo_render.png")
                    logo_el.screenshot(path=logo_shot)
                    result["logo_path"] = logo_shot
                else:
                    # Fallback: crop top-left 200x80 region (where logos usually live)
                    header_shot = os.path.join(self.assets_dir, "logo_render.png")
                    page.screenshot(path=header_shot, clip={"x": 0, "y": 0, "width": 200, "height": 80})
                    result["logo_path"] = header_shot
            except Exception:
                pass

            browser.close()

    def _extract_name(self):
        """Extract product name from title, meta, og tags, or logo alt."""
        # Try og:site_name
        og = self.soup.find("meta", property="og:site_name")
        if og and og.get("content"):
            return og["content"].strip()

        # Try <title>
        title = self.soup.find("title")
        if title:
            text = title.get_text().strip()
            # Remove common suffixes
            for sep in [" | ", " - ", " — ", " :: "]:
                if sep in text:
                    text = text.split(sep)[0].strip()
            if text:
                return text

        # Try logo alt
        logo = self._find_logo_tag()
        if logo and logo.get("alt"):
            return logo["alt"].strip()

        # Fallback to domain
        return self.domain.replace("www.", "").split(".")[0].capitalize()

    def _extract_tagline(self):
        """Extract tagline from meta description, og:description, or first h1/h2."""
        # Meta description
        meta = self.soup.find("meta", attrs={"name": "description"})
        if meta and meta.get("content"):
            desc = meta["content"].strip()
            if len(desc) < 120:
                return desc

        # og:description
        og = self.soup.find("meta", property="og:description")
        if og and og.get("content"):
            return og["content"].strip()

        # First h1 or h2
        for tag in ["h1", "h2"]:
            el = self.soup.find(tag)
            if el:
                text = el.get_text().strip()
                if text and len(text) < 150:
                    return text

        return "The modern way to get things done"

    def _extract_description(self):
        """Extract longer description from first paragraphs."""
        desc_parts = []
        for p in self.soup.find_all("p")[:5]:
            text = p.get_text().strip()
            if len(text) > 30:
                desc_parts.append(text)
        return " ".join(desc_parts)[:500]

    def _extract_features(self):
        """Extract features from the page — look for feature cards, lists, grid items."""
        features = []

        # Strategy 1: Look for sections with "feature" in class/id
        feature_sections = self.soup.find_all(attrs={"class": re.compile(r"feature|capability|benefit|what-we-do", re.I)})
        for section in feature_sections[:3]:
            for heading in section.find_all(["h3", "h4", "h5"]):
                title = heading.get_text().strip()
                if title and len(title) < 80:
                    # Find sibling description
                    desc = ""
                    sibling = heading.find_next_sibling(["p", "span", "div"])
                    if sibling:
                        desc = sibling.get_text().strip()
                    features.append({
                        "title": title,
                        "description": desc[:200] if desc else "",
                        "icon": self._guess_icon(title),
                    })

        # Strategy 2: Look for grid/card patterns
        if len(features) < 2:
            cards = self.soup.find_all(attrs={"class": re.compile(r"card|grid-item|col-lg|col-md", re.I)})
            for card in cards[:6]:
                heading = card.find(["h3", "h4", "h5", "strong"])
                if heading:
                    title = heading.get_text().strip()
                    if title and len(title) < 80:
                        desc_el = card.find("p") or card.find("span")
                        desc = desc_el.get_text().strip() if desc_el else ""
                        if title not in [f["title"] for f in features]:
                            features.append({
                                "title": title,
                                "description": desc[:200] if desc else "",
                                "icon": self._guess_icon(title),
                            })

        # Strategy 3: Check structured data (JSON-LD)
        if len(features) < 2:
            scripts = self.soup.find_all("script", attrs={"type": "application/ld+json"})
            for script in scripts:
                try:
                    data = json.loads(script.string)
                    if isinstance(data, dict) and "description" in data:
                        result = data["description"]
                except:
                    pass

        # Strategy 4: Look for h2/h3 headings with nearby text
        if len(features) < 2:
            for h in self.soup.find_all(["h2", "h3"])[:6]:
                title = h.get_text().strip()
                if title and len(title) < 80 and title not in [f["title"] for f in features]:
                    next_p = h.find_next("p")
                    desc = next_p.get_text().strip()[:200] if next_p else ""
                    features.append({
                        "title": title,
                        "description": desc,
                        "icon": self._guess_icon(title),
                    })

        # Ensure at least 3 features
        if len(features) < 3:
            generic = [
                {"title": "Easy to Use", "description": "Get started in minutes, no training needed.", "icon": "check"},
                {"title": "Powerful Automation", "description": "Automate repetitive tasks and save hours.", "icon": "bolt"},
                {"title": "Secure & Reliable", "description": "Enterprise-grade security with 99.9% uptime.", "icon": "shield"},
            ]
            for g in generic:
                if len(features) < 3:
                    features.append(g)

        return features[:5]

    def _extract_pain_points(self):
        """Extract pain points from content."""
        pain_points = []
        pain_keywords = ["struggle", "waste", "difficult", "hard", "problem", "challenge",
                        "frustrated", "slow", "manual", "chaos", "messy", "scattered",
                        "overwhelmed", "complicated", "time-consuming", "tedious"]

        # Look for text containing pain keywords
        for p in self.soup.find_all("p"):
            text = p.get_text().strip().lower()
            for kw in pain_keywords:
                if kw in text and len(text) < 150:
                    orig = p.get_text().strip()
                    # Clean up and take the sentence
                    sentences = re.split(r"[.!?]", orig)
                    for s in sentences:
                        if kw in s.lower() and len(s.strip()) > 10:
                            pain_points.append(s.strip())
                    break

        # Look for FAQ or problem sections
        problem_sections = self.soup.find_all(attrs={"class": re.compile(r"problem|pain|issue|faq", re.I)})
        for sec in problem_sections:
            for li in sec.find_all("li"):
                text = li.get_text().strip()
                if text and len(text) < 100:
                    pain_points.append(text)

        # Deduplicate
        seen = set()
        unique = []
        for p in pain_points:
            key = p.lower()[:50]
            if key not in seen:
                seen.add(key)
                unique.append(p)

        # If not enough found, return what we have (analyzer will infer better ones)
        return unique[:3]

    def _extract_colors(self):
        """Extract brand colors from CSS, inline styles, and prominent elements."""
        colors = {}

        # Strategy 1: Parse <style> blocks and inline styles
        all_colors = []

        # Inline styles
        for el in self.soup.find_all(style=True):
            style = el.get("style", "")
            hex_colors = re.findall(r"#([0-9a-fA-F]{6})\b", style)
            all_colors.extend(hex_colors)
            rgb_colors = re.findall(r"rgb\((\d+),\s*(\d+),\s*(\d+)\)", style)
            for r, g, b in rgb_colors:
                all_colors.append(f"{int(r):02x}{int(g):02x}{int(b):02x}")

        # <style> blocks
        for style_tag in self.soup.find_all("style"):
            css = style_tag.get_text()
            hex_colors = re.findall(r"#([0-9a-fA-F]{6})\b", css)
            all_colors.extend(hex_colors)
            rgb_colors = re.findall(r"rgb\((\d+),\s*(\d+),\s*(\d+)\)", css)
            for r, g, b in rgb_colors:
                all_colors.append(f"{int(r):02x}{int(g):02x}{int(b):02x}")

        # Strategy 2: Download and analyze CSS files
        css_links = self.soup.find_all("link", rel="stylesheet")
        for link in css_links[:3]:
            href = link.get("href")
            if href:
                css_url = urljoin(self.base_url, href)
                try:
                    css_resp = requests.get(css_url, headers=self.headers, timeout=10)
                    if css_resp.status_code == 200:
                        css_text = css_resp.text
                        hex_colors = re.findall(r"#([0-9a-fA-F]{6})\b", css_text)
                        all_colors.extend(hex_colors)
                        rgb_colors = re.findall(r"rgb\((\d+),\s*(\d+),\s*(\d+)\)", css_text)
                        for r, g, b in rgb_colors:
                            all_colors.append(f"{int(r):02x}{int(g):02x}{int(b):02x}")
                except:
                    pass

        # Strategy 3: Download logo/favicon and extract dominant color
        logo_path = self._extract_logo()
        if logo_path and os.path.exists(logo_path):
            try:
                img = Image.open(logo_path).convert("RGB")
                # Get most common colors (excluding near-black, near-white)
                colors_counter = Counter()
                img_small = img.resize((100, 100))
                for pixel in img_small.getdata():
                    r, g, b = pixel
                    # Skip very dark or very light
                    if not (r < 30 and g < 30 and b < 30) and not (r > 225 and g > 225 and b > 225):
                        colors_counter[f"{r:02x}{g:02x}{b:02x}"] += 1
                if colors_counter:
                    all_colors.extend([c for c, _ in colors_counter.most_common(5)])
            except:
                pass

        # Count and pick dominant colors
        color_counter = Counter(all_colors)
        # Filter out very common web colors (black, white, grays)
        filtered = [(c, count) for c, count in color_counter.most_common(20)
                   if not self._is_neutral(c)]

        if len(filtered) >= 2:
            colors["primary"] = f"#{filtered[0][0]}"
            colors["secondary"] = f"#{filtered[1][0]}" if len(filtered) > 1 else colors["primary"]
        elif filtered:
            colors["primary"] = f"#{filtered[0][0]}"
            colors["secondary"] = colors["primary"]
        else:
            # Fallback from raw counts
            if color_counter:
                colors["primary"] = f"#{color_counter.most_common(1)[0][0]}"
                colors["secondary"] = colors["primary"]
            else:
                colors["primary"] = "#2563EB"
                colors["secondary"] = "#7C3AED"

        # Generate accent color (complementary or lighter shade)
        colors["accent"] = self._generate_accent(colors["primary"])

        # Generate bg colors
        colors["bg_light"] = "#F8FAFC"
        colors["bg_dark"] = self._darken_color(colors["primary"], 0.85)

        return colors

    def _extract_fonts(self):
        """Extract font families from CSS."""
        fonts = []
        font_pattern = re.compile(r"font-family\s*:\s*([^;}{]+)", re.I)

        # From style blocks
        for style_tag in self.soup.find_all("style"):
            matches = font_pattern.findall(style_tag.get_text())
            for m in matches:
                f = m.split(",")[0].strip().strip("'\"")
                if f and f not in fonts:
                    fonts.append(f)

        # From CSS files
        for link in self.soup.find_all("link", rel="stylesheet"):
            href = link.get("href")
            if href:
                css_url = urljoin(self.base_url, href)
                try:
                    resp = requests.get(css_url, headers=self.headers, timeout=10)
                    if resp.status_code == 200:
                        matches = font_pattern.findall(resp.text)
                        for m in matches:
                            f = m.split(",")[0].strip().strip("'\"")
                            if f and f not in fonts:
                                fonts.append(f)
                except:
                    pass

        return fonts[:3] if fonts else ["DejaVu Sans"]

    def _find_logo_tag(self):
        """Find the logo image tag."""
        # Try common logo selectors
        selectors = [
            ("img", {"class": re.compile(r"logo", re.I)}),
            ("img", {"id": re.compile(r"logo", re.I)}),
            ("img", {"alt": re.compile(r"logo", re.I)}),
            ("a", {"class": re.compile(r"logo", re.I)}),
            ("img", {"src": re.compile(r"logo", re.I)}),
        ]

        for tag, attrs in selectors:
            el = self.soup.find(tag, attrs)
            if el:
                return el

        # Try header > img
        header = self.soup.find("header")
        if header:
            img = header.find("img")
            if img:
                return img

        # Try nav > img
        nav = self.soup.find("nav")
        if nav:
            img = nav.find("img")
            if img:
                return img

        return None

    def _extract_logo(self):
        """Download the site logo."""
        logo_tag = self._find_logo_tag()

        if logo_tag:
            # If it's an img tag
            if logo_tag.name == "img":
                src = logo_tag.get("src") or logo_tag.get("data-src")
                if src:
                    logo_url = urljoin(self.base_url, src)
                    return self._download_image(logo_url, "logo")

            # If it's an anchor, look for img inside
            img = logo_tag.find("img")
            if img:
                src = img.get("src") or img.get("data-src")
                if src:
                    logo_url = urljoin(self.base_url, src)
                    return self._download_image(logo_url, "logo")

        # Try favicon as fallback
        favicon = self.soup.find("link", rel=re.compile(r"icon|shortcut", re.I))
        if favicon and favicon.get("href"):
            favicon_url = urljoin(self.base_url, favicon["href"])
            path = self._download_image(favicon_url, "favicon")
            if path:
                return path

        return None

    def _extract_cta(self):
        """Extract call to action text."""
        cta_keywords = ["start", "try", "sign up", "get started", "begin", "join", "book", "schedule", "contact"]

        for btn in self.soup.find_all(["a", "button"]):
            text = btn.get_text().strip().lower()
            for kw in cta_keywords:
                if kw in text and len(text) < 50:
                    return btn.get_text().strip()
            # Check class for btn
            cls = " ".join(btn.get("class", []))
            if "btn" in cls.lower() and text and len(text) < 50:
                return text

        return "Start your free trial today"

    def _extract_proof(self):
        """Extract social proof."""
        proof_keywords = ["trusted", "used by", "loved by", "customers", "teams", "companies",
                         "join", "thousands", "millions"]

        for el in self.soup.find_all(["p", "span", "div", "h2", "h3"]):
            text = el.get_text().strip().lower()
            for kw in proof_keywords:
                if kw in text and len(text) < 150:
                    return el.get_text().strip()
            break

        # Try to find testimonial or social proof section
        proof_sections = self.soup.find_all(attrs={"class": re.compile(r"testimonial|social|proof|trust|stats|metric", re.I)})
        for sec in proof_sections:
            text = sec.get_text().strip()
            if text and len(text) < 150:
                return text

        return "Trusted by teams worldwide"

    def _extract_stats(self):
        """Extract stats/numbers from the page."""
        stats = []
        # Look for elements with numeric values
        stat_sections = self.soup.find_all(attrs={"class": re.compile(r"stat|metric|counter|number", re.I)})

        for sec in stat_sections[:3]:
            value_el = sec.find(class_=re.compile(r"value|number|count", re.I))
            label_el = sec.find(class_=re.compile(r"label|text|desc", re.I))

            value = value_el.get_text().strip() if value_el else ""
            label = label_el.get_text().strip() if label_el else ""

            if value and label:
                stats.append({"value": value, "label": label})

        if len(stats) < 3:
            defaults = [
                {"value": "10k+", "label": "Active Users"},
                {"value": "99.9%", "label": "Uptime"},
                {"value": "4.9/5", "label": "Rating"},
            ]
            for d in defaults:
                if len(stats) < 3:
                    stats.append(d)

        return stats[:3]

    def _extract_pricing(self):
        """Extract pricing info."""
        pricing = {}
        price_sections = self.soup.find_all(attrs={"class": re.compile(r"price|pricing|plan", re.I)})

        plans = []
        for sec in price_sections[:3]:
            name_el = sec.find(["h3", "h4", "h5"])
            price_el = sec.find(class_=re.compile(r"price|amount|cost", re.I))

            name = name_el.get_text().strip() if name_el else ""
            price = price_el.get_text().strip() if price_el else ""

            if name and price:
                plans.append({"name": name, "price": price})

        if plans:
            pricing["plans"] = plans

        return pricing

    def _extract_nav(self):
        """Extract navigation links."""
        nav_links = []
        nav = self.soup.find("nav") or self.soup.find("header")
        if nav:
            for a in nav.find_all("a", href=True):
                href = a["href"]
                text = a.get_text().strip()
                if text and href and not href.startswith("#") and len(text) < 30:
                    nav_links.append({"text": text, "href": urljoin(self.base_url, href)})
        return nav_links[:10]

    def _crawl_subpages(self, result):
        """Crawl subpages like /features, /pricing for more data."""
        visited = {self.url}
        subpage_keywords = ["feature", "pricing", "about", "how-it-works", "product", "solution"]

        for link in result.get("nav_links", []):
            href = link.get("href", "")
            if any(kw in href.lower() for kw in subpage_keywords) and href not in visited:
                visited.add(href)
                try:
                    resp = requests.get(href, headers=self.headers, timeout=10)
                    if resp.status_code == 200:
                        sub_soup = BeautifulSoup(resp.text, "lxml")

                        # Look for more features
                        if not result["features"] or len(result["features"]) < 3:
                            for h in sub_soup.find_all(["h2", "h3"])[:5]:
                                title = h.get_text().strip()
                                if title and len(title) < 80:
                                    next_p = h.find_next("p")
                                    desc = next_p.get_text().strip()[:200] if next_p else ""
                                    existing_titles = [f["title"] for f in result["features"]]
                                    if title not in existing_titles:
                                        result["features"].append({
                                            "title": title,
                                            "description": desc,
                                            "icon": self._guess_icon(title),
                                        })
                                        if len(result["features"]) >= 5:
                                            break
                except:
                    pass

        # Ensure 3 features minimum
        while len(result["features"]) < 3:
            generic = [
                {"title": "Easy to Use", "description": "Get started in minutes.", "icon": "check"},
                {"title": "Powerful Automation", "description": "Automate repetitive tasks.", "icon": "bolt"},
                {"title": "Secure & Reliable", "description": "Enterprise-grade security.", "icon": "shield"},
            ]
            result["features"].append(generic[len(result["features"])])

    def _download_image(self, url, name):
        """Download an image and save it."""
        try:
            resp = requests.get(url, headers=self.headers, timeout=10)
            if resp.status_code == 200:
                # Determine extension
                content_type = resp.headers.get("content-type", "")
                if "png" in content_type or url.endswith(".png"):
                    ext = ".png"
                elif "svg" in content_type or url.endswith(".svg"):
                    ext = ".svg"
                elif "webp" in content_type or url.endswith(".webp"):
                    ext = ".webp"
                else:
                    ext = ".png"

                path = os.path.join(self.assets_dir, f"{name}{ext}")

                # For SVG, try to convert to PNG
                if ext == ".svg":
                    with open(path, "wb") as f:
                        f.write(resp.content)
                    # Try converting with cairosvg
                    try:
                        import cairosvg
                        png_path = path.replace(".svg", ".png")
                        cairosvg.svg2png(url=path, write_to=png_path, output_width=512, output_height=512)
                        return png_path
                    except:
                        return path

                with open(path, "wb") as f:
                    f.write(resp.content)
                return path
        except:
            pass
        return None

    # ─── Helper methods ───────────────────────────────────────────────────
    def _is_neutral(self, hex_color):
        """Check if a color is neutral (black, white, gray)."""
        try:
            r, g, b = int(hex_color[:2], 16), int(hex_color[2:4], 16), int(hex_color[4:6], 16)
            # Gray: r ≈ g ≈ b
            if abs(r - g) < 20 and abs(g - b) < 20 and abs(r - b) < 20:
                return True
            # Very dark or very light
            if (r < 30 and g < 30 and b < 30) or (r > 230 and g > 230 and b > 230):
                return True
            return False
        except:
            return True

    def _generate_accent(self, hex_color):
        """Generate an accent color from primary."""
        try:
            r, g, b = int(hex_color[1:3], 16), int(hex_color[3:5], 16), int(hex_color[5:7], 16)
            # Shift hue by rotating RGB
            accent_r, accent_g, accent_b = b, r, g
            return f"#{accent_r:02x}{accent_g:02x}{accent_b:02x}"
        except:
            return "#F59E0B"

    def _darken_color(self, hex_color, factor=0.85):
        """Darken a color."""
        try:
            r, g, b = int(hex_color[1:3], 16), int(hex_color[3:5], 16), int(hex_color[5:7], 16)
            r, g, b = int(r * factor), int(g * factor), int(b * factor)
            return f"#{r:02x}{g:02x}{b:02x}"
        except:
            return "#0F172A"

    def _guess_icon(self, text):
        """Guess an appropriate icon based on feature text."""
        text_lower = text.lower()
        icon_map = {
            "automat": "bolt",
            "fast": "bolt",
            "speed": "bolt",
            "quick": "bolt",
            "analytic": "chart",
            "data": "chart",
            "insight": "chart",
            "report": "chart",
            "metric": "chart",
            "security": "shield",
            "secure": "shield",
            "protect": "shield",
            "privacy": "lock",
            "encrypt": "lock",
            "team": "users",
            "collab": "users",
            "share": "users",
            "notif": "bell",
            "alert": "bell",
            "integrat": "gear",
            "connect": "globe",
            "api": "gear",
            "ai": "star",
            "machine": "star",
            "smart": "star",
            "intelligent": "star",
            "cloud": "cloud",
            "store": "database",
            "save": "database",
            "search": "search",
            "find": "search",
            "email": "mail",
            "message": "mail",
            "time": "clock",
            "schedule": "clock",
            "custom": "check",
            "support": "check",
            "easy": "check",
            "simple": "check",
        }
        for kw, icon in icon_map.items():
            if kw in text_lower:
                return icon
        return "check"


def crawl_site(url, workspace_dir=None):
    """Convenience function to crawl a site and return video config."""
    crawler = SiteCrawler(url, workspace_dir)
    return crawler.crawl()
