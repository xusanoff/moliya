# Moliya — Shaxsiy moliyaviy boshqaruv tizimi

Django + PostgreSQL asosidagi shaxsiy moliya paneli:

- **Kirimlar / Chiqimlar** — barcha to'lovlar va daromadlarni kategoriya bilan kiritish
- **Qarzlarim** — kimdan qarz olganingiz, qachon qaytarishingiz kerakligi
- **Mendan qarzi borlar** — kimga qarz berganingiz va qaytarish sanasi
- **Eslatmalar** — qaytarish sanasi kelganda (yoki o'tib ketganda) bosh sahifada
  o'zingiz yozgan xabar avtomatik chiqadi; 3 kun qolganda ham ogohlantiradi
- **PDF hisobotlar** — har bir bo'limni alohida PDF qilib yuklab olish
- **Statistika** — 6 oylik kirim/chiqim grafigi, kategoriya bo'yicha doira diagramma, qarz balansi
- **Login/parol** — har bir foydalanuvchi faqat o'z ma'lumotlarini ko'radi

## O'rnatish

```bash
# 1. Virtual muhit
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Linux/Mac

# 2. Kutubxonalar
pip install -r requirements.txt

# 3. Sozlamalar
copy .env.example .env       # Windows (Linux: cp)
# .env ichida DATABASE_URL ni o'z PostgreSQL manzilingizga o'zgartiring
# Masalan Neon: postgresql://user:parol@ep-xxx.aws.neon.tech/moliya?sslmode=require

# 4. Bazani tayyorlash
python manage.py migrate

# 5. Ishga tushirish
python manage.py runserver
```

So'ng http://127.0.0.1:8000 ga kiring → "Ro'yxatdan o'tish" orqali hisob yarating.

Admin panel kerak bo'lsa: `python manage.py createsuperuser` → /admin/

## Eslatmalar qanday ishlaydi

Qarz qo'shayotganda **«Qaytarish sanasi»** va ixtiyoriy **«Eslatma matni»** kiritasiz.
Masalan: bugun 3-iyul, qo'shningiz 20-iyulda pul berishi kerak — 20-iyul kuni (va undan
keyin, to'langan deb belgilamaguningizcha) bosh sahifaga kirganingizda shu xabar
oltin rangli karta ko'rinishida chiqib turadi. Muddatga 3 kun qolganda ham
"Yaqinlashmoqda" ogohlantirishi ko'rinadi.

## PDF haqida

PDF'larda o'zbekcha harflar to'g'ri chiqishi uchun tizimda DejaVu Sans yoki Arial
shrifti bo'lishi kifoya (Windows va Linuxda odatda mavjud). `finance/pdf.py` da
shrift yo'llarini o'zgartirishingiz mumkin.

## Texnologiyalar

Django 5 · PostgreSQL (dj-database-url) · ReportLab (PDF) · Chart.js (diagrammalar)

## Vercel'ga deploy qilish

1. Loyihani GitHub'ga push qiling
2. vercel.com → **Add New → Project** → repo'ni tanlang (Framework: Other)
3. **Environment Variables** bo'limiga qo'shing:
   - `DATABASE_URL` — Neon connection string (`?sslmode=require` bilan)
   - `SECRET_KEY` — uzun tasodifiy satr
   - `DEBUG` — `False`
4. Deploy tugmasini bosing
5. Bazani lokal kompyuterdan Neon'ga migratsiya qiling (Vercel buni o'zi qilmaydi):
   ```bash
   set DATABASE_URL=postgresql://...neon...?sslmode=require   # Windows
   python manage.py migrate
   ```

Eslatma: PDF shriftlari `finance/fonts/` ichida keladi, Vercel'da ham o'zbekcha
harflar to'g'ri chiqadi. SQLite Vercel'da ishlamaydi — faqat tashqi PostgreSQL (Neon).
