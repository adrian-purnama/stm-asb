# Download External Resources Script

This script automatically downloads all external scripts and stylesheets from your HTML files and updates the references to use local files.

## Features

- ✅ Downloads external JavaScript files (`<script src="...">`)
- ✅ Downloads external CSS files (`<link rel="stylesheet" href="...">`)
- ✅ Updates HTML files to reference local files
- ✅ Skips already downloaded files
- ✅ Handles errors gracefully

## Requirements

- Python 3.6 or higher
- Internet connection (for downloading)

## Usage

### Option 1: Run the Python script directly

```bash
python download_external_resources.py
```

### Option 2: Run with Python 3 explicitly

```bash
python3 download_external_resources.py
```

## What it does

1. **Scans HTML files** (`index.html`, `about.html`, `contact.html`, etc.)
2. **Extracts external URLs** from `<script>` and `<link>` tags
3. **Downloads files** to:
   - `scripts/` folder for JavaScript files
   - `styles/` folder for CSS files
4. **Updates HTML files** to reference the local files

## Example

**Before:**
```html
<script src="https://example.com/jquery.min.js"></script>
<link href="https://example.com/style.css" rel="stylesheet">
```

**After:**
```html
<script src="scripts/jquery.min.js"></script>
<link href="styles/style.css" rel="stylesheet">
```

## Notes

- Files are saved with sanitized filenames based on the URL
- Already downloaded files are skipped (won't re-download)
- If a download fails, the original URL is kept in the HTML
- The script preserves the original HTML structure and formatting

## Troubleshooting

- **SSL errors**: The script disables SSL verification. If you need secure connections, modify the script.
- **Timeout errors**: Some files may take longer to download. Increase timeout in the script if needed.
- **Permission errors**: Make sure you have write permissions in the directory.

## Customization

Edit `download_external_resources.py` to:
- Change output directories (`scripts_dir`, `styles_dir`)
- Add/remove HTML files to process
- Modify timeout settings
- Add custom filename sanitization rules



