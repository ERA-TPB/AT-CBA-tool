import io
import datetime

from io import BytesIO

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker
import pandas as pd

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch, mm
from reportlab.platypus import (
  BaseDocTemplate, Frame, Image, NextPageTemplate,
  PageBreak, PageTemplate, Paragraph, Spacer, Table, TableStyle,
  HRFlowable,
)
from reportlab.platypus.flowables import KeepTogether

# ──────────────────────────────────────────────────────────────────────────────
# Brand colours
# ──────────────────────────────────────────────────────────────────────────────
NAVY        = colors.HexColor("#1B3A5C")   # primary dark blue
TEAL        = colors.HexColor("#2E7D8C")   # accent teal
LIGHT_TEAL  = colors.HexColor("#E8F4F6")   # very pale teal – table alt rows
MID_GRAY    = colors.HexColor("#6B7280")   # muted text
RULE_GRAY   = colors.HexColor("#D1D5DB")   # thin rule lines
WHITE       = colors.white
OFF_WHITE   = colors.HexColor("#F9FAFB")

PAGE_W, PAGE_H = A4
MARGIN_OUTER = 18 * mm
MARGIN_INNER = 18 * mm
MARGIN_TOP   = 22 * mm
MARGIN_BOT   = 22 * mm


# ──────────────────────────────────────────────────────────────────────────────
# Custom styles
# ──────────────────────────────────────────────────────────────────────────────
def _build_styles():
  base = getSampleStyleSheet()

  def add(name, **kw):
      if name not in base:
          base.add(ParagraphStyle(name=name, **kw))
      return base[name]

  add("ReportTitle",
      fontName="Helvetica-Bold", fontSize=26, leading=32,
      textColor=WHITE, alignment=TA_CENTER, spaceAfter=4)

  add("ReportSubtitle",
      fontName="Helvetica", fontSize=12, leading=16,
      textColor=colors.HexColor("#BFD9E8"), alignment=TA_CENTER)

  add("Section",
      fontName="Helvetica-Bold", fontSize=13, leading=18,
      textColor=NAVY, spaceBefore=14, spaceAfter=4, keepWithNext=1)

  add("ResultsSection",
      fontName="Helvetica-Bold", fontSize=13, leading=18,
      textColor=NAVY, spaceBefore=14, spaceAfter=4, keepWithNext=1)

  add("InputsSection",
      fontName="Helvetica-Bold", fontSize=13, leading=18,
      textColor=colors.HexColor("#4A5568"), spaceBefore=14, spaceAfter=4, keepWithNext=1)

  add("Subsection",
      fontName="Helvetica-Bold", fontSize=10, leading=14,
      textColor=TEAL, spaceBefore=8, spaceAfter=3, keepWithNext=1)

  add("InputsSubsection",
      fontName="Helvetica-Bold", fontSize=10, leading=14,
      textColor=MID_GRAY, spaceBefore=8, spaceAfter=3, keepWithNext=1)

  add("Body",
      fontName="Helvetica", fontSize=9, leading=13,
      textColor=colors.HexColor("#374151"), spaceAfter=4)

  add("KPILabel",
      fontName="Helvetica", fontSize=8, leading=11,
      textColor=MID_GRAY, alignment=TA_CENTER)

  add("KPIValue",
      fontName="Helvetica-Bold", fontSize=18, leading=22,
      textColor=NAVY, alignment=TA_CENTER)

  add("Footer",
      fontName="Helvetica", fontSize=7, leading=9,
      textColor=MID_GRAY, alignment=TA_CENTER)

  return base


STYLES = _build_styles()
# ──────────────────────────────────────────────────────────────────────────────
# Page canvas callbacks
# ──────────────────────────────────────────────────────────────────────────────
def _draw_header_footer(canvas, doc):
    canvas.saveState()
    w, h = canvas._pagesize

    # Top rule
    canvas.setStrokeColor(TEAL)
    canvas.setLineWidth(2)
    canvas.line(MARGIN_OUTER, h - MARGIN_TOP + 6, w - MARGIN_OUTER, h - MARGIN_TOP + 6)

    # Footer rule + text
    canvas.setStrokeColor(RULE_GRAY)
    canvas.setLineWidth(0.5)
    canvas.line(MARGIN_OUTER, MARGIN_BOT - 4, w - MARGIN_OUTER, MARGIN_BOT - 4)

    canvas.setFont("Helvetica", 7)
    canvas.setFillColor(MID_GRAY)
    canvas.drawString(MARGIN_OUTER, MARGIN_BOT - 14, "Active Travel Economic Appraisal Report")
    canvas.drawRightString(w - MARGIN_OUTER, MARGIN_BOT - 14, f"Page {doc.page}")

    canvas.restoreState()


def _draw_cover(canvas, doc):
    """Solid-colour cover page – no header/footer rules."""
    canvas.setTitle("Active Travel Economic Appraisal Report")
    canvas.setAuthor("Active Travel Economic Approval Tool")

    canvas.saveState()
    w, h = canvas._pagesize
    canvas.setFillColor(NAVY)
    canvas.rect(0, 0, w, h, fill=1, stroke=0)


    canvas.restoreState()


# ──────────────────────────────────────────────────────────────────────────────
# Reusable table style factory
# ──────────────────────────────────────────────────────────────────────────────
def _table_style(n_label_cols=1, has_total_row=False):
    cmds = [
        # Header
        ('BACKGROUND',  (0, 0),  (-1, 0),  NAVY),
        ('TEXTCOLOR',   (0, 0),  (-1, 0),  WHITE),
        ('FONTNAME',    (0, 0),  (-1, 0),  'Helvetica-Bold'),
        ('FONTSIZE',    (0, 0),  (-1, 0),  8),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 6),
        ('TOPPADDING',    (0, 0), (-1, 0), 6),
        # Body
        ('FONTNAME',    (0, 1),  (-1, -1), 'Helvetica'),
        ('FONTSIZE',    (0, 1),  (-1, -1), 8),
        ('TOPPADDING',  (0, 1),  (-1, -1), 4),
        ('BOTTOMPADDING', (0, 1), (-1, -1), 4),
        # Alternating rows
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [WHITE, LIGHT_TEAL]),
        # Alignment – label cols left, numeric cols right
        ('ALIGN', (0, 0), (n_label_cols - 1, -1), 'LEFT'),
        ('ALIGN', (n_label_cols, 0), (-1, -1),     'RIGHT'),
        # Grid
        ('LINEBELOW',   (0, 0),  (-1, 0),  0.8, TEAL),
        ('LINEBEFORE',  (0, 0),  (0, -1),  0,   WHITE),   # hide left outer
        ('LINEAFTER',   (-1, 0), (-1, -1), 0,   WHITE),   # hide right outer
        ('INNERGRID',   (0, 1),  (-1, -1), 0.3, RULE_GRAY),
        ('BOX',         (0, 0),  (-1, -1), 0.3, RULE_GRAY),
    ]
    if has_total_row:
        cmds += [
            ('BACKGROUND', (0, -1), (-1, -1), NAVY),
            ('TEXTCOLOR',  (0, -1), (-1, -1), WHITE),
            ('FONTNAME',   (0, -1), (-1, -1), 'Helvetica-Bold'),
            ('LINEABOVE',  (0, -1), (-1, -1), 0.8, TEAL),
        ]
    return TableStyle(cmds)


