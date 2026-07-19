from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm, cm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT, TA_JUSTIFY
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, PageBreak, KeepTogether
)
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Polygon
from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.graphics.charts.piecharts import Pie
from reportlab.graphics import renderPDF
from reportlab.pdfgen import canvas as pdfcanvas
from reportlab.platypus import Flowable
import datetime

# ── Colour palette (Japandi) ───────────────────────────────────────────────
BG        = colors.HexColor("#F4F0E8")
INK       = colors.HexColor("#2B2825")
INK2      = colors.HexColor("#6B6560")
INK3      = colors.HexColor("#A09890")
SAGE      = colors.HexColor("#7A8C7A")
CLAY      = colors.HexColor("#B5826A")
STONE     = colors.HexColor("#9A9488")
POS_C     = colors.HexColor("#6E9E84")
NEG_C     = colors.HexColor("#B5726A")
NEU_C     = colors.HexColor("#8A8EA8")
WHITE     = colors.white
BORDER    = colors.HexColor("#DDD9D0")
PANEL     = colors.HexColor("#FDFBF8")

W, H = A4  # 595.27 x 841.89 pt

# ── Canvas callbacks (header / footer) ────────────────────────────────────
def on_page(canv, doc):
    canv.saveState()
    # thin top rule
    canv.setStrokeColor(BORDER)
    canv.setLineWidth(0.5)
    # footer
    canv.setFont("Helvetica", 7)
    canv.setFillColor(INK3)
    canv.drawString(2*cm, 1.2*cm, "BrandVoice  ·  Sentiment Intelligence Report  ·  2026")
    canv.drawRightString(W - 2*cm, 1.2*cm, f"Page {doc.page}")
    canv.restoreState()

def on_first_page(canv, doc):
    # full-bleed warm background on cover
    canv.saveState()
    canv.setFillColor(BG)
    canv.rect(0, 0, W, H, fill=1, stroke=0)
    # sage left bar
    canv.setFillColor(SAGE)
    canv.rect(0, 0, 8*mm, H, fill=1, stroke=0)
    canv.restoreState()

def on_later_page(canv, doc):
    canv.saveState()
    canv.setFillColor(BG)
    canv.rect(0, 0, W, H, fill=1, stroke=0)
    # thin sage left strip
    canv.setFillColor(SAGE)
    canv.rect(0, 0, 3*mm, H, fill=1, stroke=0)
    on_page(canv, doc)
    canv.restoreState()

# ── Styles ─────────────────────────────────────────────────────────────────
def make_styles():
    base = getSampleStyleSheet()
    s = {}

    s['cover_brand'] = ParagraphStyle('cover_brand',
        fontName='Helvetica', fontSize=11, textColor=SAGE,
        spaceAfter=4, letterSpacing=3, alignment=TA_LEFT)

    s['cover_title'] = ParagraphStyle('cover_title',
        fontName='Helvetica-Bold', fontSize=38, textColor=INK,
        leading=44, spaceAfter=6, alignment=TA_LEFT)

    s['cover_subtitle'] = ParagraphStyle('cover_subtitle',
        fontName='Helvetica', fontSize=14, textColor=INK2,
        spaceAfter=4, alignment=TA_LEFT)

    s['cover_meta'] = ParagraphStyle('cover_meta',
        fontName='Helvetica', fontSize=9, textColor=INK3,
        spaceAfter=2, alignment=TA_LEFT)

    s['section_label'] = ParagraphStyle('section_label',
        fontName='Helvetica', fontSize=8, textColor=SAGE,
        spaceAfter=4, letterSpacing=2, alignment=TA_LEFT)

    s['h1'] = ParagraphStyle('h1',
        fontName='Helvetica-Bold', fontSize=20, textColor=INK,
        spaceBefore=18, spaceAfter=8, leading=24, alignment=TA_LEFT)

    s['h2'] = ParagraphStyle('h2',
        fontName='Helvetica-Bold', fontSize=13, textColor=INK,
        spaceBefore=14, spaceAfter=6, leading=17, alignment=TA_LEFT)

    s['body'] = ParagraphStyle('body',
        fontName='Helvetica', fontSize=10, textColor=INK2,
        spaceAfter=8, leading=16, alignment=TA_JUSTIFY)

    s['body_sm'] = ParagraphStyle('body_sm',
        fontName='Helvetica', fontSize=9, textColor=INK3,
        spaceAfter=6, leading=14)

    s['bullet'] = ParagraphStyle('bullet',
        fontName='Helvetica', fontSize=10, textColor=INK2,
        spaceAfter=4, leading=15, leftIndent=16, bulletIndent=4)

    s['table_head'] = ParagraphStyle('table_head',
        fontName='Helvetica-Bold', fontSize=8, textColor=INK3,
        alignment=TA_LEFT, letterSpacing=1)

    s['caption'] = ParagraphStyle('caption',
        fontName='Helvetica', fontSize=8, textColor=INK3,
        spaceAfter=12, alignment=TA_CENTER, leading=11)

    s['highlight'] = ParagraphStyle('highlight',
        fontName='Helvetica-Bold', fontSize=10, textColor=SAGE,
        spaceAfter=6, leading=15)

    s['code'] = ParagraphStyle('code',
        fontName='Courier', fontSize=9, textColor=INK,
        spaceAfter=6, leading=14, backColor=PANEL,
        borderPadding=(4, 8, 4, 8))

    return s

