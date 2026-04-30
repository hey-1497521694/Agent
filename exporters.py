"""Markdown 内容导出为 TXT、DOCX、PPTX。"""

from __future__ import annotations

import io
import re
from typing import List, Tuple


def markdown_to_txt_bytes(markdown_text: str) -> bytes:
    return markdown_text.encode("utf-8")


def markdown_to_docx_bytes(markdown_text: str, title: str = "毕业设计材料") -> bytes:
    from docx import Document
    from docx.shared import Pt
    from docx.oxml.ns import qn

    doc = Document()
    styles = doc.styles
    styles["Normal"].font.name = "宋体"
    styles["Normal"]._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
    styles["Normal"].font.size = Pt(11)

    doc.add_heading(title, level=0)

    lines = markdown_text.splitlines()
    in_code = False
    code_buf: List[str] = []

    def flush_code():
        nonlocal code_buf
        if code_buf:
            p = doc.add_paragraph()
            run = p.add_run("\n".join(code_buf))
            run.font.name = "Consolas"
            run.font.size = Pt(9)
            code_buf = []

    for raw in lines:
        line = raw.rstrip()
        if line.strip().startswith("```"):
            if in_code:
                flush_code()
                in_code = False
            else:
                in_code = True
            continue
        if in_code:
            code_buf.append(line)
            continue

        if not line.strip():
            continue

        if line.startswith("# "):
            doc.add_heading(line[2:].strip(), level=1)
        elif line.startswith("## "):
            doc.add_heading(line[3:].strip(), level=2)
        elif line.startswith("### "):
            doc.add_heading(line[4:].strip(), level=3)
        elif line.startswith("#### "):
            doc.add_heading(line[5:].strip(), level=4)
        elif line.startswith(('- ', '* ')):
            doc.add_paragraph(line[2:].strip(), style="List Bullet")
        elif re.match(r"^\d+[\.、]\s*", line):
            doc.add_paragraph(line, style="List Number")
        else:
            # Markdown 加粗符号简单清理
            line = line.replace("**", "")
            doc.add_paragraph(line)

    flush_code()
    bio = io.BytesIO()
    doc.save(bio)
    bio.seek(0)
    return bio.getvalue()


def split_slides_from_markdown(markdown_text: str) -> List[Tuple[str, List[str], str]]:
    """从 PPT 大纲 Markdown 中粗略解析幻灯片。"""
    pattern = re.compile(r"^#{1,3}\s*(第\s*\d+\s*页[:：].*)$", re.M)
    matches = list(pattern.finditer(markdown_text))

    slides: List[Tuple[str, List[str], str]] = []
    if matches:
        for i, m in enumerate(matches):
            start = m.end()
            end = matches[i + 1].start() if i + 1 < len(matches) else len(markdown_text)
            title = m.group(1).strip()
            body = markdown_text[start:end].strip()
            bullets = []
            speaker = ""
            for line in body.splitlines():
                s = line.strip().lstrip("-*").strip()
                if not s:
                    continue
                if "讲稿" in s:
                    speaker += s + "\n"
                elif len(s) < 80:
                    bullets.append(s)
                elif len(bullets) < 4:
                    bullets.append(s[:75] + "……")
            slides.append((title, bullets[:6], speaker.strip()))
    else:
        # 没有标准页码时，按二级标题切分
        headings = re.finditer(r"^##\s+(.+)$", markdown_text, re.M)
        positions = list(headings)
        for i, m in enumerate(positions[:12]):
            start = m.end()
            end = positions[i + 1].start() if i + 1 < len(positions) else len(markdown_text)
            title = m.group(1).strip()
            body = markdown_text[start:end].strip()
            bullets = [x.strip(" -*") for x in body.splitlines() if x.strip()][:6]
            slides.append((title, bullets, ""))

    if not slides:
        slides = [("毕业设计答辩", ["研究背景", "系统设计", "功能实现", "系统测试", "总结展望"], "")]
    return slides[:15]


def markdown_to_pptx_bytes(markdown_text: str, project_title: str = "毕业设计答辩", theme_color: str = "033E7C") -> bytes:
    from pptx import Presentation
    from pptx.util import Inches, Pt
    from pptx.dml.color import RGBColor
    from pptx.enum.text import PP_ALIGN

    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    color = RGBColor(int(theme_color[0:2], 16), int(theme_color[2:4], 16), int(theme_color[4:6], 16))

    # 封面
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    title_box = slide.shapes.add_textbox(Inches(1.0), Inches(2.2), Inches(11.3), Inches(1.2))
    tf = title_box.text_frame
    p = tf.paragraphs[0]
    p.text = project_title
    p.alignment = PP_ALIGN.CENTER
    p.runs[0].font.size = Pt(34)
    p.runs[0].font.bold = True
    p.runs[0].font.name = "Microsoft YaHei"
    p.runs[0].font.color.rgb = color

    sub = slide.shapes.add_textbox(Inches(1.0), Inches(3.5), Inches(11.3), Inches(0.6))
    p2 = sub.text_frame.paragraphs[0]
    p2.text = "毕业设计答辩"
    p2.alignment = PP_ALIGN.CENTER
    p2.runs[0].font.size = Pt(20)
    p2.runs[0].font.name = "Microsoft YaHei"

    line = slide.shapes.add_shape(1, Inches(0), Inches(6.95), Inches(13.333), Inches(0.08))
    line.fill.solid()
    line.fill.fore_color.rgb = color
    line.line.color.rgb = color

    for idx, (title, bullets, notes) in enumerate(split_slides_from_markdown(markdown_text), start=1):
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        # 顶部标题栏
        bar = slide.shapes.add_shape(1, Inches(0), Inches(0), Inches(13.333), Inches(0.65))
        bar.fill.solid()
        bar.fill.fore_color.rgb = color
        bar.line.color.rgb = color

        tb = slide.shapes.add_textbox(Inches(0.55), Inches(0.12), Inches(12.2), Inches(0.5))
        p = tb.text_frame.paragraphs[0]
        p.text = title
        p.runs[0].font.name = "Microsoft YaHei"
        p.runs[0].font.size = Pt(20)
        p.runs[0].font.bold = True
        p.runs[0].font.color.rgb = RGBColor(255, 255, 255)

        content = slide.shapes.add_textbox(Inches(0.9), Inches(1.25), Inches(11.6), Inches(4.8))
        tf = content.text_frame
        tf.word_wrap = True
        if not bullets:
            bullets = ["页面内容待补充"]
        for j, bullet in enumerate(bullets[:6]):
            para = tf.paragraphs[0] if j == 0 else tf.add_paragraph()
            para.text = bullet.replace("**", "")
            para.level = 0
            para.font.name = "Microsoft YaHei"
            para.font.size = Pt(20 if j == 0 else 18)

        footer = slide.shapes.add_textbox(Inches(11.8), Inches(6.85), Inches(1.0), Inches(0.3))
        pf = footer.text_frame.paragraphs[0]
        pf.text = str(idx)
        pf.alignment = PP_ALIGN.RIGHT
        pf.runs[0].font.size = Pt(10)
        pf.runs[0].font.color.rgb = color

        if notes:
            notes_slide = slide.notes_slide
            notes_text = notes_slide.notes_text_frame
            notes_text.text = notes

    bio = io.BytesIO()
    prs.save(bio)
    bio.seek(0)
    return bio.getvalue()