# ──────────────────────────────────────────────────────────────────────────────
# KPI card strip
# ──────────────────────────────────────────────────────────────────────────────
def _kpi_card(label: str, value: str, card_width=55*mm):
    """Return a single-cell Table that looks like a KPI card."""
    cell = [
        [Paragraph(value, STYLES["KPIValue"])],
        [Paragraph(label, STYLES["KPILabel"])],
    ]
    t = Table(cell, colWidths=[card_width])
    t.setStyle(TableStyle([
        ('BOX',           (0, 0), (-1, -1), 0.5, RULE_GRAY),
        ('BACKGROUND',    (0, 0), (-1, -1), OFF_WHITE),
        ('TOPPADDING',    (0, 0), (-1, -1), 10),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
        ('LEFTPADDING',   (0, 0), (-1, -1), 8),
        ('RIGHTPADDING',  (0, 0), (-1, -1), 8),
        ('LINEBELOW',     (0, 0), (-1, 0),  2, TEAL),
    ]))
    return t


def _kpi_strip(cards: list, total_width=None):
    """Lay out KPI cards evenly across the full available width."""
    GAP = 3 * mm
    n = len(cards)
    if total_width is not None:
        card_w = (total_width - GAP * (n - 1)) / n
    else:
        card_w = 55 * mm

    # Rebuild cards with computed width
    rebuilt = []
    for card in cards:
        inner = card._cellvalues
        value_para = inner[0][0]
        label_para = inner[1][0]
        value_text = value_para.text if hasattr(value_para, 'text') else str(value_para)
        label_text = label_para.text if hasattr(label_para, 'text') else str(label_para)
        rebuilt.append(_kpi_card(label_text, value_text, card_w))

    # Interleave with gap spacer columns
    interleaved = []
    col_widths = []
    for i, card in enumerate(rebuilt):
        interleaved.append(card)
        col_widths.append(card_w)
        if i < n - 1:
            interleaved.append('')
            col_widths.append(GAP)

    t = Table([interleaved], colWidths=col_widths, hAlign='LEFT')
    t.setStyle(TableStyle([
        ('LEFTPADDING',  (0, 0), (-1, -1), 0),
        ('RIGHTPADDING', (0, 0), (-1, -1), 0),
        ('TOPPADDING',   (0, 0), (-1, -1), 0),
        ('BOTTOMPADDING',(0, 0), (-1, -1), 0),
        ('VALIGN',       (0, 0), (-1, -1), 'TOP'),
    ]))
    return t


# ──────────────────────────────────────────────────────────────────────────────
# Cover page flowables
# ──────────────────────────────────────────────────────────────────────────────
def _cover_elements(project_name="Benefit-Cost Analysis"):
    _now = datetime.datetime.now()

    generated_at = (
        f"{_now.strftime('%d').lstrip('0')} {_now.strftime('%B %Y, ')}"
        f"{_now.strftime('%I').lstrip('0')}{_now.strftime(':%M %p')}"
    )
    els = [Spacer(1, 80 * mm)]
    els.append(Paragraph(project_name, STYLES["ReportTitle"]))
    els.append(Spacer(1, 4))
    els.append(Paragraph("Transport Appraisal Report", STYLES["ReportSubtitle"]))
    els.append(Spacer(1, 16 * mm))
    els.append(Paragraph(
        "Generated by the Active Travel Economic Appraisal tool",
        STYLES["ReportSubtitle"]))
    els.append(Spacer(1, 4))
    els.append(Paragraph(generated_at, STYLES["ReportSubtitle"]))
    els.append(Spacer(1, 8 * mm))
    els.append(NextPageTemplate('body'))
    els.append(PageBreak())
    return els


# ──────────────────────────────────────────────────────────────────────────────
# Section heading helper
# ──────────────────────────────────────────────────────────────────────────────
def _section_heading(title: str):
    return [
        Paragraph(title, STYLES["Section"]),
        HRFlowable(width="100%", thickness=1, color=TEAL, spaceAfter=6),
    ]

def _results_section_heading(title: str):
    """Heading for sections containing results/outputs."""
    return [
        Paragraph(title, STYLES["ResultsSection"]),
        HRFlowable(width="100%", thickness=2, color=NAVY, spaceAfter=6),
    ]

def _inputs_section_heading(title: str):
    """Heading for sections containing input parameters."""
    return [
        Paragraph(title, STYLES["InputsSection"]),
        HRFlowable(width="100%", thickness=1, color=colors.HexColor("#9CA3AF"), spaceAfter=6),
    ]


def _subsection_heading(title: str):
    return [Paragraph(title, STYLES["Subsection"])]

def _inputs_subsection_heading(title: str):
    return [Paragraph(title, STYLES["InputsSubsection"])]


# ──────────────────────────────────────────────────────────────────────────────
# Chart helper
# ──────────────────────────────────────────────────────────────────────────────
def _demand_chart_image(
        project_case_demand: pd.DataFrame,
        width_inches=6.0,
        height_inches=3.2
        ) -> Image:
    df = project_case_demand.copy()
    if isinstance(df, pd.Series):
        df = df.to_frame(name='Value')

    if isinstance(df.index, pd.MultiIndex):
        index_names = list(df.index.names)
        if len(index_names) >= 3:
            year_level = index_names[0]
            mode_level = index_names[1]
            df = df.groupby(level=[year_level, mode_level]).sum()
        df = df.unstack(level=1)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = [col[-1] for col in df.columns]
    else:
        df.index = df.index.astype(str)
        df.columns = df.columns.astype(str)

    df = df.rename(columns=lambda c: str(c).strip())
    df = df.loc[:, df.columns != '']
    df = df.select_dtypes(include='number')

    palette = ["#2E7D8C", "#1B3A5C", "#5BA8B5", "#8AB4BE", "#C4D9DE",
                "#94A3B8", "#64748B"]

    fig, ax = plt.subplots(figsize=(width_inches, height_inches),
                            facecolor='none')
    ax.set_facecolor('#F9FAFB')

    if df.empty:
        ax.text(0.5, 0.5, 'No data available', ha='center', va='center',
                transform=ax.transAxes, color='#6B7280')
    else:
        x = range(len(df.index))
        bar_width = 0.6
        bottom = [0.0] * len(df.index)

        for i, col in enumerate(df.columns):
            values = df[col].fillna(0).tolist()
            ax.bar(x, values, bar_width, bottom=bottom,
                    label=col, color=palette[i % len(palette)],
                    edgecolor='white', linewidth=0.4)
            bottom = [b + v for b, v in zip(bottom, values)]

        ax.set_xticks(list(x))
        ax.set_xticklabels(df.index, rotation=45, ha='right', fontsize=7,
                            color='#374151')
        ax.yaxis.set_major_formatter(
            matplotlib.ticker.FuncFormatter(lambda v, _: f'{v:,.0f}'))
        ax.set_ylabel('Trips', fontsize=8, color='#374151')
        ax.set_title('Project Case Demand by Year', fontsize=10,
                    fontweight='bold', color='#1B3A5C', pad=8)
        ax.legend(loc='upper left', fontsize=7, framealpha=0.8,
                    edgecolor='#D1D5DB')
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.spines['left'].set_color('#D1D5DB')
        ax.spines['bottom'].set_color('#D1D5DB')
        ax.tick_params(colors='#6B7280', length=3)
        ax.yaxis.label.set_color('#374151')

    fig.tight_layout(pad=0.4)

    buf = io.BytesIO()
    fig.savefig(buf, format='png', dpi=150, bbox_inches='tight',
                facecolor='none')
    plt.close(fig)
    buf.seek(0)

    return Image(buf, width=width_inches * inch, height=height_inches * inch)


