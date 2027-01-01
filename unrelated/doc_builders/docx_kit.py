"""Small python-docx helper used by build_docs.py.

Inline markup in text: **bold**, *italic*, `code`, ^{superscript}, _{subscript}.
"""
import re

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ACCENT = RGBColor(0x1F, 0x4E, 0xA8)
MUTED = RGBColor(0x5B, 0x63, 0x75)
CODE_FILL = "F2F4F8"
HEADER_FILL = "DCE6F7"

# *italic* only opens after a non-word character, so "x*" (as in x-star) stays literal
_TOKEN = re.compile(r"(\*\*.+?\*\*|(?<![\w*])\*(?=\w)[^*]+?(?<=[\w.)])\*(?!\w)|`[^`]+`"
                    r"|\^\{[^}]*\}|_\{[^}]*\})")


def _set_font(rpr_owner, name):
    """Set a font on a style/run and drop theme fonts that would override it."""
    rpr = rpr_owner.get_or_add_rPr()
    fonts = rpr.find(qn("w:rFonts"))
    if fonts is None:
        fonts = OxmlElement("w:rFonts")
        rpr.insert(0, fonts)
    for attr in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        fonts.attrib.pop(qn(attr), None)
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        fonts.set(qn(attr), name)


def _shade(element_pr, fill):
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    element_pr.append(shd)


