"""
Generate PDF documentation for the Self-Healing Test Automation Agent.
Produces:
  - enterprise-onboarding.pdf
  - technical-guide.pdf

Uses the same fpdf2-based approach as the research PDF generator.
Run: python docs/generate_docs.py
"""

import os
import sys
import io
import re

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8', errors='replace')

from fpdf import FPDF

FONT_REGULAR = "CalibriRegular"
FONT_BOLD = "CalibriBold"
FONT_ITALIC = "CalibriItalic"
FONT_CODE = "ConsolasRegular"

DOCS_DIR = os.path.dirname(os.path.abspath(__file__))


class DocPDF(FPDF):
    def __init__(self, doc_title: str):
        super().__init__()
        self.doc_title = doc_title
        self.set_auto_page_break(auto=True, margin=25)
        font_dir = "C:/Windows/Fonts"
        self.add_font(FONT_REGULAR, "", os.path.join(font_dir, "calibri.ttf"), uni=True)
        self.add_font(FONT_BOLD, "", os.path.join(font_dir, "calibrib.ttf"), uni=True)
        self.add_font(FONT_ITALIC, "", os.path.join(font_dir, "calibrii.ttf"), uni=True)
        self.add_font(FONT_CODE, "", os.path.join(font_dir, "consola.ttf"), uni=True)

    def header(self):
        if self.page_no() > 1:
            self.set_font(FONT_ITALIC, '', 8)
            self.set_text_color(153, 153, 153)
            self.cell(0, 10, f'Self-Healing Test Automation Agent - {self.doc_title}', 0, 0, 'C')
            self.ln(5)
            self.set_draw_color(200, 200, 200)
            self.line(10, 15, self.w - 10, 15)
            self.ln(10)

    def footer(self):
        self.set_y(-15)
        self.set_font(FONT_ITALIC, '', 8)
        self.set_text_color(153, 153, 153)
        self.cell(0, 10, f'Page {self.page_no()}/{{nb}}', 0, 0, 'C')

    def add_title(self, text):
        self.set_font(FONT_BOLD, '', 22)
        self.set_text_color(26, 26, 46)
        self.multi_cell(0, 12, text)
        self.set_draw_color(46, 134, 171)
        self.set_line_width(1)
        self.line(10, self.get_y() + 2, self.w - 10, self.get_y() + 2)
        self.ln(8)

    def add_h2(self, text):
        self.ln(4)
        self.set_font(FONT_BOLD, '', 16)
        self.set_text_color(22, 33, 62)
        self.multi_cell(0, 9, text)
        self.set_draw_color(232, 244, 253)
        self.set_line_width(0.5)
        self.line(10, self.get_y() + 1, self.w - 10, self.get_y() + 1)
        self.ln(5)

    def add_h3(self, text):
        self.ln(3)
        self.set_font(FONT_BOLD, '', 13)
        self.set_text_color(15, 52, 96)
        self.multi_cell(0, 8, text)
        self.ln(3)

    def add_h4(self, text):
        self.ln(2)
        self.set_font(FONT_BOLD, '', 11)
        self.set_text_color(83, 52, 131)
        self.multi_cell(0, 7, text)
        self.ln(2)

    def add_paragraph(self, text):
        self.set_font(FONT_REGULAR, '', 10)
        self.set_text_color(26, 26, 46)
        clean = self.clean_markdown(text)
        self.multi_cell(0, 6, clean)
        self.ln(2)

    def add_bullet(self, text, indent=0):
        self.set_font(FONT_REGULAR, '', 10)
        self.set_text_color(26, 26, 46)
        clean = self.clean_markdown(text)
        self.set_x(10 + indent)
        self.cell(8, 6, chr(8226) + ' ', 0, 0)
        self.multi_cell(0, 6, clean)
        self.ln(1)

    def add_numbered(self, num, text):
        self.set_font(FONT_REGULAR, '', 10)
        self.set_text_color(26, 26, 46)
        clean = self.clean_markdown(text)
        self.cell(8, 6, f'{num}.', 0, 0)
        self.multi_cell(0, 6, clean)
        self.ln(1)

    def add_checkbox(self, text, checked=False):
        self.set_font(FONT_REGULAR, '', 10)
        self.set_text_color(26, 26, 46)
        symbol = '[x]' if checked else '[ ]'
        clean = self.clean_markdown(text)
        self.cell(10, 6, symbol, 0, 0)
        self.multi_cell(0, 6, clean)
        self.ln(1)

    def add_blockquote(self, text):
        self.set_fill_color(232, 244, 253)
        self.set_draw_color(46, 134, 171)
        x = self.get_x()
        y = self.get_y()
        self.set_font(FONT_ITALIC, '', 10)
        self.set_text_color(46, 134, 171)
        clean = self.clean_markdown(text)
        self.set_x(x + 5)
        self.multi_cell(self.w - 30, 6, clean, 0, 'L', True)
        y2 = self.get_y()
        self.set_line_width(1)
        self.line(x + 3, y, x + 3, y2)
        self.ln(3)

    def add_code_block(self, lines):
        self.set_fill_color(30, 30, 30)
        self.set_text_color(204, 204, 204)
        self.set_font(FONT_CODE, '', 7.5)
        for line in lines:
            if len(line) > 110:
                line = line[:107] + '...'
            self.set_x(12)
            self.cell(self.w - 24, 4.8, line, 0, 1, 'L', True)
        self.ln(3)
        self.set_text_color(26, 26, 46)

    def add_hr(self):
        self.ln(3)
        self.set_draw_color(200, 200, 200)
        self.set_line_width(0.3)
        self.line(10, self.get_y(), self.w - 10, self.get_y())
        self.ln(5)

    def add_table(self, rows):
        if not rows:
            return

        num_cols = len(rows[0])
        col_widths = []
        for col_idx in range(num_cols):
            max_len = max(
                len(self.clean_markdown(row[col_idx].strip()))
                for row in rows
                if col_idx < len(row)
            )
            col_widths.append(max(max_len, 10))

        total = sum(col_widths) or 1
        available = self.w - 20
        col_widths = [max((w / total) * available, 18) for w in col_widths]

        total_width = sum(col_widths)
        if total_width > available:
            factor = available / total_width
            col_widths = [w * factor for w in col_widths]

        for row_idx, row in enumerate(rows):
            row_height = 7

            if self.get_y() + row_height > self.h - 25:
                self.add_page()

            y_start = self.get_y()

            for col_idx in range(num_cols):
                cell_text = self.clean_markdown(row[col_idx].strip()) if col_idx < len(row) else ''
                x = 10 + sum(col_widths[:col_idx])
                w = col_widths[col_idx]

                if row_idx == 0:
                    self.set_fill_color(46, 134, 171)
                    self.set_text_color(255, 255, 255)
                    self.set_font(FONT_BOLD, '', 8)
                else:
                    self.set_fill_color(248, 249, 250) if row_idx % 2 == 0 else self.set_fill_color(255, 255, 255)
                    self.set_text_color(26, 26, 46)
                    self.set_font(FONT_REGULAR, '', 8)

                self.set_xy(x, y_start)
                self.cell(w, row_height, cell_text[:60], 0, 0, 'L', True)

            self.ln(row_height)

        self.ln(4)
        self.set_text_color(26, 26, 46)

    def clean_markdown(self, text):
        text = re.sub(r'\*\*([^*]+)\*\*', r'\1', text)
        text = re.sub(r'\*([^*]+)\*', r'\1', text)
        text = re.sub(r'`([^`]+)`', r'\1', text)
        text = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', text)
        text = re.sub(r'!\[([^\]]*)\]\([^)]+\)', r'\1', text)
        return text


