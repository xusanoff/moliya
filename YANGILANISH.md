# Yangilanish: Edit + Ishxona + Valyuta formati + Light theme

## O'zgargan/yangi fayllar (eski loyiha ustiga ko'chiring)

O'ZGARGAN:
- finance/models.py            (currency maydoni + WorkEntry modeli)
- finance/forms.py             (currency + WorkEntryForm)
- finance/views.py             (edit view'lar, Ishxona, valyuta bo'yicha jami)
- finance/urls.py              (yangi yo'llar)
- finance/pdf.py               (valyuta + Ishxona PDF)
- finance/admin.py             (WorkEntry admin)
- finance/static/finance/style.css        (light theme)
- finance/templates/finance/base.html     (Ishxona navigatsiyasi)
- finance/templates/finance/dashboard.html
- finance/templates/finance/transactions.html
- finance/templates/finance/debts.html

YANGI:
- finance/migrations/0002_debt_currency_transaction_currency_workentry.py
- finance/templatetags/__init__.py
- finance/templatetags/money.py           (10,000 format filtri)
- finance/templates/finance/work.html
- finance/templates/finance/work_form.html

## MUHIM: baza migratsiyasi

Yangi maydonlar qo'shildi, shuning uchun Neon bazasiga bir marta migrate qiling:

    set DATABASE_URL=postgresql://...neon...?sslmode=require
    python manage.py migrate

Eski ma'lumotlaringiz o'chmaydi — mavjud yozuvlarga avtomatik "so'm" valyutasi
qo'yiladi. Migrate'siz sayt 500 xato beradi (ustun topilmaydi)!

Keyin GitHub'ga push qiling — Vercel avtomatik qayta deploy qiladi.
