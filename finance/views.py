import json
from collections import defaultdict
from datetime import timedelta
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.db.models.functions import TruncMonth
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import DebtForm, RegisterForm, TransactionForm, WorkEntryDynamicForm, WorkplaceForm
from .models import CURRENCY_CHOICES, CustomField, Debt, Formula, Transaction, WorkEntry, Workplace
from . import pdf

MONTHS_UZ = ['Yan', 'Fev', 'Mar', 'Apr', 'May', 'Iyn', 'Iyl', 'Avg', 'Sen', 'Okt', 'Noy', 'Dek']
CUR_LABELS = dict(CURRENCY_CHOICES)


def _by_currency(qs):
    """Queryset summalarini valyuta bo'yicha guruhlaydi: [{'label': 'so'm', 'total': ...}]"""
    field = 'price' if qs.model is WorkEntry else 'amount'
    rows = qs.values('currency').annotate(s=Sum(field)).order_by('currency')
    return [{'label': CUR_LABELS.get(r['currency'], r['currency']), 'total': r['s']} for r in rows]


def _work_totals(entries):
    """Ishxona yozuvlari bo'yicha: to'lanishi kerak / to'langan / qoldiq (valyuta kesimida)."""
    sums = defaultdict(lambda: {'due': Decimal(0), 'paid': Decimal(0)})
    for e in entries:
        s = sums[e.get_currency_display()]
        s['due'] += e.total_due
        s['paid'] += e.paid_amount or Decimal(0)
    return [
        {'label': label, 'due': s['due'], 'paid': s['paid'], 'remaining': s['due'] - s['paid']}
        for label, s in sums.items()
    ]


def register(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    form = RegisterForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, 'Xush kelibsiz! Hisobingiz yaratildi.')
        return redirect('dashboard')
    return render(request, 'finance/register.html', {'form': form})


# ---------- Dashboard ----------

@login_required
def dashboard(request):
    user = request.user
    today = timezone.localdate()

    kirim_qs = Transaction.objects.filter(user=user, type=Transaction.KIRIM)
    chiqim_qs = Transaction.objects.filter(user=user, type=Transaction.CHIQIM)

    # Balans (har bir valyuta alohida) = Kirim − Chiqim + Ishxonadan to'langan pullar
    balans = defaultdict(Decimal)
    for r in kirim_qs.values('currency').annotate(s=Sum('amount')):
        balans[r['currency']] += r['s'] or Decimal(0)
    for r in chiqim_qs.values('currency').annotate(s=Sum('amount')):
        balans[r['currency']] -= r['s'] or Decimal(0)
    for r in WorkEntry.objects.filter(user=user).values('currency').annotate(s=Sum('paid_amount')):
        balans[r['currency']] += r['s'] or Decimal(0)
    _order = {'som': 0, 'karta': 1, 'usd': 2, 'eur': 3}
    balans_list = [
        {'label': CUR_LABELS.get(c, c), 'total': t}
        for c, t in sorted(balans.items(), key=lambda kv: _order.get(kv[0], 9))
    ]

    qarzlarim_qs = Debt.objects.filter(user=user, direction=Debt.OLGANMAN, is_paid=False)
    haqlarim_qs = Debt.objects.filter(user=user, direction=Debt.BERGANMAN, is_paid=False)
    work_qs = WorkEntry.objects.filter(user=user)

    # Eslatmalar: muddati kelgan yoki o'tgan to'lanmagan qarzlar
    due_debts = Debt.objects.filter(user=user, is_paid=False, due_date__lte=today)
    upcoming = Debt.objects.filter(user=user, is_paid=False, due_date__gt=today, due_date__lte=today + timedelta(days=3))

    # --- Diagramma 1: so'nggi 6 oy kirim vs chiqim (so'mda) ---
    start = (today.replace(day=1) - timedelta(days=170)).replace(day=1)
    monthly = (
        Transaction.objects.filter(user=user, date__gte=start, currency='som')
        .annotate(m=TruncMonth('date'))
        .values('m', 'type')
        .annotate(total=Sum('amount'))
    )
    labels, kirim_data, chiqim_data = [], [], []
    buckets = {}
    for row in monthly:
        buckets[(row['m'].year, row['m'].month, row['type'])] = float(row['total'])
    cursor = start
    while cursor <= today:
        labels.append(f'{MONTHS_UZ[cursor.month - 1]} {cursor.year}')
        kirim_data.append(buckets.get((cursor.year, cursor.month, 'kirim'), 0))
        chiqim_data.append(buckets.get((cursor.year, cursor.month, 'chiqim'), 0))
        cursor = (cursor.replace(day=28) + timedelta(days=4)).replace(day=1)

    # --- Diagramma 2: joriy oy chiqim kategoriyalari (so'mda) ---
    month_start = today.replace(day=1)
    cats = (
        Transaction.objects.filter(user=user, type=Transaction.CHIQIM, date__gte=month_start, currency='som')
        .values('category')
        .annotate(total=Sum('amount'))
        .order_by('-total')[:8]
    )
    cat_labels = [c['category'] for c in cats]
    cat_data = [float(c['total']) for c in cats]

    qarz_som = qarzlarim_qs.filter(currency='som').aggregate(s=Sum('amount'))['s'] or Decimal(0)
    haq_som = haqlarim_qs.filter(currency='som').aggregate(s=Sum('amount'))['s'] or Decimal(0)

    context = {
        'balans_list': balans_list,
        'kirim_list': _by_currency(kirim_qs),
        'chiqim_list': _by_currency(chiqim_qs),
        'qarzlarim_list': _by_currency(qarzlarim_qs),
        'haqlarim_list': _by_currency(haqlarim_qs),
        'work_list': _by_currency(work_qs),
        'due_debts': due_debts, 'upcoming': upcoming,
        'chart_labels': json.dumps(labels),
        'chart_kirim': json.dumps(kirim_data),
        'chart_chiqim': json.dumps(chiqim_data),
        'cat_labels': json.dumps(cat_labels),
        'cat_data': json.dumps(cat_data),
        'debt_compare': json.dumps([float(qarz_som), float(haq_som)]),
        'recent': Transaction.objects.filter(user=user).order_by('-date', '-created_at')[:6],
    }
    return render(request, 'finance/dashboard.html', context)


