#!/usr/bin/env python3
"""
MD-HTML Converter with customizable styles and math conversion.
Supports bidirectional conversion between Markdown and HTML.
"""

import argparse
import re
import sys
from pathlib import Path
from typing import Dict, Any, Optional
from urllib.parse import urljoin, urlparse
import yaml
import markdown
import html2text
from markdown.extensions import codehilite, tables, toc, fenced_code


class MathConverter:
    """Handles math notation conversion between LaTeX and Markdown styles."""
    
    @staticmethod
    def latex_to_markdown(text: str) -> str:
        """Convert LaTeX math delimiters to Markdown math."""
        # Inline math: \(...\) -> $...$
        text = re.sub(r'\\' + r'\(' + r'(.*?)' + r'\\' + r'\)', r'$\1$', text)
        # Block math: \[...\] -> $$...$$
        text = re.sub(r'\\' + r'\[' + r'(.*?)' + r'\\' + r'\]', r'$$\1$$', text, flags=re.DOTALL)
        return text
    
    @staticmethod
    def markdown_to_latex(text: str) -> str:
        """Convert Markdown math delimiters to LaTeX math."""
        # Block math: $$...$$ -> \[...\]
        text = re.sub(r'\$\$(.*?)\$\$', r'\\[\1\\]', text, flags=re.DOTALL)
        # Inline math: $...$ -> \(...\)
        text = re.sub(r'(?<!\$)\$([^\$\n]+)\$(?!\$)', r'\\(\1\\)', text)
        return text


class StyleConfig:
    """Manages style configuration for conversion."""
    
    DEFAULT_CONFIG = {
        'heading_style': 'atx',  # 'atx' or 'setext'
        'horizontal_rule': '---',  # '---', '***', '___'
        'bullet': '-',  # '-', '*', '+'
        'code_block_style': 'fenced',  # 'fenced' or 'indented'
        'em_delimiter': '*',  # '*' or '_'
        'strong_delimiter': '**',  # '**' or '__'
        'link_style': 'inline',  # 'inline' or 'reference'
        'link_reference_style': 'full',  # 'full', 'collapsed', 'shortcut'
        'math_conversion': True,  # Enable LaTeX <-> Markdown math conversion
        'preserve_html': False,  # Preserve HTML tags in markdown
        'wrap_width': 0,  # Text wrapping width (0 = no wrap)
        'emphasis_mark': '*',  # Character for emphasis
        'ul_item_mark': '-',  # Character for unordered list items
        'url_prefix': '',  # URL prefix to prepend to relative URLs
    }
    
    def __init__(self, config_path: Optional[str] = None):
        self.config = self.DEFAULT_CONFIG.copy()
        if config_path:
            self.load_config(config_path)
    
    def load_config(self, config_path: str):
        """Load configuration from YAML file."""
        try:
            with open(config_path, 'r') as f:
                user_config = yaml.safe_load(f)
                if user_config:
                    self.config.update(user_config)
        except FileNotFoundError:
            print(f"Config file {config_path} not found, using defaults.")
        except yaml.YAMLError as e:
            print(f"Error parsing config file: {e}")
            sys.exit(1)


class MarkdownToHtmlConverter:
    """Converts Markdown to HTML with customizable styles."""
    
    def __init__(self, style_config: StyleConfig):
        self.style_config = style_config
        self.math_converter = MathConverter()
    
    def convert(self, markdown_text: str) -> str:
        """Convert Markdown text to HTML."""
        # Apply math conversion if enabled
        if self.style_config.config['math_conversion']:
            markdown_text = self.math_converter.latex_to_markdown(markdown_text)
        
        # Configure markdown extensions
        extensions = [
            'markdown.extensions.extra',
            'markdown.extensions.codehilite',
            'markdown.extensions.toc',
            'markdown.extensions.tables',
            'markdown.extensions.fenced_code',
        ]
        
        # Add math extension if available
        try:
            import pymdown.extensions.arithmatex
            extensions.append('pymdown.extensions.arithmatex')
        except ImportError:
            pass
        
        md = markdown.Markdown(extensions=extensions)
        html = md.convert(markdown_text)
        
        return html