def render_markdown_to_pdf(md_content: str, pdf: DocPDF) -> None:
    """Parse markdown content and render to PDF."""
    lines = md_content.split('\n')
    i = 0
    in_code_block = False
    code_lines = []
    in_table = False
    table_rows = []

    def flush_table():
        nonlocal table_rows, in_table
        if table_rows:
            pdf.add_table(table_rows)
            table_rows.clear()
        in_table = False

    def flush_code():
        nonlocal code_lines, in_code_block
        if code_lines:
            pdf.add_code_block(code_lines)
            code_lines.clear()
        in_code_block = False

    while i < len(lines):
        line = lines[i]

        if line.strip().startswith('```'):
            if in_code_block:
                flush_code()
            else:
                if in_table:
                    flush_table()
                in_code_block = True
            i += 1
            continue

        if in_code_block:
            code_lines.append(line)
            i += 1
            continue

        if line.strip().startswith('|') and line.strip().endswith('|'):
            cleaned = re.sub(r'[\|\-\s:]', '', line)
            if not cleaned:
                i += 1
                continue
            in_table = True
            cells = [c.strip() for c in line.split('|') if c.strip()]
            table_rows.append(cells)
            i += 1
            continue
        elif in_table:
            flush_table()

        if line.startswith('# ') and not line.startswith('## '):
            pdf.add_title(re.sub(r'^# ', '', line))
        elif line.startswith('## ') and not line.startswith('### '):
            pdf.add_h2(re.sub(r'^## ', '', line))
        elif line.startswith('### ') and not line.startswith('#### '):
            pdf.add_h3(re.sub(r'^### ', '', line))
        elif line.startswith('#### '):
            pdf.add_h4(re.sub(r'^#### ', '', line))
        elif line.strip() == '---':
            pdf.add_hr()
        elif line.startswith('> '):
            pdf.add_blockquote(re.sub(r'^> ', '', line))
        elif re.match(r'^- \[( |x)\] ', line):
            m = re.match(r'^- \[( |x)\] (.+)', line)
            pdf.add_checkbox(m.group(2), m.group(1) == 'x')
        elif re.match(r'^\d+\. ', line):
            m = re.match(r'^(\d+)\. (.+)', line)
            pdf.add_numbered(m.group(1), m.group(2))
        elif line.startswith('  - ') or line.startswith('    - '):
            indent = 8 if line.startswith('    - ') else 4
            pdf.add_bullet(line.strip()[2:], indent=indent)
        elif line.startswith('- '):
            pdf.add_bullet(line[2:])
        elif line.strip() == '':
            pdf.ln(2)
        else:
            pdf.add_paragraph(line)

        i += 1

    if in_table:
        flush_table()
    if in_code_block:
        flush_code()


