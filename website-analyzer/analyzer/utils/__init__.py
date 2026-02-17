import re
from typing import List

from bs4 import BeautifulSoup
from bs4.element import NavigableString, Tag


def html_to_markdown(html: str, title: str | None = None) -> str:
    soup = BeautifulSoup(html, 'html.parser')
    for tag in soup(['script', 'style', 'noscript', 'svg', 'canvas']):
        tag.decompose()

    body = soup.body or soup

    def normalize_inline(text: str) -> str:
        return re.sub(r'\s+', ' ', text).strip()

    def attr_to_str(value) -> str:
        if value is None:
            return ''
        if isinstance(value, list):
            return ' '.join([str(item) for item in value])
        return str(value)

    def render_inline_children(tag: Tag) -> str:
        parts: List[str] = []
        for child in tag.children:
            part = render_inline(child)
            if part:
                parts.append(part)
        return normalize_inline(''.join(parts))

    def render_inline(node) -> str:
        if isinstance(node, NavigableString):
            return str(node)
        if not isinstance(node, Tag):
            return ''
        name = node.name.lower()
        if name in ['strong', 'b']:
            return f"**{render_inline_children(node)}**"
        if name in ['em', 'i']:
            return f"*{render_inline_children(node)}*"
        if name == 'code':
            return f"`{node.get_text(strip=True)}`"
        if name == 'a':
            href = attr_to_str(node.get('href'))
            text = render_inline_children(node) or href
            return f"[{text}]({href})" if href else text
        if name == 'img':
            alt = attr_to_str(node.get('alt'))
            src = attr_to_str(node.get('src'))
            return f"![{alt}]({src})" if src else alt
        if name == 'br':
            return "  \n"
        return render_inline_children(node)

    def render_table(table: Tag) -> str:
        rows = []
        for row in table.find_all('tr'):
            cells = row.find_all(['th', 'td'])
            if not cells:
                continue
            row_text = [normalize_inline(render_inline_children(cell)) for cell in cells]
            rows.append(row_text)
        if not rows:
            return ''
        header = rows[0]
        col_count = len(header)
        normalized_rows = []
        for row in rows:
            if len(row) < col_count:
                row = row + [''] * (col_count - len(row))
            normalized_rows.append(row)
        lines = [
            "| " + " | ".join(header) + " |",
            "| " + " | ".join(["---"] * col_count) + " |"
        ]
        for row in normalized_rows[1:]:
            lines.append("| " + " | ".join(row) + " |")
        return "\n".join(lines) + "\n\n"

    def render_list(list_tag: Tag, ordered: bool, indent: int) -> str:
        lines = []
        index = 1
        for li in list_tag.find_all('li', recursive=False):
            item_text = render_list_item(li, indent + 1)
            if not item_text.strip():
                continue
            item_lines = item_text.splitlines()
            prefix = f"{index}. " if ordered else "- "
            base_indent = "  " * indent
            lines.append(base_indent + prefix + item_lines[0])
            for line in item_lines[1:]:
                lines.append(base_indent + "  " + line)
            index += 1
        return "\n".join(lines) + "\n\n"

    def render_list_item(li: Tag, indent: int) -> str:
        parts = []
        inline_parts: List[str] = []
        for child in li.children:
            if isinstance(child, NavigableString):
                inline_parts.append(str(child))
                continue
            if not isinstance(child, Tag):
                continue
            name = child.name.lower()
            if name in ['ul', 'ol']:
                if inline_parts:
                    parts.append(normalize_inline(''.join(inline_parts)))
                    inline_parts = []
                parts.append(render_list(child, ordered=(name == 'ol'), indent=indent))
                continue
            if name in ['p', 'div', 'section', 'article', 'pre', 'blockquote', 'table', 'figure']:
                if inline_parts:
                    parts.append(normalize_inline(''.join(inline_parts)))
                    inline_parts = []
                block_content = render_block(child, indent).strip()
                if block_content:
                    parts.append(block_content)
                continue
            inline_parts.append(render_inline(child))
        if inline_parts:
            parts.append(normalize_inline(''.join(inline_parts)))
        return "\n".join([p for p in parts if p])

    def render_block(node, indent: int = 0) -> str:
        if isinstance(node, NavigableString):
            text = normalize_inline(str(node))
            return f"{text}\n\n" if text else ''
        if not isinstance(node, Tag):
            return ''
        name = node.name.lower()
        if name in ['h1', 'h2', 'h3', 'h4', 'h5', 'h6']:
            level = int(name[1])
            text = render_inline_children(node)
            return f"{'#' * level} {text}\n\n" if text else ''
        if name == 'p':
            text = render_inline_children(node)
            return f"{text}\n\n" if text else ''
        if name == 'pre':
            code_text = node.get_text("\n", strip=False).strip("\n")
            return f"```\n{code_text}\n```\n\n" if code_text else ''
        if name == 'blockquote':
            content = render_blocks(node, indent).strip()
            if not content:
                return ''
            quoted = "\n".join([f"> {line}" if line else ">" for line in content.splitlines()])
            return f"{quoted}\n\n"
        if name == 'ul':
            return render_list(node, ordered=False, indent=indent)
        if name == 'ol':
            return render_list(node, ordered=True, indent=indent)
        if name == 'table':
            return render_table(node)
        if name == 'hr':
            return "---\n\n"
        if name in ['img', 'a', 'strong', 'em', 'code', 'span']:
            text = normalize_inline(render_inline(node))
            return f"{text}\n\n" if text else ''
        return render_blocks(node, indent)

    def render_blocks(tag: Tag, indent: int = 0) -> str:
        parts = []
        for child in tag.children:
            part = render_block(child, indent)
            if part:
                parts.append(part)
        return ''.join(parts)

    content = render_blocks(body).strip()
    md_parts = []
    page_title = title or (soup.title.string.strip() if soup.title and soup.title.string else None)
    if page_title:
        md_parts.append(f"# {page_title}")
    if content:
        md_parts.append(content)
    return "\n\n".join(md_parts).strip() + "\n"
