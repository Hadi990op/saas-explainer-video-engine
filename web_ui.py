#!/usr/bin/env python3
"""
SaaS Explainer Video Engine — Web UI
A simple Flask-like web server (using stdlib http.server) for creating videos from browser
"""
import sys
import os
import json
import threading
import time
import uuid
import subprocess
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import parse_qs, urlparse
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

ENGINE_DIR = os.path.dirname(os.path.abspath(__file__))
WORKSPACE = os.path.dirname(ENGINE_DIR)
OUTPUT_DIR = os.path.join(ENGINE_DIR, "output")
PROJECTS_DIR = os.path.join(ENGINE_DIR, "projects")
os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(PROJECTS_DIR, exist_ok=True)

# Job tracking
jobs = {}

# ─── HTML Template ────────────────────────────────────────────────────────────
HTML_PAGE = '''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>SaaS Explainer Video Engine</title>
<style>
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body {
    font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
    background: #0F172A;
    color: #E2E8F0;
    min-height: 100vh;
  }
  .header {
    background: linear-gradient(135deg, #2563EB, #7C3AED);
    padding: 20px 40px;
    display: flex;
    align-items: center;
    justify-content: space-between;
  }
  .header h1 { font-size: 24px; font-weight: 700; }
  .header .badge {
    background: rgba(255,255,255,0.2);
    padding: 4px 12px;
    border-radius: 20px;
    font-size: 13px;
  }
  .container {
    max-width: 1200px;
    margin: 0 auto;
    padding: 30px;
  }
  .grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 30px;
  }
  .card {
    background: #1E293B;
    border-radius: 12px;
    padding: 24px;
    border: 1px solid #334155;
  }
  .card h2 {
    font-size: 18px;
    margin-bottom: 20px;
    color: #94A3B8;
    text-transform: uppercase;
    letter-spacing: 1px;
  }
  .form-group { margin-bottom: 16px; }
  .form-group label {
    display: block;
    font-size: 14px;
    color: #94A3B8;
    margin-bottom: 6px;
  }
  .form-group input, .form-group textarea, .form-group select {
    width: 100%;
    background: #0F172A;
    border: 1px solid #334155;
    color: #E2E8F0;
    padding: 10px 14px;
    border-radius: 8px;
    font-size: 14px;
    font-family: inherit;
  }
  .form-group textarea { resize: vertical; min-height: 60px; }
  .form-group input:focus, .form-group textarea:focus, .form-group select:focus {
    outline: none;
    border-color: #2563EB;
  }
  .features-editor {
    display: grid;
    gap: 12px;
  }
  .feature-row {
    display: grid;
    grid-template-columns: 120px 1fr 1fr 40px;
    gap: 8px;
    align-items: center;
  }
  .feature-row select {
    padding: 8px;
    background: #0F172A;
    border: 1px solid #334155;
    color: #E2E8F0;
    border-radius: 6px;
  }
  .feature-row input {
    padding: 8px;
    background: #0F172A;
    border: 1px solid #334155;
    color: #E2E8F0;
    border-radius: 6px;
  }
  .feature-row button {
    background: #EF4444;
    border: none;
    color: white;
    border-radius: 6px;
    padding: 8px;
    cursor: pointer;
    font-size: 16px;
  }
  .btn-add {
    background: #334155;
    border: 1px dashed #475569;
    color: #94A3B8;
    padding: 10px;
    border-radius: 8px;
    cursor: pointer;
    width: 100%;
    margin-top: 8px;
    font-size: 14px;
  }
  .btn-add:hover { background: #3E4F6B; }
  .btn-primary {
    background: linear-gradient(135deg, #2563EB, #7C3AED);
    color: white;
    border: none;
    padding: 14px 32px;
    border-radius: 10px;
    font-size: 16px;
    font-weight: 600;
    cursor: pointer;
    width: 100%;
    margin-top: 20px;
    transition: transform 0.2s;
  }
  .btn-primary:hover { transform: translateY(-2px); }
  .btn-primary:disabled {
    opacity: 0.5;
    cursor: not-allowed;
    transform: none;
  }
  .styles-grid {
    display: grid;
    grid-template-columns: repeat(5, 1fr);
    gap: 10px;
    margin-bottom: 20px;
  }
  .style-chip {
    padding: 10px;
    border-radius: 8px;
    text-align: center;
    cursor: pointer;
    border: 2px solid transparent;
    font-size: 13px;
    transition: all 0.2s;
  }
  .style-chip:hover { border-color: #475569; }
  .style-chip.active { border-color: #2563EB; }
  .status {
    margin-top: 20px;
    padding: 16px;
    border-radius: 8px;
    background: #0F172A;
    border: 1px solid #334155;
    min-height: 60px;
    font-size: 14px;
    white-space: pre-wrap;
    max-height: 300px;
    overflow-y: auto;
  }
  .status.idle { color: #64748B; }
  .status.running { color: #F59E0B; border-color: #F59E0B; }
  .status.done { color: #10B981; border-color: #10B981; }
  .status.error { color: #EF4444; border-color: #EF4444; }
  .video-result {
    margin-top: 20px;
    display: none;
  }
  .video-result.show { display: block; }
  .video-result video {
    width: 100%;
    border-radius: 12px;
    border: 1px solid #334155;
  }
  .preview-grid {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 12px;
    margin-top: 20px;
  }
  .preview-grid img {
    width: 100%;
    border-radius: 8px;
    border: 1px solid #334155;
  }
  .stat-badge {
    display: inline-block;
    background: #334155;
    padding: 4px 12px;
    border-radius: 20px;
    font-size: 13px;
    margin-right: 8px;
  }
  .jobs-list {
    margin-top: 20px;
  }
  .job-item {
    background: #0F172A;
    padding: 12px 16px;
    border-radius: 8px;
    margin-bottom: 8px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    border: 1px solid #334155;
  }
  .job-item .progress {
    width: 200px;
    height: 8px;
    background: #334155;
    border-radius: 4px;
    overflow: hidden;
  }
  .job-item .progress-bar {
    height: 100%;
    background: linear-gradient(90deg, #2563EB, #7C3AED);
    transition: width 0.3s;
  }
  @media (max-width: 768px) {
    .grid { grid-template-columns: 1fr; }
    .styles-grid { grid-template-columns: repeat(2, 1fr); }
  }
</style>
</head>
<body>
<div class="header">
  <h1>🎬 SaaS Explainer Video Engine</h1>
  <span class="badge">Open Source • 1080p • Professional Quality</span>
</div>

<div class="container">
  <div style="margin-bottom: 20px; background: #1E293B; border: 1px solid #334155; border-radius: 12px; padding: 20px;">
    <h2 style="color: #F59E0B; font-size: 18px; margin-bottom: 12px;">🚀 Auto Mode — Just paste a URL</h2>
    <div style="display: flex; gap: 12px;">
      <input type="text" id="autoUrl" placeholder="https://example-saas.com" style="flex: 1; background: #0F172A; border: 1px solid #334155; color: #E2E8F0; padding: 12px 16px; border-radius: 8px; font-size: 15px;" value="">
      <button class="btn-primary" style="width: auto; margin-top: 0; padding: 12px 32px;" onclick="autoBuild()">🔍 Auto-Generate</button>
    </div>
    <p style="color: #64748B; font-size: 13px; margin-top: 8px;">Crawls the site, extracts brand colors, logo, features, and generates a video automatically.</p>
  </div>

  <div style="margin-bottom: 20px;">
    <span class="stat-badge">✅ Cairo Rendering</span>
    <span class="stat-badge">✅ FFmpeg Encoding</span>
    <span class="stat-badge">✅ espeak-ng Voiceover</span>
    <span class="stat-badge">✅ 5 Professional Styles</span>
    <span class="stat-badge">✅ Auto Site Crawl</span>
    <span class="stat-badge">✅ Brand Color Extraction</span>
  </div>

  <div class="grid">
    <!-- Left: Form -->
    <div class="card">
      <h2>📋 Product Configuration</h2>

      <div class="form-group">
        <label>Product Name</label>
        <input type="text" id="name" placeholder="e.g., TaskFlow" value="TaskFlow">
      </div>

      <div class="form-group">
        <label>Tagline</label>
        <input type="text" id="tagline" placeholder="One line description" value="Project management, simplified">
      </div>

      <div class="form-group">
        <label>Pain Points (one per line)</label>
        <textarea id="pain_points" rows="3">Manual tasks eating your time
Data scattered across tools
Team collaboration is chaotic</textarea>
      </div>

      <div class="form-group">
        <label>Visual Style</label>
        <div class="styles-grid" id="stylesGrid"></div>
      </div>

      <div class="form-group">
        <label>Features</label>
        <div class="features-editor" id="featuresEditor"></div>
        <button class="btn-add" onclick="addFeature()">+ Add Feature</button>
      </div>

      <div class="form-group">
        <label>Proof / Social Proof</label>
        <input type="text" id="proof" value="Trusted by 10,000+ teams worldwide">
      </div>

      <div class="form-group">
        <label>Call to Action</label>
        <input type="text" id="cta" value="Start your free trial today">
      </div>

      <div class="form-group">
        <label>Website URL</label>
        <input type="text" id="url" value="https://taskflow.com">
      </div>

      <div class="form-group">
        <label>Resolution</label>
        <select id="resolution">
          <option value="1920x1080">1920x1080 (Full HD)</option>
          <option value="1280x720">1280x720 (HD)</option>
          <option value="3840x2160">3840x2160 (4K)</option>
        </select>
      </div>

      <div class="form-group">
        <label>
          <input type="checkbox" id="voiceover" checked> Include Voiceover
        </label>
      </div>

      <button class="btn-primary" id="buildBtn" onclick="buildVideo()">🎬 Generate Video</button>
    </div>

    <!-- Right: Output -->
    <div class="card">
      <h2>📤 Output</h2>

      <div class="status idle" id="status">Ready to generate. Configure your product and click "Generate Video".</div>

      <div class="video-result" id="videoResult">
        <h2 style="margin-top: 20px;">▶️ Preview</h2>
        <video controls id="videoPlayer"></video>
        <div style="margin-top: 12px;">
          <a href="#" id="downloadLink" class="btn-primary" style="display: inline-block; text-decoration: none; text-align: center; width: auto; padding: 10px 24px;">⬇️ Download Video</a>
        </div>
      </div>

      <div class="jobs-list" id="jobsList">
        <h2 style="margin-top: 20px;">📊 Job History</h2>
        <div id="jobsContainer"></div>
      </div>
    </div>
  </div>
</div>

<script>
const STYLES = [
  { name: 'modern_blue', label: 'Modern Blue', color: '#2563EB' },
  { name: 'dark_tech', label: 'Dark Tech', color: '#00D9FF' },
  { name: 'warm_startup', label: 'Warm Startup', color: '#F97316' },
  { name: 'enterprise_green', label: 'Enterprise', color: '#059669' },
  { name: 'purple_sunset', label: 'Purple', color: '#8B5CF6' },
];

const ICONS = ['bolt', 'chart', 'shield', 'check', 'gear', 'lock', 'mail', 'users', 'globe', 'clock', 'cloud', 'search', 'bell', 'database', 'star', 'plus', 'arrow_right', 'play'];

let selectedStyle = 'modern_blue';
let features = [
  { icon: 'bolt', title: 'Automate Everything', desc: 'Set up workflows in minutes, not hours.' },
  { icon: 'chart', title: 'Real-time Analytics', desc: 'Track everything that matters in one dashboard.' },
  { icon: 'shield', title: 'Enterprise Security', desc: 'Bank-grade encryption and compliance built-in.' },
];

// Render styles
const stylesGrid = document.getElementById('stylesGrid');
STYLES.forEach(s => {
  const chip = document.createElement('div');
  chip.className = 'style-chip' + (s.name === selectedStyle ? ' active' : '');
  chip.style.background = s.color + '20';
  chip.style.color = s.color;
  chip.textContent = s.label;
  chip.dataset.style = s.name;
  chip.onclick = () => {
    selectedStyle = s.name;
    document.querySelectorAll('.style-chip').forEach(c => c.classList.remove('active'));
    chip.classList.add('active');
  };
  stylesGrid.appendChild(chip);
});

// Render features
function renderFeatures() {
  const editor = document.getElementById('featuresEditor');
  editor.innerHTML = '';
  features.forEach((f, i) => {
    const row = document.createElement('div');
    row.className = 'feature-row';
    row.innerHTML = `
      <select onchange="updateFeature(${i}, 'icon', this.value)">
        ${ICONS.map(ic => `<option value="${ic}" ${ic === f.icon ? 'selected' : ''}>${ic}</option>`).join('')}
      </select>
      <input type="text" value="${f.title}" placeholder="Title" onchange="updateFeature(${i}, 'title', this.value)">
      <input type="text" value="${f.desc}" placeholder="Description" onchange="updateFeature(${i}, 'desc', this.value)">
      <button onclick="removeFeature(${i})">✕</button>
    `;
    editor.appendChild(row);
  });
}

function updateFeature(i, key, val) { features[i][key] = val; }
function removeFeature(i) { features.splice(i, 1); renderFeatures(); }
function addFeature() {
  features.push({ icon: 'check', title: 'New Feature', desc: 'Feature description' });
  renderFeatures();
}
renderFeatures();

// Build video
let pollInterval = null;

async function buildVideo() {
  const name = document.getElementById('name').value;
  const tagline = document.getElementById('tagline').value;
  const painPoints = document.getElementById('pain_points').value.split('\\n').filter(p => p.trim());
  const proof = document.getElementById('proof').value;
  const cta = document.getElementById('cta').value;
  const url = document.getElementById('url').value;
  const res = document.getElementById('resolution').value;
  const voiceover = document.getElementById('voiceover').checked;
  const [w, h] = res.split('x').map(Number);

  const config = {
    name, tagline,
    pain_points: painPoints,
    features: features.map(f => ({ title: f.title, icon: f.icon, description: f.desc })),
    proof, cta, url,
    style: selectedStyle,
    width: w, height: h, fps: 30,
    stats: [
      { value: '10k+', label: 'Active Users' },
      { value: '99.9%', label: 'Uptime' },
      { value: '4.9/5', label: 'Rating' },
    ],
  };

  const status = document.getElementById('status');
  const btn = document.getElementById('buildBtn');
  btn.disabled = true;
  status.className = 'status running';
  status.textContent = 'Starting render...';

  try {
    const resp = await fetch('api/build', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(config),
    });
    const data = await resp.json();

    if (data.error) {
      status.className = 'status error';
      status.textContent = 'Error: ' + data.error;
      btn.disabled = false;
      return;
    }

    const jobId = data.job_id;

    // Poll for status
    pollInterval = setInterval(async () => {
      const sr = await fetch(`api/status/${jobId}`);
      const sd = await sr.json();

      if (sd.status === 'running') {
        status.textContent = sd.progress || 'Rendering...';
      } else if (sd.status === 'done') {
        status.className = 'status done';
        status.textContent = '✅ Video generated successfully! Duration: ' + sd.duration + 's | Size: ' + sd.size_mb + 'MB | Resolution: ' + sd.resolution;
        const result = document.getElementById('videoResult');
        result.classList.add('show');
        document.getElementById('videoPlayer').src = 'api/video/' + jobId;
        document.getElementById('downloadLink').href = 'api/download/' + jobId;
        btn.disabled = false;
        clearInterval(pollInterval);
        loadJobs();
      } else if (sd.status === 'error') {
        status.className = 'status error';
        status.textContent = 'Error: ' + sd.error;
        btn.disabled = false;
        clearInterval(pollInterval);
      }
    }, 2000);
  } catch (e) {
    status.className = 'status error';
    status.textContent = 'Network error: ' + e.message;
    btn.disabled = false;
  }
}

async function loadJobs() {
  const resp = await fetch('api/jobs');
  const jobs = await resp.json();
  const container = document.getElementById('jobsContainer');
  container.innerHTML = '';
  if (jobs.length === 0) {
    container.innerHTML = '<div style="color:#64748B;font-size:14px;">No jobs yet</div>';
    return;
  }
  jobs.slice(0, 5).forEach(j => {
    const item = document.createElement('div');
    item.className = 'job-item';
    item.innerHTML = `
      <div>
        <strong>${j.product_name}</strong>
        <div style="font-size:12px;color:#64748B;">${j.resolution} • ${j.duration}s</div>
      </div>
      <div style="display:flex;gap:12px;align-items:center;">
        <span style="font-size:13px;color:${j.status === 'done' ? '#10B981' : j.status === 'error' ? '#EF4444' : '#F59E0B'}">${j.status}</span>
        ${j.status === 'done' ? `<a href="api/download/${j.id}" style="color:#2563EB;text-decoration:none;font-size:13px;">Download</a>` : ''}
      </div>
    `;
    container.appendChild(item);
  });
}

loadJobs();

// Auto-build from URL
async function autoBuild() {
  const url = document.getElementById('autoUrl').value.trim();
  if (!url) { alert('Please enter a URL'); return; }

  const status = document.getElementById('status');
  const btn = document.getElementById('buildBtn');
  btn.disabled = true;
  status.className = 'status running';
  status.textContent = '🕷️ Crawling ' + url + '... Extracting brand colors, logo, features...';

  try {
    const resp = await fetch('api/auto', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url }),
    });
    const data = await resp.json();

    if (data.error) {
      status.className = 'status error';
      status.textContent = 'Error: ' + data.error;
      btn.disabled = false;
      return;
    }

    const jobId = data.job_id;

    pollInterval = setInterval(async () => {
      const sr = await fetch(`api/status/${jobId}`);
      const sd = await sr.json();

      if (sd.status === 'running') {
        status.textContent = sd.progress || 'Processing...';
      } else if (sd.status === 'done') {
        status.className = 'status done';
        status.textContent = '✅ Auto-generated video from ' + url + '! Product: ' + sd.product_name + ' | Duration: ' + sd.duration + 's | Size: ' + sd.size_mb + 'MB';
        const result = document.getElementById('videoResult');
        result.classList.add('show');
        document.getElementById('videoPlayer').src = 'api/video/' + jobId;
        document.getElementById('downloadLink').href = 'api/download/' + jobId;
        btn.disabled = false;
        clearInterval(pollInterval);
        loadJobs();
      } else if (sd.status === 'error') {
        status.className = 'status error';
        status.textContent = 'Error: ' + sd.error;
        btn.disabled = false;
        clearInterval(pollInterval);
      }
    }, 2000);
  } catch (e) {
    status.className = 'status error';
    status.textContent = 'Network error: ' + e.message;
    btn.disabled = false;
  }
}
</script>
</body>
</html>'''