# ---------- Tranzaksiyalar ----------

def _tx_context(request, tx_type, title):
    qs = Transaction.objects.filter(user=request.user, type=tx_type)
    return {'items': qs, 'totals': _by_currency(qs), 'tx_type': tx_type, 'title': title}


@login_required
def kirimlar(request):
    return render(request, 'finance/transactions.html', _tx_context(request, Transaction.KIRIM, 'Kirimlar'))


@login_required
def chiqimlar(request):
    return render(request, 'finance/transactions.html', _tx_context(request, Transaction.CHIQIM, 'Chiqimlar'))


@login_required
def transaction_add(request, tx_type):
    if tx_type not in (Transaction.KIRIM, Transaction.CHIQIM):
        return redirect('dashboard')
    form = TransactionForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        tx = form.save(commit=False)
        tx.user = request.user
        tx.type = tx_type
        tx.save()
        messages.success(request, 'Yozuv qo‘shildi.')
        return redirect('kirimlar' if tx_type == Transaction.KIRIM else 'chiqimlar')
    title = 'Kirim qo‘shish' if tx_type == Transaction.KIRIM else 'Chiqim qo‘shish'
    return render(request, 'finance/transaction_form.html', {'form': form, 'title': title})


@login_required
def transaction_edit(request, pk):
    tx = get_object_or_404(Transaction, pk=pk, user=request.user)
    form = TransactionForm(request.POST or None, instance=tx)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Yozuv yangilandi.')
        return redirect('kirimlar' if tx.type == Transaction.KIRIM else 'chiqimlar')
    title = 'Kirimni tahrirlash' if tx.type == Transaction.KIRIM else 'Chiqimni tahrirlash'
    return render(request, 'finance/transaction_form.html', {'form': form, 'title': title})


@login_required
def transaction_delete(request, pk):
    tx = get_object_or_404(Transaction, pk=pk, user=request.user)
    if request.method == 'POST':
        redirect_to = 'kirimlar' if tx.type == Transaction.KIRIM else 'chiqimlar'
        tx.delete()
        messages.success(request, 'Yozuv o‘chirildi.')
        return redirect(redirect_to)
    return redirect('dashboard')


# ---------- Qarzlar ----------

def _debt_context(request, direction, title):
    qs = Debt.objects.filter(user=request.user, direction=direction)
    return {'items': qs, 'totals': _by_currency(qs.filter(is_paid=False)), 'direction': direction, 'title': title}


@login_required
def qarzlarim(request):
    return render(request, 'finance/debts.html', _debt_context(request, Debt.OLGANMAN, 'Qarzlarim'))


@login_required
def mendan_qarzdorlar(request):
    return render(request, 'finance/debts.html', _debt_context(request, Debt.BERGANMAN, 'Mendan qarzi borlar'))