class HtmlToMarkdownConverter:
    """Converts HTML to Markdown with customizable styles."""
    
    def __init__(self, style_config: StyleConfig):
        self.style_config = style_config
        self.math_converter = MathConverter()
        self._setup_html2text()
    
    def _setup_html2text(self):
        """Configure html2text with style preferences."""
        self.h = html2text.HTML2Text()
        config = self.style_config.config
        
        # Configure based on style preferences
        self.h.emphasis_mark = config['em_delimiter']
        self.h.strong_mark = config['strong_delimiter']
        self.h.ul_item_mark = config['bullet']
        self.h.body_width = config['wrap_width']
        self.h.protect_links = True
        self.h.unicode_snob = True
        
        # Heading style configuration
        if config['heading_style'] == 'setext':
            self.h.use_automatic_links = False
    
    def convert(self, html_text: str) -> str:
        """Convert HTML text to Markdown."""
        # Apply URL prefix transformation before conversion
        if self.style_config.config['url_prefix']:
            html_text = self._apply_url_prefix(html_text)
        
        markdown_text = self.h.handle(html_text)
        
        # Fix escaped math delimiters from html2text before any other processing
        if self.style_config.config['math_conversion']:
            markdown_text = self._fix_escaped_math_delimiters(markdown_text)
        
        # Post-process based on style preferences
        markdown_text = self._apply_style_preferences(markdown_text)
        
        # Apply math conversion if enabled (LaTeX -> Markdown)
        if self.style_config.config['math_conversion']:
            markdown_text = self.math_converter.latex_to_markdown(markdown_text)
        
        return markdown_text
    
    def _apply_style_preferences(self, markdown_text: str) -> str:
        """Apply additional style preferences to the converted markdown."""
        config = self.style_config.config
        
        # Apply horizontal rule style
        if config['horizontal_rule'] != '---':
            markdown_text = re.sub(r'^---+$', config['horizontal_rule'], markdown_text, flags=re.MULTILINE)
        
        # Apply code block style preferences
        if config['code_block_style'] == 'indented':
            # Convert fenced code blocks to indented
            markdown_text = self._convert_fenced_to_indented(markdown_text)
        elif config['code_block_style'] == 'fenced':
            # Convert indented code blocks to fenced
            markdown_text = self._convert_indented_to_fenced(markdown_text)
        
        # Apply heading style preferences
        if config['heading_style'] == 'setext':
            markdown_text = self._convert_atx_to_setext(markdown_text)
        
        # Clean up list indentation
        markdown_text = self._fix_list_indentation(markdown_text)
        
        return markdown_text
    
    def _convert_fenced_to_indented(self, text: str) -> str:
        """Convert fenced code blocks to indented code blocks."""
        def replace_fenced(match):
            lang = match.group(1) if match.group(1) else ''
            code = match.group(2)
            # Add 4 spaces to each line
            indented_code = '\n'.join('    ' + line for line in code.split('\n'))
            if lang:
                indented_code = f"    # Language: {lang}\n{indented_code}"
            return indented_code
        
        return re.sub(r'^```(\w*)\n(.*?)\n```$', replace_fenced, text, flags=re.MULTILINE | re.DOTALL)
    
    def _convert_indented_to_fenced(self, text: str) -> str:
        """Convert indented code blocks to fenced code blocks."""
        def replace_indented(match):
            code_block = match.group(0).rstrip('\n')
            # Remove the 4-space indentation from each line
            lines = code_block.split('\n')
            unindented_lines = []
            for line in lines:
                if line.startswith('    '):
                    unindented_lines.append(line[4:])  # Remove 4 spaces
                elif line.strip() == '':
                    unindented_lines.append('')  # Keep empty lines within code block
                else:
                    break
            
            # Clean up the code content
            code_content = '\n'.join(unindented_lines).strip()
            if code_content:
                return f'\n```\n{code_content}\n```\n'
            else:
                return match.group(0)  # Return original if no content
        
        # Match indented code blocks but exclude list items
        def should_convert_to_code(match):
            block_text = match.group(0)
            lines = block_text.split('\n')
            
            for line in lines:
                if line.strip():  # Skip empty lines
                    # Check if the line (after removing indentation) looks like a list item
                    content = line.lstrip()
                    if re.match(r'^([*+-]|\d+\.)\s', content):
                        return False
            return True
        
        # Find all indented blocks
        pattern = r'(?:^    .+$(?:\n|$))+(?:^    *$(?:\n|$))*'
        
        # Process each match
        def process_match(match):
            if should_convert_to_code(match):
                return replace_indented(match)
            else:
                return match.group(0)  # Keep as-is if it contains list items
        
        return re.sub(pattern, process_match, text, flags=re.MULTILINE)
    
    def _convert_atx_to_setext(self, text: str) -> str:
        """Convert ATX headers to Setext style for h1 and h2."""
        # Convert # Header to Setext style
        text = re.sub(r'^# (.+)$', r'\1\n' + '=' * 50, text, flags=re.MULTILINE)
        # Convert ## Header to Setext style
        text = re.sub(r'^## (.+)$', r'\1\n' + '-' * 50, text, flags=re.MULTILINE)
        return text
    
    def _apply_url_prefix(self, html_text: str) -> str:
        """Apply URL prefix to relative URLs in HTML."""
        url_prefix = self.style_config.config['url_prefix']
        if not url_prefix:
            return html_text
        
        # Ensure URL prefix ends with / for proper joining
        if not url_prefix.endswith('/'):
            url_prefix += '/'
        
        def fix_url(match):
            attr_name = match.group(1)  # 'src' or 'href'
            url = match.group(2)
            
            # Skip if URL is already absolute (has scheme)
            if urlparse(url).scheme:
                return match.group(0)
            
            # Skip if URL starts with # (fragment) or mailto:
            if url.startswith('#') or url.startswith('mailto:'):
                return match.group(0)
            
            # Join the URL prefix with the relative URL
            new_url = urljoin(url_prefix, url)
            return f'{attr_name}="{new_url}"'
        
        # Match src and href attributes with relative URLs
        # This regex matches: src="relative/path" or href="relative/path"
        html_text = re.sub(r'((?:src|href))="([^"]+)"', fix_url, html_text)
        
        return html_text
    
    def _fix_escaped_math_delimiters(self, markdown_text: str) -> str:
        """Fix math delimiters that were escaped by html2text."""
        # Fix escaped inline math: \\( -> \(, \\) -> \)
        markdown_text = re.sub(r'\\\\' + re.escape('('), r'\\(', markdown_text)
        markdown_text = re.sub(r'\\\\' + re.escape(')'), r'\\)', markdown_text)
        
        # Fix escaped block math: \\[ -> \[, \\] -> \]
        markdown_text = re.sub(r'\\\\' + re.escape('['), r'\\[', markdown_text)
        markdown_text = re.sub(r'\\\\' + re.escape(']'), r'\\]', markdown_text)
        
        return markdown_text
    
    def _fix_list_indentation(self, markdown_text: str) -> str:
        """Fix excessive indentation in lists caused by html2text."""
        lines = markdown_text.split('\n')
        fixed_lines = []
        
        for line in lines:
            # Check for top-level list items with 2 spaces at the start
            if re.match(r'^  ([*+-]|\d+\.)\s', line):
                # Remove the first 2 spaces for top-level list items
                fixed_lines.append(line[2:])
            # Check for nested list items with 5 spaces at the start (html2text nested lists)
            elif re.match(r'^     ([*+-]|\d+\.)\s', line):
                # Convert to proper 2-space indentation for nested items
                fixed_lines.append('  ' + line[5:])
            else:
                fixed_lines.append(line)
        
        return '\n'.join(fixed_lines)


