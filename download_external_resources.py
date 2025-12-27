#!/usr/bin/env python3
"""
Script to download external scripts and stylesheets from HTML files
and update references to local files.
"""

import os
import re
import urllib.request
import urllib.parse
from pathlib import Path
from html.parser import HTMLParser
from typing import Set, List, Tuple
import ssl

# Disable SSL verification warnings (use with caution)
ssl._create_default_https_context = ssl._create_unverified_context

class ResourceExtractor(HTMLParser):
    """Extract external script and stylesheet URLs from HTML."""
    
    def __init__(self):
        super().__init__()
        self.scripts: Set[str] = set()
        self.stylesheets: Set[str] = set()
        self.current_tag = None
        self.current_attrs = {}
    
    def handle_starttag(self, tag, attrs):
        self.current_tag = tag
        self.current_attrs = dict(attrs)
        
        if tag == 'script':
            src = self.current_attrs.get('src', '')
            if src.startswith('http://') or src.startswith('https://'):
                self.scripts.add(src)
        
        elif tag == 'link':
            rel = self.current_attrs.get('rel', '').lower()
            href = self.current_attrs.get('href', '')
            if (rel in ['stylesheet', 'preload', 'prefetch'] and 
                (href.startswith('http://') or href.startswith('https://'))):
                self.stylesheets.add(href)

def sanitize_filename(url: str) -> str:
    """Convert URL to a safe filename."""
    # Remove query parameters
    url = url.split('?')[0]
    # Extract filename from URL
    parsed = urllib.parse.urlparse(url)
    filename = os.path.basename(parsed.path)
    
    # If no filename, create one from the path
    if not filename or '.' not in filename:
        path_parts = [p for p in parsed.path.split('/') if p]
        if path_parts:
            filename = '_'.join(path_parts[-2:]) + '.css'
        else:
            filename = 'resource.css'
    
    # Sanitize filename
    filename = re.sub(r'[^\w\-_\.]', '_', filename)
    return filename