# ── Helper: horizontal rule ────────────────────────────────────────────────
def rule(color=BORDER, thickness=0.5):
    return HRFlowable(width="100%", thickness=thickness, color=color, spaceAfter=10, spaceBefore=4)

# ── Helper: KPI table ──────────────────────────────────────────────────────
def kpi_table(items):
    """items = [(value, label, color), ...]"""
    data = [[Paragraph(f'<font size="22" color="{c.hexval()}">{v}</font>', ParagraphStyle('kv', fontName='Helvetica-Bold', alignment=TA_CENTER)),
             Paragraph(f'<font size="8" color="{INK3.hexval()}">{l.upper()}</font>', ParagraphStyle('kl', fontName='Helvetica', alignment=TA_CENTER, letterSpacing=1))]
            for v, l, c in items]
    # Transpose: one row per KPI but display as columns
    row_vals  = [Paragraph(f'<font size="20" color="{c.hexval()}"><b>{v}</b></font>',
                            ParagraphStyle('kv', fontName='Helvetica-Bold', alignment=TA_CENTER))
                 for v, l, c in items]
    row_lbls  = [Paragraph(f'<font size="7.5" color="{INK3.hexval()}">{l.upper()}</font>',
                            ParagraphStyle('kl', fontName='Helvetica', alignment=TA_CENTER, letterSpacing=0.8))
                 for v, l, c in items]
    col_w = (W - 4*cm) / len(items)
    t = Table([row_vals, row_lbls], colWidths=[col_w]*len(items), rowHeights=[28, 16])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), PANEL),
        ('BOX', (0,0), (-1,-1), 0.5, BORDER),
        ('INNERGRID', (0,0), (-1,-1), 0.3, BORDER),
        ('TOPPADDING', (0,0), (-1,-1), 10),
        ('BOTTOMPADDING', (0,0), (-1,-1), 8),
        ('LEFTPADDING', (0,0), (-1,-1), 6),
        ('RIGHTPADDING', (0,0), (-1,-1), 6),
        ('ROUNDEDCORNERS', [6]),
    ]))
    return t

# ── Helper: mini bar chart drawing ────────────────────────────────────────
def bar_drawing(labels, values, bar_colors, dw=380, dh=160, title=""):
    d = Drawing(dw, dh)
    n = len(labels)
    margin_l, margin_b, margin_r, margin_t = 60, 30, 20, 20
    chart_w = dw - margin_l - margin_r
    chart_h = dh - margin_b - margin_t
    max_v = max(values) if values else 1
    bar_w = chart_w / n * 0.55
    gap   = chart_w / n

    # background
    d.add(Rect(0, 0, dw, dh, fillColor=PANEL, strokeColor=None))

    # grid lines
    for i in range(5):
        y = margin_b + chart_h * i / 4
        d.add(Line(margin_l, y, margin_l + chart_w, y,
                   strokeColor=BORDER, strokeWidth=0.4))
        val_label = str(int(max_v * i / 4))
        d.add(String(margin_l - 4, y - 3, val_label,
                     fontSize=7, fillColor=INK3.hexval(), textAnchor='end'))

    for i, (lbl, val, col) in enumerate(zip(labels, values, bar_colors)):
        x = margin_l + i * gap + gap/2 - bar_w/2
        bar_h = chart_h * val / max_v if max_v else 0
        d.add(Rect(x, margin_b, bar_w, bar_h,
                   fillColor=colors.HexColor(col), strokeColor=None, rx=3, ry=3))
        # label
        d.add(String(x + bar_w/2, margin_b - 12, lbl,
                     fontSize=7.5, fillColor=INK2.hexval(), textAnchor='middle'))
        # value on top
        d.add(String(x + bar_w/2, margin_b + bar_h + 3, str(val),
                     fontSize=7, fillColor=INK.hexval(), textAnchor='middle'))

    if title:
        d.add(String(margin_l, dh - 12, title,
                     fontSize=8, fillColor=INK3.hexval(), fontName='Helvetica'))
    return d

# ── Helper: pie drawing ────────────────────────────────────────────────────
def pie_drawing(labels, values, pie_colors, dw=200, dh=160):
    d = Drawing(dw, dh)
    d.add(Rect(0, 0, dw, dh, fillColor=PANEL, strokeColor=None))
    pie = Pie()
    pie.x, pie.y = 30, 20
    pie.width = pie.height = dh - 40
    pie.data = values
    pie.labels = [f"{l}\n{v}" for l, v in zip(labels, values)]
    pie.sideLabels = 1
    pie.sideLabelsOffset = 0.08
    for i, col in enumerate(pie_colors):
        pie.slices[i].fillColor = colors.HexColor(col)
        pie.slices[i].strokeColor = WHITE
        pie.slices[i].strokeWidth = 1.5
    pie.slices.labelRadius = 1.25
    pie.slices.fontSize = 7
    pie.slices.fontColor = INK2
    d.add(pie)
    return d