# ─── Auto Build Thread (from URL) ────────────────────────────────────────────
def auto_build_thread(job_id, url):
    from engine.analyzer import analyze_site
    from engine.templates_v2 import ExplainerVideoV2

    jobs[job_id]['status'] = 'running'
    jobs[job_id]['progress'] = f'Crawling {url}...'

    try:
        assets_dir = os.path.join(OUTPUT_DIR, f'assets_{job_id}')
        os.makedirs(assets_dir, exist_ok=True)

        config = analyze_site(url, assets_dir)
        jobs[job_id]['product_name'] = config.get('name', 'Auto-Generated')
        jobs[job_id]['category'] = config.get('category', 'generic')

        jobs[job_id]['progress'] = f'Site analyzed: {config.get("name", "")} [{config.get("category", "")}]\nBuilding video...'

        video = ExplainerVideoV2('custom', 1920, 1080, 30, custom_style=config.get('custom_style'))

        output_path = os.path.join(OUTPUT_DIR, f"video_{job_id}.mp4")

        def progress_cb(msg):
            jobs[job_id]['progress'] = msg

        result = video.build_video(
            config,
            output_path,
            with_voiceover=True,
            progress_callback=progress_cb
        )

        import subprocess
        dur = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", output_path],
            capture_output=True, text=True
        ).stdout.strip()

        size = os.path.getsize(output_path)

        jobs[job_id].update({
            'status': 'done',
            'progress': 'Complete!',
            'output_path': output_path,
            'duration': f"{float(dur):.1f}" if dur else "0",
            'size_mb': f"{size / (1024*1024):.1f}",
            'resolution': '1920x1080',
        })

    except Exception as e:
        jobs[job_id].update({
            'status': 'error',
            'error': str(e),
            'progress': f'Error: {e}',
        })