def generate_pdf(md_path: str, output_path: str, doc_title: str) -> str:
    """Generate a PDF from a markdown file."""
    print(f"[PDF] Generating: {os.path.basename(output_path)}")

    with open(md_path, 'r', encoding='utf-8') as f:
        content = f.read()

    pdf = DocPDF(doc_title)
    pdf.alias_nb_pages()
    pdf.add_page()
    render_markdown_to_pdf(content, pdf)
    pdf.output(output_path)

    print(f"[OK]  Saved: {output_path}")
    return output_path


def main():
    docs = [
        {
            "md": os.path.join(DOCS_DIR, "enterprise-onboarding.md"),
            "pdf": os.path.join(DOCS_DIR, "enterprise-onboarding.pdf"),
            "title": "Enterprise Onboarding Guide",
        },
        {
            "md": os.path.join(DOCS_DIR, "technical-guide.md"),
            "pdf": os.path.join(DOCS_DIR, "technical-guide.pdf"),
            "title": "Technical Guide",
        },
    ]

    print("\n[DOCS] Self-Healing Agent PDF Generator")
    print("=" * 50)

    for doc in docs:
        if not os.path.exists(doc["md"]):
            print(f"[SKIP] Not found: {doc['md']}")
            continue
        try:
            generate_pdf(doc["md"], doc["pdf"], doc["title"])
        except Exception as e:
            print(f"[ERROR] Failed to generate {doc['pdf']}: {e}")

    print("\n[DONE] PDF generation complete!")
    print(f"[DIR]  {DOCS_DIR}")


if __name__ == "__main__":
    main()
