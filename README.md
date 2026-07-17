# 🎬 SaaS Explainer Video Engine

**Professional-grade animated explainer video generator — 100% open source.**

Built with Cairo (vector rendering) + FFmpeg (video encoding) + espeak-ng (voiceover). No paid tools, no cloud APIs, no watermarks.

---

## Quick Start

### Web UI (Recommended)
Visit: **https://brown-decide-injury-square.2n6.me/video/**

The web interface lets you configure your product, choose styles, and generate videos directly from the browser.

### CLI

```bash
cd /opt/baal-agent/workspace/saas-video-engine

# Quick video from CLI
python3 cli.py quick \
  --name "TaskFlow" \
  --tagline "Project management, simplified" \
  --output output/my_video.mp4

# From JSON config
python3 cli.py create --config projects/example_config.json --output output/video.mp4

# List available styles
python3 cli.py styles

# System info
python3 cli.py info
```

---

## How It Works

The engine follows the proven 6-scene explainer video structure:

| Scene | Duration | Purpose |
|-------|----------|---------|
| 1. Hook | ~5s | Problem statement — relatable pain point |
| 2. Agitate | ~8s | Deepen the problem — user feels the pain |
| 3. Solution Intro | ~5s | Introduce product as "the answer" |
| 4. Features | ~12s | 2-4 core features with visual demos |
| 5. Proof | ~5s | Social proof, stats, differentiators |
| 6. CTA | ~5s | Clear call to action |

Total: ~40-50 seconds (varies based on voiceover length)

---

## Configuration

Create a JSON config file:

```json
{
  "name": "YourProduct",
  "tagline": "One-line value proposition",
  "pain_points": [
    "Problem 1",
    "Problem 2",
    "Problem 3"
  ],
  "features": [
    {
      "title": "Feature Name",
      "icon": "bolt",
      "description": "What it does"
    }
  ],
  "proof": "Social proof statement",
  "cta": "Call to action text",
  "url": "https://yourproduct.com",
  "style": "modern_blue",
  "width": 1920,
  "height": 1080,
  "fps": 30
}
```

### Available Icons
`bolt, chart, shield, check, gear, lock, mail, users, globe, clock, cloud, search, bell, database, star, plus, arrow_right, play, x`

### Available Styles
| Style | Vibe | Primary Color |
|-------|------|---------------|
| `modern_blue` | Clean, professional SaaS | #2563EB |
| `dark_tech` | Developer/tech focused | #00D9FF |
| `warm_startup` | Friendly, energetic | #F97316 |
| `enterprise_green` | Trust, growth | #059669 |
| `purple_sunset` | Creative, premium | #8B5CF6 |

---

## Architecture

```
saas-video-engine/
├── engine/
│   ├── core.py        # Rendering engine (Cairo-based frame renderer)
│   └── templates.py   # Pre-built scene templates & style presets
├── projects/          # JSON config files
├── output/            # Generated videos
├── cli.py             # Command-line interface
├── web_ui.py          # Web UI server (port 9000)
└── README.md          # This file
```

### Tech Stack
- **Rendering:** pycairo (vector graphics, anti-aliased)
- **Animation:** Custom easing system (linear, ease-in/out, back, elastic, bounce)
- **Video Encoding:** FFmpeg (H.264, AAC, 1080p/4K)
- **Voiceover:** espeak-ng (multi-language TTS)
- **UI:** Python stdlib http.server (no framework needed)

### Animation Features
- Fade, slide, scale, pop, typewriter entrance animations
- Fade, slide, scale exit animations
- Easing functions: linear, ease-in, ease-out, ease-in-out, ease-out-back, ease-out-elastic, ease-out-bounce
- Particle systems (dots, sparkles)
- Gradient backgrounds (vertical, horizontal, diagonal, radial)
- Drop shadows
- Rounded rectangles, circles, custom paths
- Custom UI mockups: browser, phone, dashboard
- Charts: bar charts, line charts with animated progress

---

## System Service

The web UI runs as a systemd service:

```bash
# Status
systemctl status saas-video-engine

# Restart
systemctl restart saas-video-engine

# Stop
systemctl stop saas-video-engine

# Logs
journalctl -u saas-video-engine -f
```

---

## Tips for Best Results

1. **Keep pain points concise** — 5-8 words each works best
2. **Limit features to 3** — more than 3 makes the scene too long
3. **Use matching icons** — pick icons that visually represent each feature
4. **Strong CTA** — make it action-oriented ("Start free trial", "Book a demo")
5. **Voiceover timing** — the engine auto-adjusts scene duration to match voiceover length

---

## License
Open source. Use freely for any purpose.
