#!/usr/bin/env python3
"""
SaaS Explainer Video Engine — CLI
Usage:
  python3 cli.py auto --url https://example.com --output video.mp4
  python3 cli.py create --config project.json --output video.mp4
  python3 cli.py quick --name "MyApp" --tagline "Build faster" --output video.mp4
  python3 cli.py styles  # List available styles
"""
import sys
import os
import json
import argparse
import time

# Add engine to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from engine.core import VideoBuilder, VideoCompiler, Scene, Element, Elements, Color, Style
from engine.templates import ExplainerVideo, STYLES, DashboardScene, BrowserScene


def cmd_create(args):
    """Create video from JSON config"""
    with open(args.config) as f:
        config = json.load(f)

    style_name = config.get("style", "modern_blue")
    width = config.get("width", 1920)
    height = config.get("height", 1080)
    fps = config.get("fps", 30)

    video = ExplainerVideo(style_name, width, height, fps)

    # Optionally add dashboard scene
    scenes_config = config.get("scenes", "auto")
    if scenes_config == "auto":
        # Use default 6-scene structure
        pass
    elif isinstance(scenes_config, list):
        # Custom scene selection
        builder = video.builder
        video.builder.scenes = []
        # TODO: custom scene building

    def progress(msg):
        print(f"  [{time.strftime('%H:%M:%S')}] {msg}")

    print(f"\n🎬 Building explainer video for: {config.get('name', 'Product')}")
    print(f"   Style: {style_name}")
    print(f"   Resolution: {width}x{height} @ {fps}fps")
    print(f"   Output: {args.output}")
    print()

    output_path = video.build_video(
        config,
        args.output,
        with_voiceover=not args.no_voice,
        progress_callback=progress
    )

    # Get file size
    size = os.path.getsize(output_path) / (1024 * 1024)
    print(f"\n✅ Video created: {output_path} ({size:.1f} MB)")


def cmd_quick(args):
    """Quick video from command line args"""
    config = {
        "name": args.name,
        "tagline": args.tagline or "The modern solution for your team",
        "pain_points": args.pain_points or [
            "Manual tasks eating your time",
            "Data scattered across tools",
            "Team collaboration is chaotic",
        ],
        "features": [
            {"title": "Automate Everything", "icon": "bolt", "description": "Set up workflows in minutes, not hours."},
            {"title": "Real-time Analytics", "icon": "chart", "description": "Track everything that matters in one dashboard."},
            {"title": "Enterprise Security", "icon": "shield", "description": "Bank-grade encryption and compliance built-in."},
        ],
        "proof": args.proof or "Trusted by 10,000+ teams worldwide",
        "cta": args.cta or "Start your free trial today",
        "url": args.url or f"https://{args.name.lower().replace(' ', '')}.com",
        "stats": [
            {"value": "10k+", "label": "Active Users"},
            {"value": "99.9%", "label": "Uptime"},
            {"value": "4.9/5", "label": "Rating"},
        ],
    }

    style_name = args.style or "modern_blue"
    video = ExplainerVideo(style_name, 1920, 1080, 30)

    def progress(msg):
        print(f"  [{time.strftime('%H:%M:%S')}] {msg}")

    print(f"\n🎬 Building explainer video for: {config['name']}")
    print(f"   Style: {style_name}")
    print()

    output_path = video.build_video(
        config,
        args.output,
        with_voiceover=not args.no_voice,
        progress_callback=progress
    )

    size = os.path.getsize(output_path) / (1024 * 1024)
    print(f"\n✅ Video created: {output_path} ({size:.1f} MB)")