@login_required
def debt_add(request, direction):
    if direction not in (Debt.OLGANMAN, Debt.BERGANMAN):
        return redirect('dashboard')
    form = DebtForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        debt = form.save(commit=False)
        debt.user = request.user
        debt.direction = direction
        debt.save()
        messages.success(request, 'Qarz yozuvi qo‘shildi. Muddat kelganda bosh sahifada eslatma chiqadi.')
        return redirect('qarzlarim' if direction == Debt.OLGANMAN else 'mendan_qarzdorlar')
    title = 'Qarz olganimni kiritish' if direction == Debt.OLGANMAN else 'Qarz berganimni kiritish'
    return render(request, 'finance/debt_form.html', {'form': form, 'title': title})


@login_required
def debt_edit(request, pk):
    debt = get_object_or_404(Debt, pk=pk, user=request.user)
    form = DebtForm(request.POST or None, instance=debt)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Yozuv yangilandi.')
        return redirect('qarzlarim' if debt.direction == Debt.OLGANMAN else 'mendan_qarzdorlar')
    return render(request, 'finance/debt_form.html', {'form': form, 'title': 'Qarzni tahrirlash'})


@login_required
def debt_toggle_paid(request, pk):
    debt = get_object_or_404(Debt, pk=pk, user=request.user)
    if request.method == 'POST':
        debt.is_paid = not debt.is_paid
        debt.paid_date = timezone.localdate() if debt.is_paid else None
        debt.save()
        messages.success(request, 'Holat yangilandi.')
    return redirect('qarzlarim' if debt.direction == Debt.OLGANMAN else 'mendan_qarzdorlar')


@login_required
def debt_delete(request, pk):
    debt = get_object_or_404(Debt, pk=pk, user=request.user)
    if request.method == 'POST':
        redirect_to = 'qarzlarim' if debt.direction == Debt.OLGANMAN else 'mendan_qarzdorlar'
        debt.delete()
        messages.success(request, 'Yozuv o‘chirildi.')
        return redirect(redirect_to)
    return redirect('dashboard')


# ---------- Ishxonalar ----------

DEFAULT_FIELDS = ['Ish nomi', 'Izoh']


def _fmt_num(v):
    try:
        v = float(v)
    except (TypeError, ValueError):
        return v
    return f'{v:,.0f}' if v == int(v) else f'{v:,.2f}'


def _operand_choices(wp):
    """Formula uchun tanlanadigan kataklar: barcha kataklar + doimiylar (sana bundan mustasno)."""
    choices = [(f'cf_{cf.id}', cf.name) for cf in wp.custom_fields.all()]
    choices += [('price', 'To‘lov summasi'), ('paid_amount', 'To‘langan summa'), ('remaining', 'Qoldiq')]
    return choices


def _parse_options(raw):
    """'Avans, Kelishilgan, m2 ga' -> ['Avans', 'Kelishilgan', 'm2 ga']"""
    seen, out = set(), []
    for part in (raw or '').split(','):
        p = part.strip()[:100]
        if p and p.lower() not in seen:
            seen.add(p.lower())
            out.append(p)
    return out[:30]  # yangi ishxonaning standart kataklari (+ Narx, Valyuta, Sana doim bor)


@login_required
def ishxona(request):
    """Ishxonalar ro'yxati (bir nechta bo'lishi mumkin)."""
    workplaces = Workplace.objects.filter(user=request.user).prefetch_related('entries')
    data = []
    for wp in workplaces:
        entries = list(wp.entries.all())
        data.append({'wp': wp, 'count': len(entries), 'totals': _work_totals(entries)})
    return render(request, 'finance/work.html', {'workplaces': data})


@login_required
def workplace_add(request):
    form = WorkplaceForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        wp = form.save(commit=False)
        wp.user = request.user
        wp.save()
        for i, name in enumerate(DEFAULT_FIELDS, start=1):
            CustomField.objects.create(workplace=wp, name=name, order=i)
        messages.success(request, f'«{wp.name}» ishxonasi yaratildi. Kataklarni Sozlamalar bo‘limida moslashingiz mumkin.')
        return redirect('ishxona_detail', pk=wp.pk)
    return render(request, 'finance/workplace_form.html', {'form': form, 'title': 'Yangi ishxona yaratish'})


@login_required
def workplace_delete(request, pk):
    wp = get_object_or_404(Workplace, pk=pk, user=request.user)
    if request.method == 'POST':
        wp.delete()
        messages.success(request, 'Ishxona va uning barcha yozuvlari o‘chirildi.')
    return redirect('ishxona')


