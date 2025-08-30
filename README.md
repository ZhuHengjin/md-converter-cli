# MD-HTML Converter

A Python script for bidirectional conversion between Markdown and HTML with customizable styles and math conversion support.

## Features

- **Bidirectional conversion**: MD ↔ HTML
- **Customizable styles**: Configure heading styles, bullet points, code blocks, emphasis, and more
- **Math conversion**: LaTeX notation (`\(\alpha\)`, `\[...\]`) ↔ Markdown math (`$\alpha$`, `$$...$$`)
- **URL prefix support**: Automatically prepend base URLs to relative links and images
- **Configuration file**: YAML-based configuration for all style preferences
- **Command-line interface**: Easy to use from terminal or scripts

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd md-converter
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

## Usage

### Basic Usage

```bash
# Convert Markdown to HTML
python md_converter.py input.md output.html md2html

# Convert HTML to Markdown
python md_converter.py input.html output.md html2md

# Use custom configuration
python md_converter.py input.md output.html md2html -c config.yaml

# Read from stdin and write to stdout
echo "# Hello World" | python md_converter.py - - md2html --stdin --stdout
```

### Configuration

Copy the example configuration file and customize it:

```bash
cp config.example.yaml config.yaml
```

#### Configuration Options

| Option | Values | Description |
|--------|--------|-------------|
| `heading_style` | `atx`, `setext` | ATX (`# Header`) vs Setext (`Header\n======`) |
| `horizontal_rule` | `---`, `***`, `___` | Horizontal rule character |
| `bullet` | `-`, `*`, `+` | Bullet character for lists |
| `code_block_style` | `fenced`, `indented` | Fenced (```) vs indented (4 spaces) |
| `em_delimiter` | `*`, `_` | Emphasis delimiter (`*text*` vs `_text_`) |
| `strong_delimiter` | `**`, `__` | Strong delimiter (`**text**` vs `__text__`) |
| `link_style` | `inline`, `reference` | Link style preference |
| `math_conversion` | `true`, `false` | Enable LaTeX ↔ Markdown math conversion |
| `url_prefix` | URL string | Base URL to prepend to relative links/images |

### Math Conversion Examples

When `math_conversion: true`:

**LaTeX → Markdown:**
- `\(\alpha + \beta\)` → `$\alpha + \beta$` (inline)
- `\[\sum_{i=1}^n x_i\]` → `$$\sum_{i=1}^n x_i$$` (block)

**Markdown → LaTeX:**
- `$\alpha + \beta$` → `\(\alpha + \beta\)` (inline)
- `$$\sum_{i=1}^n x_i$$` → `\[\sum_{i=1}^n x_i\]` (block)

### URL Prefix Examples

When `url_prefix` is set to `'https://www.cs.cmu.edu/~15281/coursenotes/search/'`:

**HTML to Markdown conversion:**
- `<img src="images/alphabetamax.png">` → `![](https://www.cs.cmu.edu/~15281/coursenotes/search/images/alphabetamax.png)`
- `<a href="notes/lecture1.html">` → `[text](https://www.cs.cmu.edu/~15281/coursenotes/search/notes/lecture1.html)`

**Note:** Only relative URLs are modified. Absolute URLs (with `http://`, `https://`, etc.) and fragment links (`#section`) remain unchanged.

### Examples

#### Example 1: Basic Conversion

**input.md:**
```markdown
# My Document

This is a **bold** text with *emphasis*.

## Math Examples

Inline math: \(\alpha = \beta + \gamma\)

Block math:
\[
E = mc^2
\]

- Item 1
- Item 2
  - Nested item
```

**Convert to HTML:**
```bash
python md_converter.py input.md output.html md2html
```

#### Example 2: Custom Configuration

**config.yaml:**
```yaml
heading_style: 'setext'
bullet: '*'
strong_delimiter: '__'
math_conversion: true
url_prefix: 'https://www.cs.cmu.edu/~15281/coursenotes/search/'
```

**Convert with custom config:**
```bash
python md_converter.py input.html output.md html2md -c config.yaml
```

#### Example 3: Pipeline Usage

```bash
# Convert and pipe through other tools
cat document.md | python md_converter.py - - md2html --stdin --stdout | tidy -indent
```

## Command Line Options

```
positional arguments:
  input              Input file path (use '-' for stdin)
  output             Output file path (use '-' for stdout)
  direction          Conversion direction (md2html or html2md)

optional arguments:
  -h, --help         Show help message
  -c, --config       Path to config file
  --stdin            Read from stdin instead of file
  --stdout           Write to stdout instead of file
```

## Dependencies

- `markdown`: Markdown parsing and HTML generation
- `html2text`: HTML to Markdown conversion
- `PyYAML`: Configuration file parsing
- `pymdown-extensions`: Additional Markdown extensions (optional, for math support)

## License

MIT License