def _base_demand_chart_image(
        base_case_demand: pd.DataFrame,
        width_inches=6.0,
        height_inches=3.2
        ) -> Image:
    
    df = base_case_demand.copy()
    if isinstance(df, pd.Series):
        df = df.to_frame(name='Value')

    if isinstance(df.index, pd.MultiIndex):
        index_names = list(df.index.names)
        if len(index_names) >= 3:
            year_level = index_names[0]
            mode_level = index_names[1]
            df = df.groupby(level=[year_level, mode_level]).sum()
        df = df.unstack(level=1)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = [col[-1] for col in df.columns]
    else:
        df.index = df.index.astype(str)
        df.columns = df.columns.astype(str)

    df = df.rename(columns=lambda c: str(c).strip())
    df = df.loc[:, df.columns != '']
    df = df.select_dtypes(include='number')

    palette = ["#2E7D8C", "#1B3A5C", "#5BA8B5", "#8AB4BE", "#C4D9DE",
                "#94A3B8", "#64748B"]

    fig, ax = plt.subplots(figsize=(width_inches, height_inches),
                            facecolor='none')
    ax.set_facecolor('#F9FAFB')

    if df.empty:
        ax.text(0.5, 0.5, 'No data available', ha='center', va='center',
                transform=ax.transAxes, color='#6B7280')
    else:
        x = range(len(df.index))
        bar_width = 0.6
        bottom = [0.0] * len(df.index)

        for i, col in enumerate(df.columns):
            values = df[col].fillna(0).tolist()
            ax.bar(x, values, bar_width, bottom=bottom,
                    label=col, color=palette[i % len(palette)],
                    edgecolor='white', linewidth=0.4)
            bottom = [b + v for b, v in zip(bottom, values)]

        ax.set_xticks(list(x))
        ax.set_xticklabels(df.index, rotation=45, ha='right', fontsize=7,
                            color='#374151')
        ax.yaxis.set_major_formatter(
            matplotlib.ticker.FuncFormatter(lambda v, _: f'{v:,.0f}'))
        ax.set_ylabel('Trips', fontsize=8, color='#374151')
        ax.set_title('Base Case Demand by Year', fontsize=10,
                    fontweight='bold', color='#1B3A5C', pad=8)
        ax.legend(loc='upper left', fontsize=7, framealpha=0.8,
                    edgecolor='#D1D5DB')
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.spines['left'].set_color('#D1D5DB')
        ax.spines['bottom'].set_color('#D1D5DB')
        ax.tick_params(colors='#6B7280', length=3)
        ax.yaxis.label.set_color('#374151')

    fig.tight_layout(pad=0.4)

    buf = io.BytesIO()
    fig.savefig(buf, format='png', dpi=150, bbox_inches='tight',
                facecolor='none')
    plt.close(fig)
    buf.seek(0)

    return Image(buf, width=width_inches * inch, height=height_inches * inch)


# ──────────────────────────────────────────────────────────────────────────────
# Demand methodology text (sourced from Demand_methodology.docx)
# ──────────────────────────────────────────────────────────────────────────────

# Hard-coded methodology text keyed by input method name
_BASE_DEMAND_METHODOLOGY = {
    "Simple": (
        "The user inputs an opening year demand and an annual growth rate. "
        "Demand in each subsequent year is calculated by compounding the "
        "opening year demand by the growth rate."
        "This was extended out for the analysis period."
    ),
    "By year": (
        "The demand per year was input directly into the tool for each year "
        "of the analysis period."
    ),
}

_PROJECT_DEMAND_METHODOLOGY = {
    "Uplift %": (
        "The project case demand was estimated by applying a percentage uplift "
        "to the base case demand. This uplift represents the increase in active "
        "travel trips expected as a result of the project, and was phased in over "
        "the specified ramp-up period."
    ),
    "Elasticity": (
        "The project case demand was estimated using a generalised cost elasticity "
        "approach. The change in generalised cost resulting from the project was "
        "calculated based on the surrounding infrastructure and the mode being "
        "replaced. This cost change was then applied through the elasticity of "
        "demand to estimate the induced change in trips. Demand was phased in over "
        "the specified ramp-up period."
    ),
    "By year": (
        "The project case demand was input directly into the tool for each year "
        "of the analysis period."
    ),
}


def _demand_methodology_elements(method: str, lookup: dict):
    """Return Body-styled paragraph(s) describing the methodology for the given method."""
    text = lookup.get(method)
    if not text:
        return []
    return [
        Paragraph("<b>Methodology:</b> " + text, STYLES["Body"]),
        Spacer(1, 6),
    ]