class MDConverter:
    """Main converter class that handles both directions."""
    
    def __init__(self, config_path: Optional[str] = None):
        self.style_config = StyleConfig(config_path)
        self.md_to_html = MarkdownToHtmlConverter(self.style_config)
        self.html_to_md = HtmlToMarkdownConverter(self.style_config)
    
    def convert_md_to_html(self, input_text: str) -> str:
        """Convert Markdown to HTML."""
        return self.md_to_html.convert(input_text)
    
    def convert_html_to_md(self, input_text: str) -> str:
        """Convert HTML to Markdown."""
        return self.html_to_md.convert(input_text)
    
    def convert_file(self, input_file: str, output_file: str, direction: str):
        """Convert file from one format to another."""
        input_path = Path(input_file)
        output_path = Path(output_file)
        
        if not input_path.exists():
            print(f"Input file {input_file} does not exist.")
            sys.exit(1)
        
        with open(input_path, 'r', encoding='utf-8') as f:
            input_text = f.read()
        
        if direction == 'md2html':
            output_text = self.convert_md_to_html(input_text)
        elif direction == 'html2md':
            output_text = self.convert_html_to_md(input_text)
        else:
            print(f"Unknown direction: {direction}")
            sys.exit(1)
        
        # Create output directory if it doesn't exist
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(output_text)
        
        print(f"Converted {input_file} -> {output_file}")


def main():
    """Main CLI interface."""
    parser = argparse.ArgumentParser(description='Convert between Markdown and HTML')
    parser.add_argument('input', help='Input file path')
    parser.add_argument('output', help='Output file path')
    parser.add_argument('direction', choices=['md2html', 'html2md'], 
                       help='Conversion direction')
    parser.add_argument('-c', '--config', help='Path to config file')
    parser.add_argument('--stdin', action='store_true', 
                       help='Read from stdin instead of file')
    parser.add_argument('--stdout', action='store_true', 
                       help='Write to stdout instead of file')
    
    args = parser.parse_args()
    
    converter = MDConverter(args.config)
    
    if args.stdin:
        input_text = sys.stdin.read()
        if args.direction == 'md2html':
            output_text = converter.convert_md_to_html(input_text)
        else:
            output_text = converter.convert_html_to_md(input_text)
        
        if args.stdout:
            print(output_text)
        else:
            with open(args.output, 'w', encoding='utf-8') as f:
                f.write(output_text)
    else:
        converter.convert_file(args.input, args.output, args.direction)


if __name__ == '__main__':
    main()