def cmd_auto(args):
    """Auto-generate video from a website URL — crawl site, extract branding, build video."""
    from engine.analyzer import analyze_site
    from engine.core import Color, Style

    print(f"\n🕷️  Crawling: {args.url}")
    print("   Extracting brand colors, logo, features, content...")
    print()

    workspace = os.path.dirname(os.path.abspath(args.output)) if args.output else "."
    output_dir = os.path.join(workspace, "site_assets")
    os.makedirs(output_dir, exist_ok=True)

    config = analyze_site(args.url, output_dir)

    print(f"   ✅ Product: {config['name']}")
    print(f"   ✅ Tagline: {config['tagline']}")
    print(f"   ✅ Colors: primary={config['custom_style'].primary_hex()}, secondary={config['custom_style'].secondary_hex()}")
    print(f"   ✅ Features: {len(config['features'])} found")
    for f in config['features']:
        print(f"      • {f['title']}")
    print(f"   ✅ Pain Points: {len(config['pain_points'])}")
    print(f"   ✅ Logo: {'Found' if config.get('logo_path') else 'Not found'}")
    print()

    # Use custom style from site colors
    video = ExplainerVideo("custom", 1920, 1080, 30, custom_style=config['custom_style'])

    def progress(msg):
        print(f"  [{time.strftime('%H:%M:%S')}] {msg}")

    print(f"🎬 Building explainer video...")
    print()

    output_path = video.build_video(
        config,
        args.output,
        with_voiceover=not args.no_voice,
        progress_callback=progress
    )

    size = os.path.getsize(output_path) / (1024 * 1024)
    print(f"\n✅ Video created: {output_path} ({size:.1f} MB)")

    # Save config for reference
    config_path = args.output.replace('.mp4', '_config.json')
    save_config = {k: v for k, v in config.items() if k != 'custom_style'}
    save_config['custom_style'] = {
        'primary': config['custom_style'].primary_hex(),
        'secondary': config['custom_style'].secondary_hex(),
        'accent': config['custom_style'].accent_hex(),
    }
    with open(config_path, 'w') as f:
        json.dump(save_config, f, indent=2, default=str)
    print(f"📋 Config saved: {config_path}")


def cmd_styles(args):
    """List available styles"""
    print("\nAvailable Styles:")
    print("=" * 50)
    for name, style in STYLES.items():
        print(f"  {name:20s} | Primary: #{int(style.primary.r*255):02x}{int(style.primary.g*255):02x}{int(style.primary.b*255):02x} | Font: {style.font_heading}")


def cmd_info(args):
    """Show system info"""
    import subprocess
    print("\nSaaS Explainer Video Engine")
    print("=" * 50)
    print(f"  Python: {sys.version.split()[0]}")
    try:
        r = subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True)
        print(f"  FFmpeg: {r.stdout.split(chr(10))[0].split('version')[1].strip()}")
    except:
        print("  FFmpeg: not found")
    try:
        r = subprocess.run(["espeak-ng", "--version"], capture_output=True, text=True)
        print(f"  espeak-ng: {r.stdout.strip()}")
    except:
        print("  espeak-ng: not found")
    import cairo
    print(f"  Cairo: {cairo.version}")
    print(f"  Styles: {', '.join(STYLES.keys())}")
    print()


def main():
    parser = argparse.ArgumentParser(
        description="SaaS Explainer Video Engine — Professional animated video creator",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Auto-generate from website URL (crawls site, extracts branding)
  python3 cli.py auto --url https://example.com --output video.mp4

  # Quick video
  python3 cli.py quick --name "TaskFlow" --tagline "Project management, simplified" --output my_video.mp4

  # From config file
  python3 cli.py create --config project.json --output video.mp4

  # List styles
  python3 cli.py styles

  # System info
  python3 cli.py info
        """
    )

    subparsers = parser.add_subparsers(dest="command")

    # auto (from URL)
    p_auto = subparsers.add_parser("auto", help="Auto-generate video from website URL")
    p_auto.add_argument("--url", required=True, help="Website URL to crawl")
    p_auto.add_argument("--output", "-o", required=True, help="Output video path")
    p_auto.add_argument("--no-voice", action="store_true", help="Skip voiceover")
    p_auto.set_defaults(func=cmd_auto)

    # create
    p_create = subparsers.add_parser("create", help="Create video from JSON config")
    p_create.add_argument("--config", required=True, help="Path to JSON config file")
    p_create.add_argument("--output", "-o", required=True, help="Output video path")
    p_create.add_argument("--no-voice", action="store_true", help="Skip voiceover")
    p_create.set_defaults(func=cmd_create)

    # quick
    p_quick = subparsers.add_parser("quick", help="Quick video from CLI args")
    p_quick.add_argument("--name", required=True, help="Product name")
    p_quick.add_argument("--tagline", help="Product tagline")
    p_quick.add_argument("--style", choices=list(STYLES.keys()), help="Visual style")
    p_quick.add_argument("--output", "-o", required=True, help="Output video path")
    p_quick.add_argument("--no-voice", action="store_true", help="Skip voiceover")
    p_quick.add_argument("--url", help="Product URL")
    p_quick.add_argument("--cta", help="Call to action text")
    p_quick.add_argument("--proof", help="Social proof text")
    p_quick.add_argument("--pain-points", nargs="+", help="Pain points")
    p_quick.set_defaults(func=cmd_quick)

    # styles
    p_styles = subparsers.add_parser("styles", help="List available styles")
    p_styles.set_defaults(func=cmd_styles)

    # info
    p_info = subparsers.add_parser("info", help="Show system info")
    p_info.set_defaults(func=cmd_info)

    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        sys.exit(1)

    args.func(args)


if __name__ == "__main__":
    main()
