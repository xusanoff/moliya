"""Bo'limlar bo'yicha PDF hisobotlar (reportlab)."""
import io
import os
from collections import defaultdict
from datetime import date
from decimal import Decimal

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer

FONT = 'Helvetica'
FONT_BOLD = 'Helvetica-Bold'

# Unicode (o', g', kirill) uchun DejaVu shriftini ro'yxatdan o'tkazamiz
_BASE = os.path.dirname(os.path.abspath(__file__))
_FONT_CANDIDATES = [
    (os.path.join(_BASE, 'fonts', 'DejaVuSans.ttf'),
     os.path.join(_BASE, 'fonts', 'DejaVuSans-Bold.ttf')),
    ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',
     '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'),
    ('C:/Windows/Fonts/DejaVuSans.ttf', 'C:/Windows/Fonts/DejaVuSans-Bold.ttf'),
    ('C:/Windows/Fonts/arial.ttf', 'C:/Windows/Fonts/arialbd.ttf'),
]
for regular, bold in _FONT_CANDIDATES:
    if os.path.exists(regular):
        try:
            pdfmetrics.registerFont(TTFont('AppFont', regular))
            pdfmetrics.registerFont(TTFont('AppFont-Bold', bold if os.path.exists(bold) else regular))
            FONT, FONT_BOLD = 'AppFont', 'AppFont-Bold'
            break
        except Exception:
            pass

INK = colors.HexColor('#101816')
HEAD_BG = colors.HexColor('#0E5A46')
ROW_ALT = colors.HexColor('#F2F6F4')
LINE = colors.HexColor('#D7DEDB')


def _fmt(amount):
    v = float(amount)
    if v == int(v):
        return f'{v:,.0f}'
    return f'{v:,.2f}'


def _totals_str(items, amount_attr='amount'):
    """Valyuta bo'yicha jami: '1,500,000 so'm · 200 $'"""
    sums = defaultdict(Decimal)
    for obj in items:
        sums[obj.get_currency_display()] += getattr(obj, amount_attr)
    return ' · '.join(f'{_fmt(total)} {cur}' for cur, total in sums.items()) or '0'