# ── BUILD REPORT ──────────────────────────────────────────────────────────
def build():
    out_path = "/Users/ramyapriyasivasankar/Downloads/BrandVoice_Project_Report.pdf"
    doc = SimpleDocTemplate(
        out_path,
        pagesize=A4,
        leftMargin=2.2*cm, rightMargin=2*cm,
        topMargin=2.5*cm, bottomMargin=2.2*cm,
        title="BrandVoice — Sentiment Intelligence Project Report",
        author="BrandVoice",
    )
    S = make_styles()
    story = []

    # ── COVER PAGE ────────────────────────────────────────────────────────
    story.append(Spacer(1, 3.5*cm))
    story.append(Paragraph("BRANDVOICE", S['cover_brand']))
    story.append(Spacer(1, 0.4*cm))
    story.append(Paragraph("Sentiment\nIntelligence\nReport", S['cover_title']))
    story.append(Spacer(1, 0.6*cm))
    story.append(rule(SAGE, 1.5))
    story.append(Spacer(1, 0.4*cm))
    story.append(Paragraph("Social Media Sentiment Analysis · AI Trends 2026", S['cover_subtitle']))
    story.append(Spacer(1, 0.3*cm))
    story.append(Paragraph(f"Generated: {datetime.date.today().strftime('%B %d, %Y')}", S['cover_meta']))
    story.append(Paragraph("Dataset: Social_Media_Sentiment_Analysis_AI_Trends_2026.csv", S['cover_meta']))
    story.append(Paragraph("Platforms: YouTube · Reddit · Twitter", S['cover_meta']))
    story.append(Paragraph("Stack: Python · Flask · TextBlob · Chart.js · Japandi UI", S['cover_meta']))
    story.append(Spacer(1, 2*cm))

    # Cover KPIs
    story.append(kpi_table([
        ("2,200", "Posts Analysed", INK),
        ("737",   "Positive",       POS_C),
        ("748",   "Neutral",        NEU_C),
        ("715",   "Negative",       NEG_C),
        ("3",     "Platforms",      SAGE),
    ]))
    story.append(PageBreak())

    # ── 1. PROJECT OVERVIEW ───────────────────────────────────────────────
    story.append(Paragraph("01  —  PROJECT OVERVIEW", S['section_label']))
    story.append(Paragraph("About BrandVoice", S['h1']))
    story.append(rule())
    story.append(Paragraph(
        "BrandVoice is a social media sentiment intelligence platform that decodes "
        "emotional signals from social posts across YouTube, Reddit, and Twitter. "
        "The system combines real dataset analytics with a live text analyzer, "
        "allowing users to paste any text and instantly receive polarity, subjectivity, "
        "and confidence scores powered by TextBlob NLP.",
        S['body']))
    story.append(Paragraph(
        "The frontend is designed in the <b>Japandi</b> aesthetic — a fusion of Japanese "
        "minimalism and Scandinavian functionality — using warm beige tones, clean "
        "sans-serif typography (DM Sans + DM Serif Display), and intentional whitespace "
        "to deliver a calm, distraction-free analytical experience.",
        S['body']))

    story.append(Spacer(1, 0.4*cm))
    story.append(Paragraph("Key Objectives", S['h2']))
    objectives = [
        "Analyse sentiment (Positive / Neutral / Negative) from 2,200 real social media posts",
        "Visualise emotion landscape per platform using radar charts",
        "Provide a live text analyzer for any custom input",
        "Allow users to upload their own CSVs for instant batch sentiment analysis",
        "Export structured reports as downloadable CSVs",
        "Present all findings in a minimalist, user-friendly web interface",
    ]
    for obj in objectives:
        story.append(Paragraph(f"→  {obj}", S['bullet']))
    story.append(Spacer(1, 0.5*cm))

    # ── 2. DATASET ────────────────────────────────────────────────────────
    story.append(Paragraph("02  —  DATASET", S['section_label']))
    story.append(Paragraph("Dataset Description", S['h1']))
    story.append(rule())
    story.append(Paragraph(
        "The primary dataset is <b>Social_Media_Sentiment_Analysis_AI_Trends_2026.csv</b>, "
        "a curated collection of 2,200 social media posts spanning January 2024 to "
        "December 2025. Each row represents a unique post with 27 attributes covering "
        "user metadata, content features, engagement metrics, and pre-labelled sentiment "
        "and emotion annotations.",
        S['body']))

    # Dataset stats table
    story.append(Spacer(1, 0.3*cm))
    story.append(Paragraph("Dataset Statistics", S['h2']))
    ds_data = [
        ["Attribute", "Detail"],
        ["Total Records", "2,200 posts"],
        ["Date Range", "January 2024 – December 2025"],
        ["Platforms", "YouTube (750) · Twitter (731) · Reddit (719)"],
        ["Sentiment Labels", "Positive: 737 · Neutral: 748 · Negative: 715"],
        ["Emotion Labels", "Happy, Sad, Angry, Fear, Neutral"],
        ["Top Topics", "Finance, Politics, Technology, Climate, Entertainment"],
        ["Avg Engagement Score", "0.509"],
        ["Avg Toxicity Score", "0.501"],
        ["Sarcasm Rate", "48.9% of posts flagged"],
        ["Text Column", "post_text"],
        ["Total Columns", "27 attributes per row"],
    ]
    col_widths = [5.5*cm, 10*cm]
    ds_table = Table(ds_data, colWidths=col_widths)
    ds_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), SAGE),
        ('TEXTCOLOR', (0,0), (-1,0), WHITE),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,0), 8),
        ('LETTERSPACEING', (0,0), (-1,0), 1),
        ('BACKGROUND', (0,1), (-1,-1), PANEL),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [PANEL, BG]),
        ('FONTNAME', (0,1), (-1,-1), 'Helvetica'),
        ('FONTSIZE', (0,1), (-1,-1), 9),
        ('TEXTCOLOR', (0,1), (0,-1), INK),
        ('TEXTCOLOR', (1,1), (1,-1), INK2),
        ('FONTNAME', (0,1), (0,-1), 'Helvetica-Bold'),
        ('GRID', (0,0), (-1,-1), 0.4, BORDER),
        ('TOPPADDING', (0,0), (-1,-1), 7),
        ('BOTTOMPADDING', (0,0), (-1,-1), 7),
        ('LEFTPADDING', (0,0), (-1,-1), 10),
    ]))
    story.append(ds_table)
    story.append(Spacer(1, 0.5*cm))

    # Key columns
    story.append(Paragraph("Key Columns Used", S['h2']))
    cols_data = [
        ["Column", "Type", "Description"],
        ["post_text", "Text", "Raw social media post content"],
        ["sentiment_label", "Category", "Positive / Neutral / Negative"],
        ["sentiment_score", "Float", "Confidence score –1.0 to +1.0"],
        ["emotion_label", "Category", "Happy, Sad, Angry, Fear, Neutral"],
        ["platform", "Category", "YouTube, Twitter, Reddit"],
        ["engagement_score", "Float", "Normalised engagement 0.0–1.0"],
        ["toxicity_score", "Float", "Content toxicity 0.0–1.0"],
        ["sarcasm_detected", "Boolean", "Whether sarcasm was detected"],
        ["topic_category", "Category", "Finance, Politics, Technology, etc."],
        ["posted_datetime", "DateTime", "ISO 8601 timestamp"],
    ]
    cw2 = [4*cm, 2.5*cm, 9*cm]
    ct = Table(cols_data, colWidths=cw2)
    ct.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), INK),
        ('TEXTCOLOR', (0,0), (-1,0), WHITE),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,0), 8),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [PANEL, BG]),
        ('FONTNAME', (0,1), (-1,-1), 'Helvetica'),
        ('FONTSIZE', (0,1), (-1,-1), 8.5),
        ('TEXTCOLOR', (0,1), (-1,-1), INK2),
        ('FONTNAME', (0,1), (0,-1), 'Courier'),
        ('TEXTCOLOR', (0,1), (0,-1), CLAY),
        ('GRID', (0,0), (-1,-1), 0.4, BORDER),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('LEFTPADDING', (0,0), (-1,-1), 9),
    ]))
    story.append(ct)
    story.append(PageBreak())

    # ── 3. SENTIMENT ANALYSIS ─────────────────────────────────────────────
    story.append(Paragraph("03  —  SENTIMENT ANALYSIS", S['section_label']))
    story.append(Paragraph("Methodology & Results", S['h1']))
    story.append(rule())
    story.append(Paragraph(
        "BrandVoice uses <b>TextBlob</b>, a Python NLP library, to compute sentiment "
        "polarity and subjectivity for any input text. Polarity ranges from –1.0 (most "
        "negative) to +1.0 (most positive). A threshold of ±0.05 is applied to assign "
        "the three-class label, reducing noise from near-neutral posts.",
        S['body']))

    story.append(Paragraph("Classification Logic", S['h2']))
    story.append(Paragraph("Polarity &gt; 0.05   →   <b>Positive</b>", S['highlight']))
    story.append(Paragraph("Polarity &lt; –0.05  →   <b>Negative</b>", S['highlight']))
    story.append(Paragraph("Otherwise            →   <b>Neutral</b>", S['highlight']))
    story.append(Spacer(1, 0.4*cm))

    # Sentiment results
    story.append(Paragraph("Results from Real Dataset (2,200 Posts)", S['h2']))
    story.append(Spacer(1, 0.2*cm))

    # Charts side by side
    bar_d = bar_drawing(
        ["Positive", "Neutral", "Negative"],
        [737, 748, 715],
        ["#6E9E84", "#8A8EA8", "#B5726A"],
        dw=260, dh=150, title="Sentiment Distribution"
    )
    pie_d = pie_drawing(
        ["Positive", "Neutral", "Negative"],
        [737, 748, 715],
        ["#6E9E84", "#8A8EA8", "#B5726A"],
        dw=220, dh=150
    )
    chart_table = Table([[bar_d, pie_d]], colWidths=[270, 225])
    chart_table.setStyle(TableStyle([
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
    ]))
    story.append(chart_table)
    story.append(Paragraph(
        "Figure 1: Sentiment distribution across 2,200 posts — bar chart (left) and "
        "proportional pie chart (right). The dataset is well-balanced across all three classes.",
        S['caption']))

    # Platform breakdown
    story.append(Paragraph("Sentiment by Platform", S['h2']))
    plat_d = bar_drawing(
        ["YouTube", "Twitter", "Reddit"],
        [750, 731, 719],
        ["#B5826A", "#7A8C7A", "#9A9488"],
        dw=W - 4.4*cm, dh=130, title="Post Count per Platform"
    )
    story.append(plat_d)
    story.append(Paragraph(
        "Figure 2: Platform post counts. YouTube leads with 750 posts, "
        "followed closely by Twitter (731) and Reddit (719).",
        S['caption']))

    story.append(PageBreak())

    # ── 4. EMOTION ANALYSIS ───────────────────────────────────────────────
    story.append(Paragraph("04  —  EMOTION ANALYSIS", S['section_label']))
    story.append(Paragraph("Emotion Wheel Results", S['h1']))
    story.append(rule())
    story.append(Paragraph(
        "The dataset includes five emotion labels: <b>Happy, Sad, Angry, Fear,</b> and "
        "<b>Neutral</b>. These are visualised as radar (spider) charts — one per platform — "
        "to reveal emotional signatures unique to each social network.",
        S['body']))

    emotion_data = {
        "YouTube": {"Happy": 150, "Fear": 158, "Neutral": 144, "Sad": 153, "Angry": 145},
        "Twitter": {"Happy": 162, "Fear": 138, "Neutral": 152, "Sad": 132, "Angry": 147},
        "Reddit":  {"Happy": 165, "Fear": 149, "Neutral": 148, "Sad": 134, "Angry": 123},
    }

    story.append(Spacer(1, 0.3*cm))
    em_rows = []
    for plat, emo in emotion_data.items():
        labels = list(emo.keys())
        vals   = list(emo.values())
        d = bar_drawing(labels, vals, ["#7A8C7A","#B5826A","#9A9488","#A8B4A8","#B5726A"],
                        dw=160, dh=130, title=plat)
        em_rows.append(d)
    em_table = Table([em_rows], colWidths=[168, 168, 168])
    em_table.setStyle(TableStyle([('ALIGN',(0,0),(-1,-1),'CENTER'),('VALIGN',(0,0),(-1,-1),'TOP')]))
    story.append(em_table)
    story.append(Paragraph(
        "Figure 3: Emotion distribution per platform. Reddit users skew happier; "
        "YouTube shows more Fear; Twitter has a balanced spread.",
        S['caption']))

    story.append(Paragraph("Key Observations", S['h2']))
    obs = [
        "Happy is the dominant emotion on Reddit (165 posts) — community-driven positivity",
        "Fear is most prevalent on YouTube (158) — news and commentary drive anxiety",
        "Angry posts are lowest on Reddit (123) — moderation keeps tone calmer",
        "Twitter shows the most balanced emotion distribution across all five categories",
        "Neutral emotion is consistent (~144–152) across all platforms",
    ]
    for o in obs:
        story.append(Paragraph(f"•  {o}", S['bullet']))
    story.append(Spacer(1, 0.5*cm))

    # Toxicity & sarcasm
    story.append(Paragraph("Toxicity & Sarcasm", S['h2']))
    tox_table_data = [
        ["Metric", "Value", "Insight"],
        ["Avg Toxicity Score", "0.501 / 1.0", "Moderate toxicity — half of posts have notable hostile cues"],
        ["Sarcasm Detected", "48.9%", "Nearly half the dataset uses sarcasm, complicating sentiment accuracy"],
        ["Spam Flagged", "Present", "Some posts carry spam_flag=True; filtered in analysis"],
    ]
    tt = Table(tox_table_data, colWidths=[4.5*cm, 3.5*cm, 7.5*cm])
    tt.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), CLAY),
        ('TEXTCOLOR', (0,0), (-1,0), WHITE),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,0), 8),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [PANEL, BG]),
        ('FONTNAME', (0,1), (-1,-1), 'Helvetica'),
        ('FONTSIZE', (0,1), (-1,-1), 9),
        ('TEXTCOLOR', (0,1), (-1,-1), INK2),
        ('GRID', (0,0), (-1,-1), 0.4, BORDER),
        ('TOPPADDING', (0,0), (-1,-1), 7),
        ('BOTTOMPADDING', (0,0), (-1,-1), 7),
        ('LEFTPADDING', (0,0), (-1,-1), 9),
    ]))
    story.append(tt)
    story.append(PageBreak())

    # ── 5. SYSTEM ARCHITECTURE ────────────────────────────────────────────
    story.append(Paragraph("05  —  SYSTEM ARCHITECTURE", S['section_label']))
    story.append(Paragraph("Technical Architecture", S['h1']))
    story.append(rule())

    arch_data = [
        ["Layer", "Technology", "Role"],
        ["Backend", "Python 3 · Flask 3.1", "REST API server, data processing, routing"],
        ["NLP Engine", "TextBlob 0.19", "Polarity & subjectivity scoring for any text"],
        ["Data", "Pandas 2.3", "CSV loading, groupby aggregations, timeline"],
        ["Visualisation", "Chart.js 4.4", "Interactive bar, donut, radar, line charts"],
        ["Frontend", "HTML5 · CSS3 · Vanilla JS", "Japandi UI, drag-and-drop upload, live analyzer"],
        ["Fonts", "DM Sans · DM Serif Display", "Google Fonts — clean sans-serif + editorial serif"],
        ["Export", "Python csv · Flask send_file", "CSV report generation and download"],
        ["Deployment", "Flask dev server · port 5050", "Local development; production-ready via gunicorn"],
    ]
    aw = [3.5*cm, 4.5*cm, 7.5*cm]
    at = Table(arch_data, colWidths=aw)
    at.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), INK),
        ('TEXTCOLOR', (0,0), (-1,0), WHITE),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,0), 8),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [PANEL, BG]),
        ('FONTNAME', (0,1), (-1,-1), 'Helvetica'),
        ('FONTSIZE', (0,1), (-1,-1), 9),
        ('TEXTCOLOR', (0,1), (0,-1), INK),
        ('FONTNAME', (0,1), (0,-1), 'Helvetica-Bold'),
        ('TEXTCOLOR', (1,1), (-1,-1), INK2),
        ('FONTNAME', (1,1), (1,-1), 'Courier'),
        ('TEXTCOLOR', (1,1), (1,-1), CLAY),
        ('GRID', (0,0), (-1,-1), 0.4, BORDER),
        ('TOPPADDING', (0,0), (-1,-1), 7),
        ('BOTTOMPADDING', (0,0), (-1,-1), 7),
        ('LEFTPADDING', (0,0), (-1,-1), 9),
    ]))
    story.append(at)
    story.append(Spacer(1, 0.6*cm))

    story.append(Paragraph("API Endpoints", S['h2']))
    ep_data = [
        ["Endpoint", "Method", "Description"],
        ["/ ", "GET", "Renders the main Japandi dashboard with real data"],
        ["/analyze", "POST", "Accepts {text} JSON, returns polarity / subjectivity / label"],
        ["/upload-csv", "POST", "Accepts multipart CSV, runs batch TextBlob analysis"],
        ["/export", "POST", "Generates and streams a branded CSV report"],
        ["/dashboard-data", "GET", "Returns full dashboard JSON (for dynamic re-loads)"],
    ]
    ew2 = [3.5*cm, 2*cm, 10*cm]
    et = Table(ep_data, colWidths=ew2)
    et.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), SAGE),
        ('TEXTCOLOR', (0,0), (-1,0), WHITE),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,0), 8),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [PANEL, BG]),
        ('FONTNAME', (0,1), (-1,-1), 'Helvetica'),
        ('FONTSIZE', (0,1), (-1,-1), 9),
        ('TEXTCOLOR', (0,1), (-1,-1), INK2),
        ('FONTNAME', (0,1), (0,-1), 'Courier'),
        ('TEXTCOLOR', (0,1), (0,-1), CLAY),
        ('GRID', (0,0), (-1,-1), 0.4, BORDER),
        ('TOPPADDING', (0,0), (-1,-1), 7),
        ('BOTTOMPADDING', (0,0), (-1,-1), 7),
        ('LEFTPADDING', (0,0), (-1,-1), 9),
    ]))
    story.append(et)
    story.append(PageBreak())

    # ── 6. FEATURES ──────────────────────────────────────────────────────
    story.append(Paragraph("06  —  FEATURES", S['section_label']))
    story.append(Paragraph("Platform Features", S['h1']))
    story.append(rule())

    features = [
        ("Live Sentiment Analyzer",
         "A full-width text area where any user can type or paste any social media text. "
         "On submit, the backend runs TextBlob and returns polarity (–1 to +1), subjectivity, "
         "confidence, and a colour-coded label badge. A polarity bar animates in real-time. "
         "Supports Cmd+Enter keyboard shortcut."),
        ("Real-Data Dashboard",
         "Five Chart.js visualisations powered by the live dataset: sentiment donut chart, "
         "platform bar chart, topic horizontal bar, sentiment timeline (monthly, 2024–2025), "
         "and average engagement by sentiment. All charts use the Japandi colour palette."),
        ("Emotion Wheel",
         "Three radar charts — one per platform — showing the distribution of Happy, Sad, "
         "Angry, Fear, and Neutral emotions. Reveals unique emotional fingerprints for "
         "YouTube, Twitter, and Reddit communities."),
        ("CSV Upload & Batch Analysis",
         "Drag-and-drop or click-to-browse CSV upload. The system auto-detects the text "
         "column, runs TextBlob on every row (up to 500), and returns a sentiment donut, "
         "polarity distribution chart, KPI summary, and a colour-coded preview table. "
         "All without page reload."),
        ("Export Reports",
         "Two export modes: (1) Master Report — a structured CSV of dataset-level stats, "
         "sentiment counts, platform breakdown, and top posts; (2) Analysed Upload — the "
         "user's own CSV with three new columns appended: bv_sentiment, bv_polarity, "
         "bv_subjectivity."),
        ("Japandi UI Design",
         "Warm beige (#F4F0E8) background, charcoal ink (#2B2825), sage green (#7A8C7A) "
         "accents. DM Serif Display for editorial headers, DM Sans for body. Sticky nav, "
         "card-based layout, thin borders, generous whitespace, subtle shadows — no "
         "decorative clutter."),
    ]
    for title, desc in features:
        story.append(KeepTogether([
            Paragraph(title, S['h2']),
            Paragraph(desc, S['body']),
            Spacer(1, 0.1*cm),
        ]))

    story.append(PageBreak())

    # ── 7. TOP POSTS ─────────────────────────────────────────────────────
    story.append(Paragraph("07  —  SAMPLE DATA", S['section_label']))
    story.append(Paragraph("Top 5 Posts by Engagement", S['h1']))
    story.append(rule())
    story.append(Paragraph(
        "The following posts achieved the highest engagement scores in the dataset. "
        "Engagement is a normalised composite of likes, comments, and shares.",
        S['body']))
    story.append(Spacer(1, 0.3*cm))

    import pandas as pd
    df = pd.read_csv(
        "/Users/ramyapriyasivasankar/Downloads/BrandVoice-main/Social_Media_Sentiment_Analysis_AI_Trends_2026.csv",
        encoding="latin1"
    )
    top5 = df.nlargest(5, "engagement_score")[
        ["post_text","platform","sentiment_label","emotion_label","engagement_score","toxicity_score"]
    ].fillna("").to_dict("records")

    posts_data = [["#", "Platform", "Sentiment", "Emotion", "Engagement", "Post Text (excerpt)"]]
    for i, p in enumerate(top5, 1):
        snippet = str(p["post_text"])[:80] + ("…" if len(str(p["post_text"])) > 80 else "")
        posts_data.append([
            str(i), p["platform"], p["sentiment_label"], p["emotion_label"],
            str(p["engagement_score"]), snippet
        ])
    pw = [0.6*cm, 2*cm, 2*cm, 1.8*cm, 2.2*cm, 7*cm]
    pt = Table(posts_data, colWidths=pw)
    sent_col_colors = {"Positive": POS_C, "Negative": NEG_C, "Neutral": NEU_C}
    row_cmds = [
        ('BACKGROUND', (0,0), (-1,0), INK),
        ('TEXTCOLOR', (0,0), (-1,0), WHITE),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,0), 7.5),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [PANEL, BG]),
        ('FONTNAME', (0,1), (-1,-1), 'Helvetica'),
        ('FONTSIZE', (0,1), (-1,-1), 8),
        ('TEXTCOLOR', (0,1), (-1,-1), INK2),
        ('GRID', (0,0), (-1,-1), 0.4, BORDER),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('BOTTOMPADDING', (0,0), (-1,-1), 6),
        ('LEFTPADDING', (0,0), (-1,-1), 6),
        ('WORDWRAP', (5,1), (5,-1), True),
    ]
    for ri, p in enumerate(top5, 1):
        c = sent_col_colors.get(p["sentiment_label"], INK3)
        row_cmds.append(('TEXTCOLOR', (2, ri), (2, ri), c))
        row_cmds.append(('FONTNAME', (2, ri), (2, ri), 'Helvetica-Bold'))
    pt.setStyle(TableStyle(row_cmds))
    story.append(pt)
    story.append(PageBreak())

    # ── 8. HOW TO RUN ────────────────────────────────────────────────────
    story.append(Paragraph("08  —  SETUP & USAGE", S['section_label']))
    story.append(Paragraph("How to Run BrandVoice", S['h1']))
    story.append(rule())

    steps = [
        ("1. Clone / Unzip", "Unzip BrandVoice.zip or clone the repository to your machine."),
        ("2. Install Dependencies",
         "pip3 install flask textblob plotly pandas reportlab"),
        ("3. Run the Application",
         "python3 app.py\n# Server starts at http://localhost:5050"),
        ("4. Open the Dashboard",
         "Navigate to http://localhost:5050 in any modern browser."),
        ("5. Use the Live Analyzer",
         "Type or paste any text in the Live Analyzer section and press Analyze (or Cmd+Enter)."),
        ("6. Upload Your CSV",
         "Scroll to the Upload section, drag-and-drop a CSV file. "
         "BrandVoice will auto-detect the text column and run sentiment analysis."),
        ("7. Export Reports",
         "Click 'Download Report CSV' for the master summary, or 'Download Analysed CSV' "
         "after uploading your own file."),
    ]
    for title, desc in steps:
        story.append(Paragraph(title, S['h2']))
        story.append(Paragraph(desc, S['body']))

    story.append(Spacer(1, 0.5*cm))
    story.append(Paragraph("Dependencies", S['h2']))
    deps = [
        ["Package", "Version", "Purpose"],
        ["Flask",     "3.1.1",  "Web framework and routing"],
        ["TextBlob",  "0.19.0", "NLP sentiment & subjectivity analysis"],
        ["Pandas",    "2.3.1",  "Data loading and aggregation"],
        ["Plotly",    "6.8.0",  "Installed (Chart.js used in frontend)"],
        ["ReportLab", "5.0.0",  "PDF report generation"],
        ["NLTK",      "3.9.2",  "TextBlob dependency"],
    ]
    dw3 = [3.5*cm, 3*cm, 9*cm]
    dt = Table(deps, colWidths=dw3)
    dt.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), STONE),
        ('TEXTCOLOR', (0,0), (-1,0), WHITE),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,0), 8),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [PANEL, BG]),
        ('FONTNAME', (0,1), (-1,-1), 'Helvetica'),
        ('FONTSIZE', (0,1), (-1,-1), 9),
        ('TEXTCOLOR', (0,1), (-1,-1), INK2),
        ('FONTNAME', (0,1), (0,-1), 'Courier'),
        ('TEXTCOLOR', (0,1), (0,-1), CLAY),
        ('GRID', (0,0), (-1,-1), 0.4, BORDER),
        ('TOPPADDING', (0,0), (-1,-1), 7),
        ('BOTTOMPADDING', (0,0), (-1,-1), 7),
        ('LEFTPADDING', (0,0), (-1,-1), 9),
    ]))
    story.append(dt)
    story.append(PageBreak())

    # ── 9. CONCLUSION ────────────────────────────────────────────────────
    story.append(Paragraph("09  —  CONCLUSION", S['section_label']))
    story.append(Paragraph("Summary & Future Scope", S['h1']))
    story.append(rule())
    story.append(Paragraph(
        "BrandVoice successfully delivers a complete sentiment intelligence platform for "
        "social media analytics. It combines a real 2,200-post dataset with live NLP "
        "analysis, interactive visualisations, and a thoughtfully designed Japandi interface "
        "to create a tool that is both analytically rigorous and visually calming.",
        S['body']))
    story.append(Paragraph(
        "The platform demonstrates how modern NLP (TextBlob), lightweight web frameworks "
        "(Flask), and browser-native charting (Chart.js) can be combined to produce "
        "a production-quality analytics dashboard without heavy infrastructure.",
        S['body']))

    story.append(Spacer(1, 0.3*cm))
    story.append(Paragraph("Achievements", S['h2']))
    ach = [
        "2,200 posts analysed with balanced sentiment distribution across 3 platforms",
        "5 interactive Chart.js visualisations using real dataset aggregations",
        "Emotion Wheel radar charts revealing unique per-platform emotional patterns",
        "Live text analyzer with polarity bar animation and keyboard shortcut",
        "Drag-and-drop CSV upload with auto-detection and batch NLP processing",
        "Two-mode CSV export: master report + user-uploaded analysed file",
        "Full Japandi aesthetic UI with responsive grid layout",
    ]
    for a in ach:
        story.append(Paragraph(f"✓  {a}", S['bullet']))

    story.append(Spacer(1, 0.5*cm))
    story.append(Paragraph("Future Scope", S['h2']))
    future = [
        "Brand Keyword Tracker — filter analytics by brand name or hashtag",
        "Transformer-based sentiment (BERT / RoBERTa) for higher accuracy",
        "Real-time social API integration (Twitter API v2, Reddit PRAW)",
        "Word cloud generation for positive vs negative vocabulary comparison",
        "User accounts and saved dashboard snapshots",
        "Multi-language sentiment support via deep-translate + TextBlob",
    ]
    for f in future:
        story.append(Paragraph(f"→  {f}", S['bullet']))

    story.append(Spacer(1, 1*cm))
    story.append(rule(SAGE, 1))
    story.append(Spacer(1, 0.4*cm))
    story.append(Paragraph(
        "BrandVoice  ·  Sentiment Intelligence  ·  2026  ·  Built with Python, Flask, TextBlob",
        ParagraphStyle('foot', fontName='Helvetica', fontSize=8, textColor=INK3, alignment=TA_CENTER)
    ))

    # ── BUILD ────────────────────────────────────────────────────────────
    doc.build(
        story,
        onFirstPage=on_first_page,
        onLaterPages=on_later_page,
    )
    print(f"PDF saved to: {out_path}")

build()