# ─── Video Builder Thread ────────────────────────────────────────────────────
def build_video_thread(job_id, config):
    from engine.templates import ExplainerVideo, STYLES

    jobs[job_id]['status'] = 'running'
    jobs[job_id]['progress'] = 'Initializing...'

    try:
        style_name = config.get('style', 'modern_blue')
        width = config.get('width', 1920)
        height = config.get('height', 1080)
        fps = config.get('fps', 30)

        custom_style = config.get('custom_style_obj')
        video = ExplainerVideo(style_name, width, height, fps, custom_style=custom_style)

        output_path = os.path.join(OUTPUT_DIR, f"video_{job_id}.mp4")

        def progress_cb(msg):
            jobs[job_id]['progress'] = msg

        jobs[job_id]['progress'] = 'Rendering scenes...'
        result = video.build_video(
            config,
            output_path,
            with_voiceover=config.get('voiceover', True),
            progress_callback=progress_cb
        )

        import subprocess
        dur = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", output_path],
            capture_output=True, text=True
        ).stdout.strip()

        size = os.path.getsize(output_path)

        jobs[job_id].update({
            'status': 'done',
            'progress': 'Complete!',
            'output_path': output_path,
            'duration': f"{float(dur):.1f}" if dur else "0",
            'size_mb': f"{size / (1024*1024):.1f}",
            'resolution': f"{width}x{height}",
        })

    except Exception as e:
        jobs[job_id].update({
            'status': 'error',
            'error': str(e),
            'progress': f'Error: {e}',
        })