# ──────────────────────────────────────────────────────────────────────────────
# Main generator
# ──────────────────────────────────────────────────────────────────────────────
def generate_pdf(
    inputs = None,
    cba_output = None,
    sensitivity_results = None
    )->BytesIO:

    results = cba_output['results']
    discounted_benefits = cba_output['discounted benefits']
    discounted_costs = cba_output['discounted costs']
    per_trip_benefits = cba_output['per trip benefits']
    project_case_demand = cba_output['project case demand']
    base_case_demand = cba_output['base case demand']
    discount_rate=inputs['Discount rate']
    base_crash_costs=inputs['Base crash costs']
    sensitivity_inputs=inputs['Sensitivity tests']            
    decongestion_benefits_per_km=inputs['Decongestion benefits']
    environmental_benefits_per_km=inputs['Environmental benefits']
    average_trip_length=inputs['Average trip length']
    health_benefit_treatment=inputs['Treat morbidity and mortality costs as']
    health_system_costs=inputs['Health system costs']
    morbidity_mortality_costs=inputs['Morbidity and mortality costs']

    # ── create buffer ────────────────────────────────────────────────
    buffer = BytesIO()
    
    # ── document template ────────────────────────────────────────────────
    usable_w = PAGE_W - MARGIN_OUTER - MARGIN_INNER

    cover_frame = Frame(0, 0, PAGE_W, PAGE_H, leftPadding=0, rightPadding=0,
                        topPadding=0, bottomPadding=0)
    body_frame  = Frame(MARGIN_OUTER, MARGIN_BOT,
                        usable_w, PAGE_H - MARGIN_TOP - MARGIN_BOT,
                        leftPadding=0, rightPadding=0,
                        topPadding=4, bottomPadding=4)

    cover_tpl = PageTemplate(id='cover', frames=[cover_frame],
                            onPage=_draw_cover)
    body_tpl  = PageTemplate(id='body',  frames=[body_frame],
                            onPage=_draw_header_footer)

    doc = BaseDocTemplate(
        buffer, pagesize=A4,
        leftMargin=MARGIN_OUTER, rightMargin=MARGIN_INNER,
        topMargin=MARGIN_TOP,    bottomMargin=MARGIN_BOT,
    )
    doc.addPageTemplates([cover_tpl, body_tpl])

    elements = []

    # ── debug: log inputs keys to help diagnose missing values ───────────
    #   if inputs is not None:
    #       print("[pdf_generator] inputs keys:", list(inputs.keys()) if hasattr(inputs, 'keys') else type(inputs))

    # ── helper utilities ─────────────────────────────────────────────────
    # (defined early so _summary_benefit_table can use them)
    def _try_float(val):
        try:
            return float(val)
        except (ValueError, TypeError):
            return None

    def _scalar(val):
        if val is None:
            return None
        if isinstance(val, (list, tuple)):
            return val[0] if len(val) > 0 else None
        if hasattr(val, 'iloc'):
            return val.iloc[0, 0] if val.ndim == 2 else val.iloc[0]
        return val

    def _flatten_df(df):
        """Return a copy with flat string column/index names."""
        df = df.copy()
        if isinstance(df, pd.Series):
            df = df.rename('Value').to_frame()
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = [' / '.join(str(c) for c in col).strip(' /')
                            for col in df.columns]
        if isinstance(df.index, pd.MultiIndex):
            df.index = [' / '.join(str(i) for i in idx) for idx in df.index]
        return df

    # ── cover page ───────────────────────────────────────────────────────
    project_name = "Benefit-Cost Analysis"
    if inputs is not None:
        pname = inputs.get('Project name') or inputs.get('project_name')
        if pname:
            project_name = str(pname)

    elements += _cover_elements(project_name)

    # ── summary benefit table ─────────────────────────────────────────────
    # Compute NPV and retrieve BCR values for the summary
    _summary_total_benefits = 0.0
    _summary_total_costs    = 0.0
    if discounted_benefits is not None:
        try:
            _summary_total_benefits = float(discounted_benefits.groupby(level='Benefit').sum().sum())
        except Exception:
            pass
    if discounted_costs is not None:
        try:
            _summary_total_costs = float(discounted_costs.groupby(level='Cost type').sum().sum())
        except Exception:
            pass
    _summary_npv  = _summary_total_benefits - _summary_total_costs
    _summary_bcr1 = results.get('Benefit Cost Ratio (1)') if results else None
    _summary_bcr2 = results.get('Benefit Cost Ratio (2)') if results else None

    # Only render the summary block if we have at least one meaningful value
    if any(v is not None for v in [_summary_bcr1, _summary_bcr2]) or \
        (_summary_total_benefits != 0.0 or _summary_total_costs != 0.0):

        elements += _results_section_heading("Summary of Results")

        # ---- 3-column summary row: NPV | BCR (1) | BCR (2) ----
        def _fmt_npv(v):
            try:
                return f"${float(v):,.0f}"
            except (TypeError, ValueError):
                return "–"

        def _fmt_bcr(v):
            if v is None:
                return "–"
            try:
                return f"{float(v):.2f}"
            except (TypeError, ValueError):
                return str(v)

        # Determine number of metric cards (always 3 slots; hide BCR if absent)
        _summary_cards = [
            _kpi_card("Net Present Value (NPV)", _fmt_npv(_summary_npv)),
            _kpi_card("Benefit Cost Ratio (1)", _fmt_bcr(_summary_bcr1)),
            _kpi_card("Benefit Cost Ratio (2)", _fmt_bcr(_summary_bcr2)),
        ]
        elements.append(_kpi_strip(_summary_cards, total_width=usable_w))
        elements.append(Spacer(1, 10))

        
        elements.append(Spacer(1, 18))

    def _input_table(df, percent=False, money=False, speed=False,rename_index=None):
        """Build a styled Table from a DataFrame."""
        if df is None:
            return None
        df = _flatten_df(df).reset_index()
        headers = list(df.columns)
        if rename_index is not None:
            headers[0] = rename_index
        table_data = [headers]
        for _, row in df.iterrows():
            fmt_row = [str(row.iloc[0])]
            for val in row.iloc[1:]:
                try:
                    fval = float(val)
                    if money:
                        fmt_row.append(f"${fval:,.2f}")
                    elif percent:
                        fmt_row.append(f"{round(fval, 1):,.1f}%")
                    elif speed:
                        # Show as integer if whole number, else 1dp
                        fmt_row.append(f"{fval:.0f}" if fval == int(fval) else f"{fval:.1f}")
                    else:
                        fmt_row.append(f"{fval:,.2f}")
                except (ValueError, TypeError):
                    fmt_row.append(str(val))
            table_data.append(fmt_row)

        col_count = len(headers)
        col_w = usable_w / col_count
        t = Table(table_data, colWidths=[col_w] * col_count, repeatRows=1)
        t.setStyle(_table_style(n_label_cols=1))
        return t

    

    # ── summary benefits & costs table (NPV build-up) ────────────────────
    if discounted_benefits is not None or discounted_costs is not None:
        elements += _results_section_heading("Breakdown of Discounted Benefits and Costs")

        # Collect benefit rows
        benefit_rows = []
        total_benefits = 0.0
        if discounted_benefits is not None:
            df_b = discounted_benefits.groupby(level='Benefit').sum()
            df_b = df_b.sort_values(ascending=False)
            for idx, val in df_b.items():
                val = float(val)
                benefit_rows.append((str(idx), val))
                total_benefits += val

        cost_rows = []
        total_costs = 0.0
        if discounted_costs is not None:
            df_c = discounted_costs.groupby(level='Cost type').sum()
            df_c = df_c.sort_values(ascending=False)
            for idx, val in df_c.items():
                val = float(val)
                cost_rows.append((str(idx), val))
                total_costs += val

        npv_val = total_benefits - total_costs

        # BCR values
        bcr1 = None
        bcr2 = None

        if results is not None:
            bcr1 = results.get('Benefit Cost Ratio (1)')
            bcr2 = results.get('Benefit Cost Ratio (2)')

        # Build table data
        # Columns: Item | Present Value ($) | % of total
        if discount_rate is not None:
            dr = discount_rate
        if hasattr(dr, 'iloc'):
            dr = dr.iloc[0, 0]

            pv_heading = f"Present Value ($), @ {float(dr):.1f}% discount rate"
        else:
            pv_heading = "Present Value ($)"

        td = [['Item', pv_heading, '% of Total']]

        # Benefits sub-header row
        td.append(['Benefits', '', ''])

        for name, val in benefit_rows:
            pct = (val / total_benefits * 100) if total_benefits else 0
            td.append([f"    {name}", f"${val:,.0f}", f"{pct:.0f}%"])

        # Total benefits row
        td.append(['Total Benefits', f"${total_benefits:,.0f}", '100%'])

        # Costs sub-header row
        td.append(['Costs', '', ''])

        for name, val in cost_rows:
            pct = (val / total_costs * 100) if total_costs else 0
            td.append([f"    {name}", f"${val:,.0f}", f"{pct:.0f}%"])

        # Total costs row
        td.append(['Total Costs', f"${total_costs:,.0f}", '100%'])

        # NPV row
        td.append(['Net Benefits (NPV)', f"${npv_val:,.0f}", 'n/a'])

        # BCR rows
        if bcr1 is not None:
            try:
                td.append(['Benefit Cost Ratio (1)', f"{float(bcr1):.2f}", 'n/a'])
            except:
                td.append(['Benefit Cost Ratio (1)', str(bcr1), 'n/a'])

        if bcr2 is not None:
            try:
                td.append(['Benefit Cost Ratio (2)', f"{float(bcr2):.2f}", 'n/a'])
            except:
                td.append(['Benefit Cost Ratio (2)', str(bcr2), 'n/a'])

        col_widths_summary = [usable_w * 0.58, usable_w * 0.25, usable_w * 0.17]
        t = Table(td, colWidths=col_widths_summary, repeatRows=1)

        n_rows = len(td)
        # Find row indices for sub-headers, totals, and NPV
        benefits_subhdr  = 1
        total_benefits_r = 2 + len(benefit_rows)
        costs_subhdr     = total_benefits_r + 1
        total_costs_r    = costs_subhdr + 1 + len(cost_rows)
        npv_r            = total_costs_r + 1
        bcr1_r           = npv_r + 1 if bcr1 is not None else None
        bcr2_r           = (
            (bcr1_r + 1) if (bcr1_r is not None and bcr2 is not None)
            else (npv_r + 1 if bcr2 is not None else None)
        )   

        cmds = [
            # Header row
            ('BACKGROUND',    (0, 0),  (-1, 0),  NAVY),
            ('TEXTCOLOR',     (0, 0),  (-1, 0),  WHITE),
            ('FONTNAME',      (0, 0),  (-1, 0),  'Helvetica-Bold'),
            ('FONTSIZE',      (0, 0),  (-1, 0),  8),
            ('BOTTOMPADDING', (0, 0),  (-1, 0),  6),
            ('TOPPADDING',    (0, 0),  (-1, 0),  6),
            ('LINEBELOW',     (0, 0),  (-1, 0),  0.8, TEAL),
            # Body text
            ('FONTNAME',  (0, 1),  (-1, -1), 'Helvetica'),
            ('FONTSIZE',  (0, 1),  (-1, -1), 8),
            ('TOPPADDING',    (0, 1),  (-1, -1), 4),
            ('BOTTOMPADDING', (0, 1),  (-1, -1), 4),
            # Alternating rows (all body rows)
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [WHITE, LIGHT_TEAL]),
            # Alignment
            ('ALIGN', (0, 0), (0, -1), 'LEFT'),
            ('ALIGN', (1, 0), (-1, -1), 'RIGHT'),
            # Grid
            ('INNERGRID', (0, 1), (-1, -1), 0.3, RULE_GRAY),
            ('BOX',       (0, 0), (-1, -1), 0.3, RULE_GRAY),
            # Sub-header rows
            ('BACKGROUND', (0, benefits_subhdr), (-1, benefits_subhdr), TEAL),
            ('TEXTCOLOR',  (0, benefits_subhdr), (-1, benefits_subhdr), WHITE),
            ('FONTNAME',   (0, benefits_subhdr), (-1, benefits_subhdr), 'Helvetica-Bold'),
            ('BACKGROUND', (0, costs_subhdr),    (-1, costs_subhdr),    TEAL),
            ('TEXTCOLOR',  (0, costs_subhdr),    (-1, costs_subhdr),    WHITE),
            ('FONTNAME',   (0, costs_subhdr),    (-1, costs_subhdr),    'Helvetica-Bold'),
            # Total rows
            ('BACKGROUND', (0, total_benefits_r), (-1, total_benefits_r), colors.HexColor("#2A5E70")),
            ('TEXTCOLOR',  (0, total_benefits_r), (-1, total_benefits_r), WHITE),
            ('FONTNAME',   (0, total_benefits_r), (-1, total_benefits_r), 'Helvetica-Bold'),
            ('LINEABOVE',  (0, total_benefits_r), (-1, total_benefits_r), 0.8, TEAL),
            ('BACKGROUND', (0, total_costs_r),    (-1, total_costs_r),    colors.HexColor("#2A5E70")),
            ('TEXTCOLOR',  (0, total_costs_r),    (-1, total_costs_r),    WHITE),
            ('FONTNAME',   (0, total_costs_r),    (-1, total_costs_r),    'Helvetica-Bold'),
            ('LINEABOVE',  (0, total_costs_r),    (-1, total_costs_r),    0.8, TEAL),
            # NPV row
            ('BACKGROUND', (0, npv_r), (-1, npv_r), NAVY),
            ('TEXTCOLOR',  (0, npv_r), (-1, npv_r), WHITE),
            ('FONTNAME',   (0, npv_r), (-1, npv_r), 'Helvetica-Bold'),
            ('LINEABOVE',  (0, npv_r), (-1, npv_r), 1.5, TEAL),
        ]

        if bcr1_r is not None:
            cmds += [
                ('BACKGROUND', (0, bcr1_r), (-1, bcr1_r), OFF_WHITE),
                ('FONTNAME',   (0, bcr1_r), (-1, bcr1_r), 'Helvetica-Bold'),
                ('LINEABOVE',  (0, bcr1_r), (-1, bcr1_r), 0.8, RULE_GRAY),
            ]

        if bcr2_r is not None:
            cmds += [
                ('BACKGROUND', (0, bcr2_r), (-1, bcr2_r), OFF_WHITE),
                ('FONTNAME',   (0, bcr2_r), (-1, bcr2_r), 'Helvetica-Bold'),
            ]
        

        
        t.setStyle(TableStyle(cmds))
        elements.append(t)
        elements.append(Spacer(1, 14))

    # ── appraisal parameters ─────────────────────────────────────────────
    if inputs is not None:
        assessment_years_val = inputs.get('Assessment years')
        opening_year_val     = inputs.get('Opening year')
        base_year            = inputs.get('Base year')

        if isinstance(assessment_years_val, (list, tuple)) and opening_year_val is not None:
            assessment_years = len([y for y in assessment_years_val
                                    if y >= _scalar(opening_year_val)])
        else:
            assessment_years = assessment_years_val

        base_prices_date_val = inputs['Base prices date']

        params = []
        if assessment_years is not None:
            params.append(("Appraisal Period",
                            f"{_scalar(assessment_years):.0f} years"))
        if base_year is not None:
            params.append(("Start Year", str(int(_scalar(base_year)))))
        if opening_year_val is not None:
            params.append(("Opening Year", str(int(_scalar(opening_year_val)))))
        if base_prices_date_val is not None:
            import datetime as _dt
            bpd = _scalar(base_prices_date_val)
            if isinstance(bpd, (_dt.date, _dt.datetime)):
                bpd_str = bpd.strftime("%B %Y")
            else:
                bpd_str = str(bpd)
            params.append(("Prices date", bpd_str))

        if params:
            td = [["Parameter", "Value"]] + [[k, v] for k, v in params]
            t = Table(td, colWidths=[usable_w * 0.6, usable_w * 0.4])
            t.setStyle(_table_style(n_label_cols=1))
            elements.append(KeepTogether(_inputs_section_heading("Appraisal Parameters") + [t]))
            elements.append(Spacer(1, 14))

    # ── project details  ──────────────────
    bc_infra = inputs['Base case infrastructure'] if inputs is not None else None
    pc_infra = inputs['Project case infrastructure'] if inputs is not None else None
    if bc_infra is not None and pc_infra is not None:
        project_details_heading = _inputs_section_heading("Project Details")

        infra = pd.concat([bc_infra,pc_infra],axis=1)
        infra.columns = ['Base case','Project case']

        t = _input_table(infra,rename_index='Infrastructure')


        elements.append(KeepTogether(
            project_details_heading + _inputs_subsection_heading("Infrastructure") + [t]
        ))
        elements.append(Spacer(1, 10))

        if inputs['Cost input method'] == 'Simple':
            t = _input_table(inputs['Project costs'],money=True,rename_index='')
            elements.append(KeepTogether(
                 _inputs_subsection_heading("Costs") + [t]
            ))

            t = _input_table(inputs['Annual operating cost increase'],percent=True,rename_index='')
            elements.append(KeepTogether(
                 _inputs_subsection_heading('Annual operating cost increase') + [t]
            ))
        elif inputs['Cost input method'] == 'By year':
            costs_by_year = inputs['Costs by year']
            costs_by_year.index = costs_by_year.index.astype(str)
            t = _input_table(inputs['Costs by year'],money=True,rename_index='Year')
            elements.append(KeepTogether(
                 _inputs_subsection_heading('Costs by year') + [t]
            ))
    elements.append(PageBreak())
                
    # ── base demand chart ─────────────────────────────────────────────────
    if base_case_demand is not None:
        chart = _base_demand_chart_image(base_case_demand,
                                        width_inches=usable_w / inch,
                                        height_inches=3.2)
        elements.append(KeepTogether(_inputs_section_heading("Base Case Demand") + [chart]))
        elements.append(Spacer(1, 8))

        # Demand method / inputs note
        if inputs is not None:
            demand_method  = inputs.get('Demand method') or inputs.get('Base demand method')
            base_trips     = inputs.get('Base trips') or inputs.get('Base case trips')
            growth_rate    = inputs.get('Demand growth rate') or inputs.get('Growth rate')
            demand_params  = []
            if demand_method  is not None: demand_params.append(("Method",       str(demand_method)))
            if base_trips     is not None: demand_params.append(("Base trips",   f"{_scalar(base_trips):,.0f}" if _try_float(_scalar(base_trips)) else str(base_trips)))
            if growth_rate    is not None: demand_params.append(("Annual growth rate", f"{float(_scalar(growth_rate)):.2f}%" if _try_float(_scalar(growth_rate)) else str(growth_rate)))
            if demand_params:
                td = [["Parameter", "Value"]] + demand_params
                t = Table(td, colWidths=[usable_w * 0.6, usable_w * 0.4])
                t.setStyle(_table_style(n_label_cols=1))
                elements.append(t)

            # Methodology description based on the selected input method
            base_demand_input_method = inputs.get('Base case demand input method')
            if base_demand_input_method:
                elements += _demand_methodology_elements(
                    base_demand_input_method, _BASE_DEMAND_METHODOLOGY)

        elements.append(Spacer(1, 14))

    # ── demand chart ─────────────────────────────────────────────────────
    if project_case_demand is not None:
        elements.append(KeepTogether(_inputs_section_heading("Project Case Demand") + [
            _demand_chart_image(project_case_demand,
                                width_inches=usable_w / inch,
                                height_inches=3.2)
        ]))
        elements.append(Spacer(1, 8))

        # Demand method / inputs note
        if inputs is not None:
            induced_demand  = inputs.get('Induced demand') or inputs.get('New trips')
            mode_shift      = inputs.get('Mode shift') or inputs.get('Trips diverted from car')
            proj_params     = []
            if induced_demand is not None: proj_params.append(("Induced demand / new trips", str(induced_demand)))
            if mode_shift     is not None: proj_params.append(("Mode shift from car",        str(mode_shift)))
            if proj_params:
                td = [["Parameter", "Value"]] + proj_params
                t = Table(td, colWidths=[usable_w * 0.6, usable_w * 0.4])
                t.setStyle(_table_style(n_label_cols=1))
                elements.append(t)

            # Methodology description based on the selected input method
            project_demand_input_method = inputs.get('Project case demand input method')
            if project_demand_input_method:
                elements += _demand_methodology_elements(
                    project_demand_input_method, _PROJECT_DEMAND_METHODOLOGY)

        elements.append(Spacer(1, 14))

    # (Detailed benefits and per-trip benefits are rendered in the appendix
    #  section at the end of the report.)
    # ── crash costs (base crash costs + relative risk) ──────────────────
    relative_risk = inputs.get('Relative risk') if inputs is not None else None
    if base_crash_costs is not None or relative_risk is not None:
        safety_heading = _inputs_section_heading("Safety Inputs")

        if base_crash_costs is not None:
            headers = ['Mode'] + list(base_crash_costs.columns)
            td = [headers]
            for idx, row in base_crash_costs.iterrows():
                td.append([str(idx)] + [f"${v:,.2f}" for v in row])
            col_w = usable_w / len(headers)
            t = Table(td, colWidths=[col_w] * len(headers))
            t.setStyle(_table_style(n_label_cols=1))
            # Keep section heading + first subsection heading + table together
            elements.append(KeepTogether(
                safety_heading + _inputs_subsection_heading("Base Crash Cost per km") + [t]
            ))
            elements.append(Spacer(1, 10))
            safety_heading = []  # already emitted

        if relative_risk is not None:
            df = _flatten_df(relative_risk).reset_index()
            td = [list(df.columns)]
            td[0][0] = 'Mode'
            for _, row in df.iterrows():
                fr = [str(row.iloc[0])]
                for val in row.iloc[1:]:
                    try:    fr.append(f"{float(val):.1f}%")
                    except: fr.append(str(val))
                td.append(fr)
            col_w = usable_w / len(td[0])
            t = Table(td, colWidths=[col_w] * len(td[0]), repeatRows=1)
            t.setStyle(_table_style(n_label_cols=1))
            elements.append(KeepTogether(
                safety_heading + _inputs_subsection_heading("Relative Risk") + [t]
            ))
            elements.append(Spacer(1, 14))


    # ── travel time inputs ────────────────────────────────────────────────
    if inputs is not None:
        travel_speed    = inputs.get('Average travel speed')
        value_time      = inputs.get('Value of travel time')
        transport_prop  = inputs.get('Transport trip proportion')

        if any(v is not None for v in [travel_speed, value_time, transport_prop]):
            tt_heading = _inputs_section_heading("Travel Time Inputs")

            if value_time is not None:
                t = _input_table(value_time, money=True, rename_index='')
                if t:
                    elements.append(KeepTogether(
                        tt_heading + _inputs_subsection_heading("Value of Travel Time per Hour") + [t]
                    ))
                    elements.append(Spacer(1, 10))
                    tt_heading = []

            if transport_prop is not None:
                t = _input_table(transport_prop, percent=True, rename_index='Mode')
                if t:
                    elements.append(KeepTogether(
                        tt_heading + _inputs_subsection_heading("Proportion of Transport Purpose Trips") + [t]
                    ))
                    elements.append(Spacer(1, 10))
                    tt_heading = []

            if travel_speed is not None:
                t = _input_table(travel_speed, speed=True, rename_index='Mode')
                if t:
                    elements.append(KeepTogether(
                        tt_heading + _inputs_subsection_heading("Average Travel Speed (km/h)") + [t]
                    ))
                    elements.append(Spacer(1, 14))

    # ── health inputs ─────────────────────────────────────────────────────
    health_vals = [average_trip_length, health_benefit_treatment,
                    health_system_costs, morbidity_mortality_costs]
    if any(v is not None for v in health_vals):
        health_heading = _inputs_section_heading("Health Inputs")

        # The treatment note and first table get the section heading prepended
        first_health_item = True

        def _emit_health(flowables):
            nonlocal health_heading, first_health_item
            if first_health_item:
                elements.append(KeepTogether(health_heading + flowables))
                health_heading = []
                first_health_item = False
            else:
                elements.append(KeepTogether(flowables))

        if health_benefit_treatment is not None:
            treatment_para = Paragraph(
                f"Private Health Benefit Treatment: {health_benefit_treatment}",
                STYLES["Body"])
            _emit_health([treatment_para, Spacer(1, 8)])

        if average_trip_length is not None:
            t = _input_table(average_trip_length,rename_index='Mode')
            if t:
                _emit_health(_inputs_subsection_heading("Average Trip Length (km)") + [t])
                elements.append(Spacer(1, 10))

        if health_system_costs is not None:
            t = _input_table(health_system_costs, money=True,rename_index='Mode')
            if t:
                _emit_health(_inputs_subsection_heading("Health System Costs Avoided per km") + [t])
                elements.append(Spacer(1, 10))

        if morbidity_mortality_costs is not None:
            t = _input_table(morbidity_mortality_costs, money=True,rename_index='Mode')
            if t:
                _emit_health(_inputs_subsection_heading("Morbidity and Mortality Costs Avoided per km") + [t])
                elements.append(Spacer(1, 14))

    # ── decongestion benefits per km ──────────────────────────────────────
    if decongestion_benefits_per_km is not None:
        df = _flatten_df(decongestion_benefits_per_km)
        td = [['Mode'] + list(df.columns)]
        for idx, row in df.iterrows():
            td.append([str(idx)] + [
                f"${float(v):,.2f}" if _try_float(v) is not None else str(v)
                for v in row])

        col_w = usable_w / len(td[0])
        t = Table(td, colWidths=[col_w] * len(td[0]), repeatRows=1)
        t.setStyle(_table_style(n_label_cols=1))
        elements.append(KeepTogether(_inputs_section_heading("Decongestion Benefits per km Input") + [t]))
        elements.append(Spacer(1, 14))

    # ── environmental benefits per km ─────────────────────────────────────
    if environmental_benefits_per_km is not None:
        df = _flatten_df(environmental_benefits_per_km)
        td = [['Mode'] + list(df.columns)]
        for idx, row in df.iterrows():
            td.append([str(idx)] + [
                f"${float(v):,.2f}" if _try_float(v) is not None else str(v)
                for v in row])

        col_w = usable_w / len(td[0])
        t = Table(td, colWidths=[col_w] * len(td[0]), repeatRows=1)
        t.setStyle(_table_style(n_label_cols=1))
        elements.append(KeepTogether(_inputs_section_heading("Environmental Benefits per km Input") + [t]))
        elements.append(Spacer(1, 14))

    # ── sensitivity tests (parameters + results combined) ────────────────
    if sensitivity_inputs is not None and sensitivity_results is not None:
        sens_heading = _results_section_heading("Sensitivity Tests")

        try:
            # sensitivity_inputs: index = scenario name, cols = [Low, High] (percentages)
            # sensitivity_results: index = "Low <name>" / "High <name>", cols = result metrics
            inp_df = sensitivity_inputs.reset_index() if sensitivity_inputs is not None else None
            res_df = sensitivity_results.reset_index() if sensitivity_results is not None else None

            if inp_df is not None and res_df is not None:
                inp_key = inp_df.columns[0]
                res_key = res_df.columns[0]

                # Split "Low Base demand" → band="Low", name="Base demand"
                res_df = res_df.copy()
                res_df['_band'] = res_df[res_key].str.split(' ', n=1).str[0]
                res_df['_name'] = res_df[res_key].str.split(' ', n=1).str[1]

                result_metric_cols = [c for c in res_df.columns
                                        if c not in (res_key, '_band', '_name')]

                # Abbreviate metric names
                abbrev = {
                    'Net present value':    'NPV',
                    'Benefit Cost Ratio (1)': 'BCR (1)',
                    'Benefit Cost Ratio (2)': 'BCR (2)',
                }
                res_df = res_df.rename(columns=abbrev)
                result_metric_cols = [abbrev.get(c, c) for c in result_metric_cols]

                # Look up the parameter value (%) for each row from inp_df
                inp_indexed = inp_df.set_index(inp_key)

                # Build long-format rows: one row per (scenario, band)
                rows = []
                for _, r in res_df.iterrows():
                    name = r['_name']
                    band = r['_band']
                    # Get the matching % value from inputs
                    try:
                        pct = inp_indexed.loc[name, band]
                        pct_str = f"{float(pct):,.1f}%"
                    except Exception:
                        pct_str = "–"
                    row = [name, band, pct_str] + [r[c] for c in result_metric_cols]
                    rows.append(row)

                headers = ['Scenario', 'Test', 'Parameter value'] + result_metric_cols
                td = [headers]
                for row in rows:
                    fr = [str(row[0]), str(row[1]), str(row[2])]
                    for col, val in zip(result_metric_cols, row[3:]):
                        col_lower = col.lower()
                        try:
                            fval = float(val)
                            if 'bcr' in col_lower or 'ratio' in col_lower:
                                fr.append(f"{fval:.2f}")
                            else:
                                fr.append(f"${fval:,.0f}")
                        except (ValueError, TypeError):
                            fr.append("–" if str(val) in ('nan', 'NaN', '') else str(val))
                    td.append(fr)

                # Column widths
                label_w  = usable_w * 0.28
                band_w   = usable_w * 0.08
                pct_w    = usable_w * 0.14
                rest_w   = (usable_w - label_w - band_w - pct_w) / max(len(result_metric_cols), 1)
                col_widths = [label_w, band_w, pct_w] + [rest_w] * len(result_metric_cols)

            elif res_df is not None:
                # Only results, no inputs
                res_df = res_df.copy()
                res_df = res_df.rename(columns={
                    'Net present value': 'NPV',
                    'Benefit Cost Ratio (1)': 'BCR (1)',
                    'Benefit Cost Ratio (2)': 'BCR (2)',
                })
                headers = list(res_df.columns)
                td = [headers]
                for _, row in res_df.iterrows():
                    fr = [str(row.iloc[0])]
                    for col, val in zip(headers[1:], row.iloc[1:]):
                        col_lower = col.lower()
                        try:
                            fval = float(val)
                            if 'bcr' in col_lower:
                                fr.append(f"{fval:.2f}")
                            else:
                                fr.append(f"${fval:,.0f}")
                        except: fr.append(str(val))
                col_widths = [usable_w / len(headers)] * len(headers)

            else:
                headers = list(inp_df.columns)
                td = [headers]
                for _, row in inp_df.iterrows():
                    fr = [str(row.iloc[0])]
                    for val in row.iloc[1:]:
                        try:    fr.append(f"{float(val):,.1f}%")
                        except: fr.append(str(val))
                    td.append(fr)
                col_widths = [usable_w / len(headers)] * len(headers)

            t = Table(td, colWidths=col_widths, repeatRows=1)
            t.setStyle(_table_style(n_label_cols=2))
            # Wrap heading + table so heading never orphans at page bottom
            elements.append(KeepTogether(sens_heading + [t]))

        except Exception:
            # Fallback: separate tables
            if sensitivity_inputs is not None:
                elements += sens_heading + _subsection_heading("Sensitivity Test Parameters")
                inp_df2 = sensitivity_inputs.reset_index()
                td = [list(inp_df2.columns)]
                for _, row in inp_df2.iterrows():
                    fr = [str(row.iloc[0])]
                    for val in row.iloc[1:]:
                        try:    fr.append(f"{float(val):,.1f}%")
                        except: fr.append(str(val))
                    td.append(fr)
                col_w = usable_w / len(td[0])
                t = Table(td, colWidths=[col_w]*len(td[0]), repeatRows=1)
                t.setStyle(_table_style(n_label_cols=1))
                elements.append(t)
                elements.append(Spacer(1, 10))
            if sensitivity_results is not None:
                elements += _subsection_heading("Sensitivity Test Results")
                res_df2 = sensitivity_results.reset_index()
                td = [list(res_df2.columns)]
                for _, row in res_df2.iterrows():
                    fr = [str(row.iloc[0])]
                    for col, val in zip(list(res_df2.columns)[1:], row.iloc[1:]):
                        col_lower = str(col).lower()
                        try:
                            fval = float(val)
                            if 'bcr' in col_lower:  fr.append(f"{fval:.2f}")
                            elif 'value' in col_lower or 'npv' in col_lower: fr.append(f"${fval:,.0f}")
                            else: fr.append(f"{fval:.2f}")
                        except: fr.append(str(val))
                    td.append(fr)
                col_w = usable_w / len(td[0])
                t = Table(td, colWidths=[col_w]*len(td[0]), repeatRows=1)
                t.setStyle(_table_style(n_label_cols=1))
                elements.append(t)

        elements.append(Spacer(1, 14))

    # ═══════════════════════════════════════════════════════════════════════
    # APPENDIX – Detailed benefit breakdowns
    # ═══════════════════════════════════════════════════════════════════════
    has_appendix = (discounted_benefits is not None or per_trip_benefits is not None)
    if has_appendix:
        elements.append(PageBreak())
        elements += _section_heading("Appendix: Detailed Benefit Breakdown")

    # ── detailed benefits (rows = benefit×mode, columns = year bands) ─────
    if discounted_benefits is not None:
        elements += _subsection_heading("Discounted Benefits by Benefit Type and Mode")

        df = discounted_benefits.copy()
        all_levels = (list(df.index.names) if isinstance(df.index, pd.MultiIndex)
                        else [df.index.name])
        preferred    = [l for l in ['Benefit', 'Mode'] if l in all_levels]
        group_levels = preferred or [n for n in all_levels if n is not None]
        df = df.groupby(level=group_levels).sum().reset_index()

        if isinstance(df.columns, pd.MultiIndex):
            df.columns = [' / '.join(str(c) for c in col).strip(' /')
                            for col in df.columns]

        n_lbl = len(group_levels)
        headers = list(df.columns)
        td = [headers]
        for _, row in df.iterrows():
            fr = [str(row[c]) for c in df.columns[:n_lbl]]
            for val in row.iloc[n_lbl:]:
                try:    fr.append(f"${float(val):,.0f}")
                except: fr.append(str(val))
            td.append(fr)

        numeric_sum = df.iloc[:, n_lbl:].sum()
        td.append(['Total'] + [''] * (n_lbl - 1) +
                    [f"${v:,.0f}" for v in numeric_sum])

        col_w = usable_w / len(headers)
        t = Table(td, colWidths=[col_w] * len(headers), repeatRows=1)
        t.setStyle(_table_style(n_label_cols=n_lbl, has_total_row=True))
        elements.append(t)
        elements.append(Spacer(1, 14))

    # ── per-trip benefits ─────────────────────────────────────────────────
    if per_trip_benefits is not None:
        elements += _subsection_heading("Per-Trip Benefits")

        df = _flatten_df(per_trip_benefits).reset_index()
        headers = list(df.columns)
        td = [headers]
        for _, row in df.iterrows():
            fr = [str(row.iloc[0])]
            for val in row.iloc[1:]:
                try:    fr.append(f"${float(val):,.2f}")
                except: fr.append(str(val))
            td.append(fr)

        col_w = usable_w / len(headers)
        t = Table(td, colWidths=[col_w] * len(headers), repeatRows=1)
        t.setStyle(_table_style(n_label_cols=1))
        elements.append(t)
        elements.append(Spacer(1, 14))

    # ── build ─────────────────────────────────────────────────────────────
    doc.build(elements)
    return buffer