def download_file(url: str, output_dir: Path) -> Tuple[str, bool]:
    """
    Download a file from URL and save to output directory.
    Returns: (local_path, success)
    """
    try:
        filename = sanitize_filename(url)
        # Convert to Path object and ensure it's relative
        output_dir = Path(output_dir)
        output_path = output_dir / filename
        
        # Get absolute path for file operations
        abs_output_path = output_path.resolve()
        abs_output_dir = output_dir.resolve()
        
        # Skip if already exists
        if abs_output_path.exists():
            print(f"  ✓ Already exists: {filename}")
            # Return relative path for HTML
            return str(output_path), True
        
        print(f"  ↓ Downloading: {filename}")
        
        # Create directory if it doesn't exist
        abs_output_dir.mkdir(parents=True, exist_ok=True)
        
        # Download with headers to avoid blocking
        req = urllib.request.Request(url)
        req.add_header('User-Agent', 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36')
        
        with urllib.request.urlopen(req, timeout=30) as response:
            content = response.read()
            abs_output_path.write_bytes(content)
        
        print(f"  ✓ Saved: {filename} ({len(content)} bytes)")
        # Return relative path for HTML
        return str(output_path), True
        
    except Exception as e:
        print(f"  ✗ Error downloading {url}: {e}")
        import traceback
        traceback.print_exc()
        return url, False

def update_html_file(html_file: Path, script_mapping: dict, stylesheet_mapping: dict):
    """Update HTML file with local resource paths."""
    try:
        content = html_file.read_text(encoding='utf-8')
        original_content = content
        replacements_made = 0
        
        # Convert Windows paths to forward slashes for HTML
        def normalize_path(path):
            return str(path).replace('\\', '/')
        
        # Replace script sources - handle multi-line tags
        for old_url, new_path in script_mapping.items():
            if new_path == old_url:  # Skip if download failed
                continue
            
            normalized_path = normalize_path(new_path)
            # Get base URL without query parameters for matching
            url_base = old_url.split('?')[0]
            escaped_url_base = re.escape(url_base)
            escaped_full_url = re.escape(old_url)
            
            # Match src="url" or src="url?params" or src='url' or src='url?params'
            # Handle multi-line with re.DOTALL and allow whitespace
            patterns = [
                # Double quotes: src="url" or src="url?anything" (allows whitespace/newlines)
                (rf'src\s*=\s*"({escaped_full_url}|{escaped_url_base}(?:\?[^"]*)?)"', f'src="{normalized_path}"'),
                # Single quotes: src='url' or src='url?anything' (allows whitespace/newlines)
                (rf"src\s*=\s*'({escaped_full_url}|{escaped_url_base}(?:\?[^']*)?)'", f"src='{normalized_path}'"),
            ]
            
            for pattern, replacement in patterns:
                new_content = re.sub(pattern, replacement, content, flags=re.IGNORECASE | re.DOTALL)
                if new_content != content:
                    content = new_content
                    replacements_made += 1
                    print(f"    → Replaced script: {url_base[:60]}... → {normalized_path}")
                    break  # Only replace once per URL
        
        # Replace stylesheet hrefs - handle multi-line tags
        for old_url, new_path in stylesheet_mapping.items():
            if new_path == old_url:  # Skip if download failed
                continue
            
            normalized_path = normalize_path(new_path)
            # Get base URL without query parameters for matching
            url_base = old_url.split('?')[0]
            escaped_url_base = re.escape(url_base)
            escaped_full_url = re.escape(old_url)
            
            # Match href="url" or href="url?params" or href='url' or href='url?params'
            # Handle multi-line with re.DOTALL and allow whitespace
            patterns = [
                # Double quotes: href="url" or href="url?anything" (allows whitespace/newlines)
                (rf'href\s*=\s*"({escaped_full_url}|{escaped_url_base}(?:\?[^"]*)?)"', f'href="{normalized_path}"'),
                # Single quotes: href='url' or href='url?anything' (allows whitespace/newlines)
                (rf"href\s*=\s*'({escaped_full_url}|{escaped_url_base}(?:\?[^']*)?)'", f"href='{normalized_path}'"),
            ]
            
            for pattern, replacement in patterns:
                new_content = re.sub(pattern, replacement, content, flags=re.IGNORECASE | re.DOTALL)
                if new_content != content:
                    content = new_content
                    replacements_made += 1
                    print(f"    → Replaced stylesheet: {url_base[:60]}... → {normalized_path}")
                    break  # Only replace once per URL
        
        # Only write if content changed
        if content != original_content:
            html_file.write_text(content, encoding='utf-8')
            print(f"  ✓ Updated: {html_file.name} ({replacements_made} replacement(s))")
            return True
        else:
            print(f"  - No changes: {html_file.name}")
            return False
            
    except Exception as e:
        print(f"  ✗ Error updating {html_file}: {e}")
        import traceback
        traceback.print_exc()
        return False

def process_html_files(html_files: List[Path], scripts_dir: Path, styles_dir: Path):
    """Process all HTML files."""
    all_scripts = set()
    all_stylesheets = set()
    
    # Extract all external resources
    print("📋 Extracting external resources...")
    for html_file in html_files:
        if not html_file.exists():
            print(f"  ⚠ File not found: {html_file}")
            continue
        
        print(f"\n📄 Processing: {html_file.name}")
        parser = ResourceExtractor()
        try:
            content = html_file.read_text(encoding='utf-8')
            parser.feed(content)
            all_scripts.update(parser.scripts)
            all_stylesheets.update(parser.stylesheets)
            
            if parser.scripts:
                print(f"  Found {len(parser.scripts)} script(s)")
            if parser.stylesheets:
                print(f"  Found {len(parser.stylesheets)} stylesheet(s)")
        except Exception as e:
            print(f"  ✗ Error parsing {html_file}: {e}")
    
    # Download scripts
    print(f"\n📥 Downloading {len(all_scripts)} script(s)...")
    script_mapping = {}
    for script_url in sorted(all_scripts):
        local_path, success = download_file(script_url, scripts_dir)
        script_mapping[script_url] = local_path if success else script_url
    
    # Download stylesheets
    print(f"\n📥 Downloading {len(all_stylesheets)} stylesheet(s)...")
    stylesheet_mapping = {}
    for stylesheet_url in sorted(all_stylesheets):
        local_path, success = download_file(stylesheet_url, styles_dir)
        stylesheet_mapping[stylesheet_url] = local_path if success else stylesheet_url
    
    # Update HTML files
    print(f"\n✏️  Updating HTML files...")
    print(f"   Script mappings: {len([k for k, v in script_mapping.items() if v != k])} successful")
    print(f"   Stylesheet mappings: {len([k for k, v in stylesheet_mapping.items() if v != k])} successful")
    updated_count = 0
    for html_file in html_files:
        if html_file.exists():
            print(f"\n📝 Updating: {html_file.name}")
            if update_html_file(html_file, script_mapping, stylesheet_mapping):
                updated_count += 1
    
    print(f"\n✅ Complete! Updated {updated_count} file(s).")
    print(f"   Scripts saved to: {scripts_dir}")
    print(f"   Stylesheets saved to: {styles_dir}")

def main():
    """Main function."""
    # Configuration
    scripts_dir = Path('scripts')
    styles_dir = Path('styles')
    
    # Find all HTML files in current directory
    html_files = [
        Path('index.html'),
        Path('about.html'),
        Path('contact.html'),
        Path('lob.html'),
        Path('project.html'),
        Path('placeholder.html'),
    ]
    
    # Filter to existing files
    html_files = [f for f in html_files if f.exists()]
    
    if not html_files:
        print("⚠ No HTML files found!")
        return
    
    print(f"🚀 Starting download process for {len(html_files)} HTML file(s)...\n")
    
    process_html_files(html_files, scripts_dir, styles_dir)

if __name__ == '__main__':
    main()