def _roman(n):
    out = ""
    for value, sym in ((10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        while n >= value:
            out += sym
            n -= value
    return out


class Doc:
    def __init__(self, font="Calibri", size=11, margins_cm=(2.2, 2.2, 2.2, 2.2),
                 heading_sizes=(15, 12.5, 11), mono="Consolas", math_font="Cambria Math",
                 roman_tables=False):
        self.d = Document()
        self.roman_tables = roman_tables
        self.font, self.size, self.mono, self.math_font = font, size, mono, math_font
        self.tables = 0
        self.figures = 0
        sec = self.d.sections[0]
        sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)   # A4
        sec.top_margin, sec.bottom_margin, sec.left_margin, sec.right_margin = map(
            Cm, margins_cm)
        normal = self.d.styles["Normal"]
        normal.font.size = Pt(size)
        _set_font(normal.element, font)
        pf = normal.paragraph_format
        pf.space_after = Pt(size * 0.45)
        pf.line_spacing = 1.08
        for level, hsize in enumerate(heading_sizes, 1):
            st = self.d.styles[f"Heading {level}"]
            _set_font(st.element, font)
            st.font.size = Pt(hsize)
            st.font.bold = True
            st.font.italic = False
            st.font.color.rgb = ACCENT if level < 3 else RGBColor(0x22, 0x28, 0x36)
            st.paragraph_format.space_before = Pt(hsize * (0.9 if level == 1 else 0.7))
            st.paragraph_format.space_after = Pt(hsize * 0.3)
            st.paragraph_format.keep_with_next = True

    # ---- text ----------------------------------------------------------------
    def runs(self, par, text, size=None, bold=None, italic=None, colour=None, font=None):
        for part in _TOKEN.split(text):
            if not part:
                continue
            kw = {}
            if part.startswith("**") and part.endswith("**") and len(part) > 4:
                self.runs(par, part[2:-2], size, True, italic, colour, font)
                continue
            if (part.startswith("*") and part.endswith("*") and len(part) > 2
                    and not part.startswith("**")):
                self.runs(par, part[1:-1], size, bold, True, colour, font)
                continue
            if part.startswith("`") and part.endswith("`"):
                part, kw = part[1:-1], {"mono": True}
            elif part.startswith("^{"):
                part, kw = part[2:-1], {"sup": True}
            elif part.startswith("_{"):
                part, kw = part[2:-1], {"sub": True}
            run = par.add_run(part)
            if bold:
                run.bold = True
            if italic:
                run.italic = True
            if kw.get("mono"):
                _set_font(run._r, self.mono)
                run.font.size = Pt((size or self.size) - 1)
            elif font:
                _set_font(run._r, font)
            if kw.get("sup"):
                run.font.superscript = True
            if kw.get("sub"):
                run.font.subscript = True
            if size and not kw.get("mono"):
                run.font.size = Pt(size)
            if colour is not None:
                run.font.color.rgb = colour
        return par

    def p(self, text="", align=None, size=None, bold=None, italic=None, colour=None,
          space_after=None, keep=False, indent_cm=None):
        par = self.d.add_paragraph()
        self.runs(par, text, size=size, bold=bold, italic=italic, colour=colour)
        if align == "center":
            par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif align == "justify":
            par.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        elif align == "right":
            par.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        if space_after is not None:
            par.paragraph_format.space_after = Pt(space_after)
        if keep:
            par.paragraph_format.keep_with_next = True
        if indent_cm:
            par.paragraph_format.left_indent = Cm(indent_cm)
        return par

    def heading(self, text, level):
        par = self.d.add_heading("", level=level)
        return self.runs(par, text)

    def h1(self, text):
        return self.heading(text, 1)

    def h2(self, text):
        return self.heading(text, 2)

    def h3(self, text):
        return self.heading(text, 3)

    def math(self, text, size=None):
        """A centred display formula in the math font."""
        par = self.d.add_paragraph()
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        par.paragraph_format.space_before = Pt(2)
        par.paragraph_format.space_after = Pt(6)
        self.runs(par, text, size=size, font=self.math_font)
        return par

    def code(self, lines, size=None):
        size = size or self.size - 2
        rows = lines.strip("\n").split("\n")
        for k, line in enumerate(rows):
            par = self.d.add_paragraph()
            pf = par.paragraph_format
            pf.space_before = Pt(4 if k == 0 else 0)
            pf.space_after = Pt(6 if k == len(rows) - 1 else 0)
            pf.line_spacing = 1.0
            pf.left_indent = Cm(0.3)
            pf.keep_with_next = k < len(rows) - 1
            pf.keep_together = True
            run = par.add_run(line if line else " ")
            _set_font(run._r, self.mono)
            run.font.size = Pt(size)
            _shade(par._p.get_or_add_pPr(), CODE_FILL)

    def bullets(self, items, numbered=False, size=None):
        style = "List Number" if numbered else "List Bullet"
        for item in items:
            par = self.d.add_paragraph(style=style)
            self.runs(par, item, size=size)
            par.paragraph_format.space_after = Pt(2)

    # ---- tables and figures --------------------------------------------------
    def table(self, header, rows, widths_cm, size=None, align=None, caption=None,
              bold_first_col=False, cell_margin_cm=None):
        size = size or self.size - 1.5
        if caption:
            self.tables += 1
            label = _roman(self.tables) if self.roman_tables else str(self.tables)
            cap = self.p(f"**Table {label}.** {caption}", size=size, keep=True,
                         space_after=3)
            cap.paragraph_format.space_before = Pt(4)
        t = self.d.add_table(rows=1, cols=len(header))
        t.style = self.d.styles["Table Grid"]
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        if cell_margin_cm is not None:
            mar = OxmlElement("w:tblCellMar")
            for side in ("left", "right"):
                el = OxmlElement(f"w:{side}")
                el.set(qn("w:w"), str(int(cell_margin_cm * 567)))
                el.set(qn("w:type"), "dxa")
                mar.append(el)
            t._tbl.tblPr.append(mar)
        align = align or ["left"] + ["right"] * (len(header) - 1)
        amap = {"left": WD_ALIGN_PARAGRAPH.LEFT, "right": WD_ALIGN_PARAGRAPH.RIGHT,
                "center": WD_ALIGN_PARAGRAPH.CENTER}

        def fill(cells, values, head=False):
            for k, (cell, value) in enumerate(zip(cells, values)):
                cell.width = Cm(widths_cm[k])
                par = cell.paragraphs[0]
                par.paragraph_format.space_after = Pt(0)
                par.paragraph_format.line_spacing = 1.0
                par.alignment = amap["center" if head else align[k]]
                self.runs(par, str(value), size=size,
                          bold=head or (bold_first_col and k == 0))

        fill(t.rows[0].cells, header, head=True)
        for row in rows:
            fill(t.add_row().cells, row)
        for row in t.rows[:-1]:       # keep the whole table on one page
            for cell in row.cells:
                for par in cell.paragraphs:
                    par.paragraph_format.keep_with_next = True
        for row in t.rows:            # keep rows on one page and repeat the header
            trpr = row._tr.get_or_add_trPr()
            cant = OxmlElement("w:cantSplit")
            trpr.append(cant)
        hdr = OxmlElement("w:tblHeader")
        t.rows[0]._tr.get_or_add_trPr().append(hdr)
        after = self.d.add_paragraph()
        after.paragraph_format.space_after = Pt(2)
        return t

    def figure(self, path, width_cm, caption=None, size=None):
        par = self.d.add_paragraph()
        par.alignment = WD_ALIGN_PARAGRAPH.CENTER
        par.paragraph_format.keep_with_next = bool(caption)
        par.paragraph_format.space_after = Pt(2)
        par.add_run().add_picture(path, width=Cm(width_cm))
        if caption:
            self.figures += 1
            cap = self.p(f"**Figure {self.figures}.** {caption}", align="center",
                         size=size or self.size - 1.5, colour=MUTED, space_after=8)
            return cap
        return par

    # ---- page furniture ------------------------------------------------------
    def page_break(self):
        self.d.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    def two_columns(self, space_cm=0.6):
        sec = self.d.add_section(WD_SECTION.CONTINUOUS)
        cols = sec._sectPr.find(qn("w:cols"))
        if cols is None:
            cols = OxmlElement("w:cols")
            sec._sectPr.append(cols)
        cols.set(qn("w:num"), "2")
        cols.set(qn("w:space"), str(int(space_cm * 567)))
        return sec

    def end_columns(self):
        """Close a multi-column section so Word balances the last page's columns."""
        return self.one_column()

    def one_column(self):
        """Continue on the same page in one full-width column (e.g. for a wide table)."""
        sec = self.d.add_section(WD_SECTION.CONTINUOUS)
        cols = sec._sectPr.find(qn("w:cols"))
        if cols is not None:
            cols.set(qn("w:num"), "1")
        return sec

    def header_footer(self, header_text, footer_text):
        first, *rest = self.d.sections
        for sec in rest:
            sec.header.is_linked_to_previous = True
            sec.footer.is_linked_to_previous = True
        for sec in (first,):
            hp = sec.header.paragraphs[0]
            hp.text = ""
            self.runs(hp, header_text, size=8.5, colour=MUTED)
            hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            fp = sec.footer.paragraphs[0]
            fp.text = ""
            self.runs(fp, footer_text + "   ·   Page ", size=8.5, colour=MUTED)
            for instr, tail in (("PAGE", " of "), ("NUMPAGES", "")):
                fld = OxmlElement("w:fldSimple")
                fld.set(qn("w:instr"), instr)
                r = OxmlElement("w:r")
                rpr = OxmlElement("w:rPr")            # match the footer text's size/colour
                for tag, val in (("w:color", "5B6375"), ("w:sz", "17")):
                    el = OxmlElement(tag)
                    el.set(qn("w:val"), val)
                    rpr.append(el)
                r.append(rpr)
                t = OxmlElement("w:t")
                t.text = "1"
                r.append(t)
                fld.append(r)
                fp._p.append(fld)
                if tail:
                    self.runs(fp, tail, size=8.5, colour=MUTED)
            fp.alignment = WD_ALIGN_PARAGRAPH.CENTER

    def save(self, path):
        self.d.core_properties.author = "Syed Mawahid, Naheel Muhammad Siddiqui, Muhammad Sohaib"
        self.d.save(path)