# --- Sozlamalar: kataklarni boshqarish ---

@login_required
def workplace_settings(request, pk):
    wp = get_object_or_404(Workplace, pk=pk, user=request.user)
    fields = list(wp.custom_fields.all())
    return render(request, 'finance/workplace_settings.html', {
        'wp': wp, 'fields': fields,
        'formulas': wp.formulas.all(),
        'operand_choices': _operand_choices(wp),
        'operators': Formula.OPERATORS,
    })


@login_required
def workplace_rename(request, pk):
    wp = get_object_or_404(Workplace, pk=pk, user=request.user)
    if request.method == 'POST':
        name = (request.POST.get('name') or '').strip()[:150]
        if name:
            wp.name = name
            wp.save()
            messages.success(request, 'Ishxona nomi yangilandi.')
        else:
            messages.error(request, 'Nom bo‘sh bo‘lishi mumkin emas.')
    return redirect('ishxona_sozlamalar', pk=wp.pk)


@login_required
def field_add(request, pk):
    wp = get_object_or_404(Workplace, pk=pk, user=request.user)
    if request.method == 'POST':
        name = (request.POST.get('name') or '').strip()[:100]
        if name:
            last = wp.custom_fields.order_by('-order').first()
            CustomField.objects.create(
                workplace=wp, name=name, order=(last.order + 1) if last else 1,
                options=_parse_options(request.POST.get('options')),
            )
            messages.success(request, f'«{name}» katagi qo‘shildi.')
        else:
            messages.error(request, 'Katakcha nomi bo‘sh bo‘lishi mumkin emas.')
    return redirect('ishxona_sozlamalar', pk=wp.pk)


@login_required
def field_rename(request, pk):
    cf = get_object_or_404(CustomField, pk=pk, workplace__user=request.user)
    if request.method == 'POST':
        name = (request.POST.get('name') or '').strip()[:100]
        if name:
            cf.name = name
            cf.options = _parse_options(request.POST.get('options'))
            cf.save()
            messages.success(request, 'Katakcha yangilandi.')
        else:
            messages.error(request, 'Katakcha nomi bo‘sh bo‘lishi mumkin emas.')
    return redirect('ishxona_sozlamalar', pk=cf.workplace_id)


@login_required
def field_delete(request, pk):
    cf = get_object_or_404(CustomField, pk=pk, workplace__user=request.user)
    if request.method == 'POST':
        wp_id = cf.workplace_id
        cf.delete()
        messages.success(request, 'Katakcha o‘chirildi.')
        return redirect('ishxona_sozlamalar', pk=wp_id)
    return redirect('ishxona')


def _formulas_json(wp):
    return json.dumps([
        {'name': fm.name, 'a': fm.operand_a, 'op': fm.operator, 'b': fm.operand_b}
        for fm in wp.formulas.all()
    ])


def _valid_formula_input(wp, post):
    name = (post.get('name') or '').strip()[:100]
    a = post.get('operand_a') or ''
    b = post.get('operand_b') or ''
    op = post.get('operator') or ''
    allowed = dict(_operand_choices(wp))
    if name and a in allowed and b in allowed and op in '+-*/' and len(op) == 1:
        return name, a, op, b
    return None


@login_required
def formula_add(request, pk):
    wp = get_object_or_404(Workplace, pk=pk, user=request.user)
    if request.method == 'POST':
        parsed = _valid_formula_input(wp, request.POST)
        if parsed:
            name, a, op, b = parsed
            Formula.objects.create(workplace=wp, name=name, operand_a=a, operator=op, operand_b=b)
            messages.success(request, f'«{name}» formulasi qo‘shildi.')
        else:
            messages.error(request, 'Formula to‘liq emas: nom, ikkala katak va amalni tanlang.')
    return redirect('ishxona_sozlamalar', pk=wp.pk)


@login_required
def formula_update(request, pk):
    formula = get_object_or_404(Formula, pk=pk, workplace__user=request.user)
    if request.method == 'POST':
        parsed = _valid_formula_input(formula.workplace, request.POST)
        if parsed:
            formula.name, formula.operand_a, formula.operator, formula.operand_b = parsed
            formula.save()
            messages.success(request, 'Formula yangilandi.')
        else:
            messages.error(request, 'Formula to‘liq emas.')
    return redirect('ishxona_sozlamalar', pk=formula.workplace_id)


@login_required
def formula_delete(request, pk):
    formula = get_object_or_404(Formula, pk=pk, workplace__user=request.user)
    if request.method == 'POST':
        wp_id = formula.workplace_id
        formula.delete()
        messages.success(request, 'Formula o‘chirildi.')
        return redirect('ishxona_sozlamalar', pk=wp_id)
    return redirect('ishxona')