# ─── HTTP Handler ────────────────────────────────────────────────────────────
class Handler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass  # Suppress logs

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path == '/' or path == '/index.html':
            self.send_response(200)
            self.send_header('Content-Type', 'text/html')
            self.end_headers()
            self.wfile.write(HTML_PAGE.encode())

        elif path.startswith('/api/video/'):
            job_id = path.split('/')[-1]
            job = jobs.get(job_id)
            if job and job.get('output_path') and os.path.exists(job['output_path']):
                self.send_response(200)
                self.send_header('Content-Type', 'video/mp4')
                self.send_header('Accept-Ranges', 'bytes')
                self.end_headers()
                with open(job['output_path'], 'rb') as f:
                    self.wfile.write(f.read())
            else:
                self.send_response(404)
                self.end_headers()

        elif path.startswith('/api/download/'):
            job_id = path.split('/')[-1]
            job = jobs.get(job_id)
            if job and job.get('output_path') and os.path.exists(job['output_path']):
                self.send_response(200)
                self.send_header('Content-Type', 'video/mp4')
                self.send_header('Content-Disposition', f'attachment; filename="{job["product_name"]}_explainer.mp4"')
                self.end_headers()
                with open(job['output_path'], 'rb') as f:
                    self.wfile.write(f.read())
            else:
                self.send_response(404)
                self.end_headers()

        elif path.startswith('/api/status/'):
            job_id = path.split('/')[-1]
            job = jobs.get(job_id, {})
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(job).encode())

        elif path == '/api/jobs':
            job_list = []
            for jid, j in sorted(jobs.items(), key=lambda x: x[1].get('created', 0), reverse=True):
                job_list.append({
                    'id': jid,
                    'product_name': j.get('product_name', 'Unknown'),
                    'status': j.get('status', 'unknown'),
                    'duration': j.get('duration', '0'),
                    'resolution': j.get('resolution', ''),
                })
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(job_list).encode())

        elif path == '/api/styles':
            from engine.templates import STYLES
            styles_info = []
            for name, s in STYLES.items():
                styles_info.append({
                    'name': name,
                    'primary': f"#{int(s.primary.r*255):02x}{int(s.primary.g*255):02x}{int(s.primary.b*255):02x}",
                    'secondary': f"#{int(s.secondary.r*255):02x}{int(s.secondary.g*255):02x}{int(s.secondary.b*255):02x}",
                })
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(styles_info).encode())

        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path == '/api/build':
            content_len = int(self.headers.get('Content-Length', 0))
            body = self.rfile.read(content_len)
            config = json.loads(body)

            job_id = str(uuid.uuid4())[:8]
            jobs[job_id] = {
                'id': job_id,
                'status': 'queued',
                'progress': 'Queued...',
                'product_name': config.get('name', 'Unknown'),
                'config': config,
                'created': time.time(),
            }

            thread = threading.Thread(target=build_video_thread, args=(job_id, config))
            thread.daemon = True
            thread.start()

            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'job_id': job_id}).encode())

        elif path == '/api/auto':
            content_len = int(self.headers.get('Content-Length', 0))
            body = self.rfile.read(content_len)
            req = json.loads(body)
            url = req.get('url', '')

            if not url:
                self.send_response(400)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({'error': 'URL required'}).encode())
                return

            job_id = str(uuid.uuid4())[:8]
            jobs[job_id] = {
                'id': job_id,
                'status': 'queued',
                'progress': 'Crawling site...',
                'product_name': 'Auto-Generated',
                'url': url,
                'created': time.time(),
            }

            thread = threading.Thread(target=auto_build_thread, args=(job_id, url))
            thread.daemon = True
            thread.start()

            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({'job_id': job_id}).encode())

        else:
            self.send_response(404)
            self.end_headers()


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 9000
    host = '0.0.0.0'

    print(f"""
╔══════════════════════════════════════════════════════╗
║   🎬 SaaS Explainer Video Engine - Web UI           ║
║   Listening on http://{host}:{port}                    ║
║                                                      ║
║   Features:                                          ║
║   • Professional animated explainer videos           ║
║   • 5 visual styles                                  ║
║   • 6-scene proven structure                         ║
║   • Voiceover generation (espeak-ng)                 ║
║   • 1080p / 4K output                                ║
║   • Cairo + FFmpeg rendering                         ║
╚══════════════════════════════════════════════════════╝
    """)

    server = ThreadingHTTPServer((host, port), Handler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down...")
        server.shutdown()


if __name__ == "__main__":
    main()