def build_pdf(title, subtitle, headers, rows, footer_rows=None, pagesize=A4):
    """Umumiy jadval-PDF generatori."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=pagesize,
        leftMargin=14 * mm, rightMargin=14 * mm, topMargin=16 * mm, bottomMargin=14 * mm,
        title=title,
    )
    h1 = ParagraphStyle('h1', fontName=FONT_BOLD, fontSize=17, textColor=INK, spaceAfter=2)
    sub = ParagraphStyle('sub', fontName=FONT, fontSize=9.5, textColor=colors.HexColor('#5A6B65'), spaceAfter=10)
    cell = ParagraphStyle('cell', fontName=FONT, fontSize=9, textColor=INK, leading=12)

    story = [
        Paragraph(title, h1),
        Paragraph(subtitle, sub),
        Spacer(1, 2 * mm),
    ]

    data = [headers] + [[Paragraph(str(c), cell) for c in row] for row in rows]
    if footer_rows:
        data += [[Paragraph(str(c), cell) for c in row] for row in footer_rows]

    table = Table(data, repeatRows=1, hAlign='LEFT')
    style = [
        ('FONTNAME', (0, 0), (-1, 0), FONT_BOLD),
        ('FONTSIZE', (0, 0), (-1, 0), 9),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('BACKGROUND', (0, 0), (-1, 0), HEAD_BG),
        ('LINEBELOW', (0, 0), (-1, -1), 0.4, LINE),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('LEFTPADDING', (0, 0), (-1, -1), 7),
        ('RIGHTPADDING', (0, 0), (-1, -1), 7),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, ROW_ALT]),
    ]
    if footer_rows:
        start = len(data) - len(footer_rows)
        style += [
            ('FONTNAME', (0, start), (-1, -1), FONT_BOLD),
            ('BACKGROUND', (0, start), (-1, -1), colors.HexColor('#E7EFEC')),
        ]
    table.setStyle(TableStyle(style))
    story.append(table)

    footer_note = ParagraphStyle('fn', fontName=FONT, fontSize=8, textColor=colors.HexColor('#8A9691'), spaceBefore=10)
    story.append(Paragraph(f'Hisobot sanasi: {date.today().strftime("%d.%m.%Y")} · Moliya tizimi', footer_note))

    doc.build(story)
    buf.seek(0)
    return buf.read()


def transactions_pdf(user, qs, title):
    rows = [
        [i + 1, t.date.strftime('%d.%m.%Y'), t.category,
         f'{_fmt(t.amount)} {t.get_currency_display()}', t.note or '—']
        for i, t in enumerate(qs)
    ]
    footer = [['', '', 'JAMI', _totals_str(qs), f'{qs.count()} ta yozuv']]
    return build_pdf(
        title,
        f'Foydalanuvchi: {user.username}',
        ['№', 'Sana', 'Kategoriya', 'Summa', 'Izoh'],
        rows, footer,
    )


def debts_pdf(user, qs, title):
    rows = []
    for i, d in enumerate(qs):
        status = 'To‘langan' if d.is_paid else ('Muddati o‘tgan!' if d.is_due else f'{d.days_left} kun qoldi')
        rows.append([
            i + 1, d.person, d.phone or '—',
            f'{_fmt(d.amount)} {d.get_currency_display()}',
            d.given_date.strftime('%d.%m.%Y'), d.due_date.strftime('%d.%m.%Y'),
            status, d.note or '—',
        ])
    unpaid = [d for d in qs if not d.is_paid]
    footer = [['', 'JAMI (to‘lanmagan)', '', _totals_str(unpaid), '', '', '', f'{qs.count()} ta yozuv']]
    return build_pdf(
        title,
        f'Foydalanuvchi: {user.username}',
        ['№', 'Kim', 'Telefon', 'Summa', 'Olingan', 'Muddat', 'Holat', 'Izoh'],
        rows, footer,
    )


def work_pdf(user, wp, entries, title):
    from collections import defaultdict as _dd
    field_list = list(wp.custom_fields.all())
    formula_list = list(wp.formulas.all())
    rows = []
    sums = _dd(lambda: {'due': Decimal(0), 'paid': Decimal(0)})
    for i, e in enumerate(entries):
        cur = e.get_currency_display()
        sums[cur]['due'] += e.total_due
        sums[cur]['paid'] += e.paid_amount or Decimal(0)
        row = [i + 1]
        data = e.custom_data or {}
        for cf in field_list:
            row.append(data.get(str(cf.id), '') or '—')
        for fm in formula_list:
            val = fm.compute(e)
            row.append(f'{val:,.0f}' if val == int(val) else f'{val:,.2f}')
        row += [
            f'{_fmt(e.price)} {cur}',
            f'{_fmt(e.paid_amount)} {cur}',
            ('0' if e.is_fully_paid else _fmt(e.remaining)) + f' {cur}',
            e.date.strftime('%d.%m.%Y'),
        ]
        rows.append(row)
    due_s = ' · '.join(f"{_fmt(v['due'])} {c}" for c, v in sums.items()) or '0'
    paid_s = ' · '.join(f"{_fmt(v['paid'])} {c}" for c, v in sums.items()) or '0'
    rem_s = ' · '.join(f"{_fmt(v['due'] - v['paid'])} {c}" for c, v in sums.items()) or '0'
    footer_row = (['', 'JAMI'] + [''] * max(len(field_list) - 1, 0) + [''] * len(formula_list)
                  + [due_s, paid_s, rem_s, f'{len(rows)} ta yozuv'])
    headers = (['№'] + [cf.name for cf in field_list] + [fm.name for fm in formula_list]
               + ['To‘lov summasi', 'To‘landi', 'Qoldiq', 'Sana'])
    return build_pdf(
        title,
        f'Foydalanuvchi: {user.username}',
        headers, rows, [footer_row],
        pagesize=landscape(A4),
    )