# --- Yozuvlar ---

@login_required
def ishxona_detail(request, pk):
    wp = get_object_or_404(Workplace, pk=pk, user=request.user)
    fields = list(wp.custom_fields.all())
    formulas = list(wp.formulas.all())
    entries = list(wp.entries.all())
    rows = [
        {
            'e': e,
            'values': [(e.custom_data or {}).get(str(cf.id), '') for cf in fields],
            'fvals': [_fmt_num(fm.compute(e)) for fm in formulas],
        }
        for e in entries
    ]
    labels = dict(_operand_choices(wp))
    fheads = [
        {'f': fm, 'expr': f'{labels.get(fm.operand_a, "?")} {Formula.OP_SYMBOLS[fm.operator]} {labels.get(fm.operand_b, "?")}'}
        for fm in formulas
    ]
    return render(request, 'finance/workplace_detail.html', {
        'wp': wp, 'fields': fields, 'rows': rows, 'totals': _work_totals(entries), 'fheads': fheads,
    })


@login_required
def work_add(request, wp_pk):
    wp = get_object_or_404(Workplace, pk=wp_pk, user=request.user)
    form = WorkEntryDynamicForm(wp, request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save(request.user)
        messages.success(request, 'Yozuv qo‘shildi.')
        return redirect('ishxona_detail', pk=wp.pk)
    return render(request, 'finance/work_form.html', {
        'form': form, 'wp': wp, 'title': f'{wp.name}: yozuv qo‘shish',
        'formulas_json': _formulas_json(wp),
    })


@login_required
def work_edit(request, pk):
    entry = get_object_or_404(WorkEntry, pk=pk, user=request.user)
    if not entry.workplace_id:
        messages.error(request, 'Bu yozuv ishxonaga biriktirilmagan.')
        return redirect('ishxona')
    form = WorkEntryDynamicForm(entry.workplace, request.POST or None, instance=entry)
    if request.method == 'POST' and form.is_valid():
        form.save(request.user, entry=entry)
        messages.success(request, 'Yozuv yangilandi.')
        return redirect('ishxona_detail', pk=entry.workplace_id)
    return render(request, 'finance/work_form.html', {
        'form': form, 'wp': entry.workplace, 'title': 'Yozuvni tahrirlash',
        'formulas_json': _formulas_json(entry.workplace),
    })


@login_required
def work_delete(request, pk):
    entry = get_object_or_404(WorkEntry, pk=pk, user=request.user)
    if request.method == 'POST':
        wp_id = entry.workplace_id
        entry.delete()
        messages.success(request, 'Yozuv o‘chirildi.')
        if wp_id:
            return redirect('ishxona_detail', pk=wp_id)
    return redirect('ishxona')


# ---------- PDF hisobotlar ----------

def _pdf_response(content, filename):
    resp = HttpResponse(content, content_type='application/pdf')
    resp['Content-Disposition'] = f'attachment; filename="{filename}"'
    return resp


@login_required
def pdf_kirimlar(request):
    qs = Transaction.objects.filter(user=request.user, type=Transaction.KIRIM)
    return _pdf_response(pdf.transactions_pdf(request.user, qs, 'Kirimlar hisoboti'), 'kirimlar.pdf')


@login_required
def pdf_chiqimlar(request):
    qs = Transaction.objects.filter(user=request.user, type=Transaction.CHIQIM)
    return _pdf_response(pdf.transactions_pdf(request.user, qs, 'Chiqimlar hisoboti'), 'chiqimlar.pdf')


@login_required
def pdf_qarzlarim(request):
    qs = Debt.objects.filter(user=request.user, direction=Debt.OLGANMAN)
    return _pdf_response(pdf.debts_pdf(request.user, qs, 'Qarzlarim hisoboti'), 'qarzlarim.pdf')


@login_required
def pdf_mendan_qarzdorlar(request):
    qs = Debt.objects.filter(user=request.user, direction=Debt.BERGANMAN)
    return _pdf_response(pdf.debts_pdf(request.user, qs, 'Mendan qarzi borlar hisoboti'), 'mendan-qarzdorlar.pdf')


@login_required
def pdf_ishxona(request, pk):
    wp = get_object_or_404(Workplace, pk=pk, user=request.user)
    content = pdf.work_pdf(request.user, wp, list(wp.entries.all()), f'{wp.name} — hisobot')
    return _pdf_response(content, f'ishxona-{wp.pk}.pdf')
