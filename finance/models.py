from django.conf import settings
from django.db import models
from django.utils import timezone

CURRENCY_CHOICES = [
    ('som', 'so‘m'),
    ('karta', 'so‘m karta'),
    ('usd', '$'),
    ('eur', '€'),
]


class Transaction(models.Model):
    KIRIM = 'kirim'
    CHIQIM = 'chiqim'
    TYPE_CHOICES = [
        (KIRIM, 'Kirim'),
        (CHIQIM, 'Chiqim'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='transactions')
    type = models.CharField('Turi', max_length=10, choices=TYPE_CHOICES)
    category = models.CharField('Kategoriya', max_length=100, help_text='Masalan: Oziq-ovqat, Transport, Maosh')
    amount = models.DecimalField('Summa', max_digits=14, decimal_places=2)
    currency = models.CharField('Valyuta', max_length=5, choices=CURRENCY_CHOICES, default='som')
    date = models.DateField('Sana', default=timezone.localdate)
    note = models.CharField('Izoh', max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['date', 'created_at']
        verbose_name = 'Tranzaksiya'
        verbose_name_plural = 'Tranzaksiyalar'

    def __str__(self):
        return f'{self.get_type_display()}: {self.amount} ({self.category})'


class Debt(models.Model):
    OLGANMAN = 'olganman'      # men qarz olganman -> qarzlarim
    BERGANMAN = 'berganman'    # men qarz berganman -> mendan qarzi borlar
    DIRECTION_CHOICES = [
        (OLGANMAN, 'Men qarz olganman'),
        (BERGANMAN, 'Men qarz berganman'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='debts')
    direction = models.CharField('Yo‘nalishi', max_length=10, choices=DIRECTION_CHOICES)
    person = models.CharField('Kim', max_length=150, help_text='Ism yoki tavsif, masalan: Qo‘shnim Akmal')
    phone = models.CharField('Telefon', max_length=30, blank=True)
    amount = models.DecimalField('Summa', max_digits=14, decimal_places=2)
    currency = models.CharField('Valyuta', max_length=5, choices=CURRENCY_CHOICES, default='som')
    given_date = models.DateField('Berilgan/olingan sana', default=timezone.localdate)
    due_date = models.DateField('Qaytarish sanasi')
    reminder_text = models.CharField(
        'Eslatma matni', max_length=255, blank=True,
        help_text='Muddat kelganda ekranda chiqadigan xabar'
    )
    note = models.TextField('Izoh', blank=True)
    is_paid = models.BooleanField('To‘langan', default=False)
    paid_date = models.DateField('To‘langan sana', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['is_paid', 'due_date']
        verbose_name = 'Qarz'
        verbose_name_plural = 'Qarzlar'

    def __str__(self):
        return f'{self.person} — {self.amount}'

    @property
    def is_due(self):
        return (not self.is_paid) and self.due_date <= timezone.localdate()

    @property
    def days_left(self):
        return (self.due_date - timezone.localdate()).days

    @property
    def display_reminder(self):
        if self.reminder_text:
            return self.reminder_text
        cur = self.get_currency_display()
        if self.direction == self.BERGANMAN:
            return f'{self.person} bugun sizga {self.amount:,.0f} {cur} qaytarishi kerak.'
        return f'Bugun {self.person}ga {self.amount:,.0f} {cur} qaytarishingiz kerak.'


class Workplace(models.Model):
    """Foydalanuvchining ishxonasi — bir nechta bo'lishi mumkin."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='workplaces')
    name = models.CharField('Ishxona nomi', max_length=150, help_text='Masalan: Arxitektura byurosi')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']
        verbose_name = 'Ishxona'
        verbose_name_plural = 'Ishxonalar'

    def __str__(self):
        return self.name


class CustomField(models.Model):
    """Ishxonaning Sozlamalar bo'limida foydalanuvchi o'zi yaratadigan katakchalar.
    Narx, valyuta va sana doim mavjud; qolgan barcha kataklar shu yerda boshqariladi."""
    workplace = models.ForeignKey(Workplace, on_delete=models.CASCADE, related_name='custom_fields')
    name = models.CharField('Katakcha nomi', max_length=100)
    options = models.JSONField(
        'Tanlov qiymatlari', default=list, blank=True,
        help_text='Bo‘sh bo‘lsa — oddiy matn katagi; to‘ldirilsa — select (masalan: Avans, Kelishilgan, m2 ga)')
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order', 'id']
        verbose_name = 'Katakcha'
        verbose_name_plural = 'Katakchalar'

    def __str__(self):
        return f'{self.workplace.name}: {self.name}'


class Formula(models.Model):
    """Excel uslubidagi formula: ikkita katak orasidagi matematik amal.
    Natija jadvalda alohida ustun bo'lib avtomatik hisoblanadi."""
    OPERATORS = [
        ('+', '+ (qo‘shish)'),
        ('-', '− (ayirish)'),
        ('*', '× (ko‘paytirish)'),
        ('/', '÷ (bo‘lish)'),
    ]
    OP_SYMBOLS = {'+': '+', '-': '−', '*': '×', '/': '÷'}

    workplace = models.ForeignKey(Workplace, on_delete=models.CASCADE, related_name='formulas')
    name = models.CharField('Natija ustuni nomi', max_length=100)
    operand_a = models.CharField('1-katak', max_length=30)   # 'cf_<id>' | 'price' | 'paid_amount' | 'remaining'
    operator = models.CharField('Amal', max_length=1, choices=OPERATORS)
    operand_b = models.CharField('2-katak', max_length=30)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['id']
        verbose_name = 'Formula'
        verbose_name_plural = 'Formulalar'

    def __str__(self):
        return f'{self.workplace.name}: {self.name}'

    def _operand_value(self, entry, key):
        if key == 'price':
            return float(entry.price or 0)
        if key == 'paid_amount':
            return float(entry.paid_amount or 0)
        if key == 'remaining':
            return float(entry.remaining or 0)
        if key.startswith('cf_'):
            raw = (entry.custom_data or {}).get(key[3:], '')
            try:
                return float(str(raw).replace(',', '.').replace(' ', ''))
            except (TypeError, ValueError):
                return 0.0
        return 0.0

    def compute(self, entry):
        """Yozuv uchun formula natijasini hisoblaydi. Raqam bo'lmagan qiymat = 0."""
        a = self._operand_value(entry, self.operand_a)
        b = self._operand_value(entry, self.operand_b)
        if self.operator == '+':
            return a + b
        if self.operator == '-':
            return a - b
        if self.operator == '*':
            return a * b
        if self.operator == '/':
            return a / b if b else 0.0
        return 0.0

    def operand_label(self, key, choices_map):
        return choices_map.get(key, '?')


class WorkEntry(models.Model):
    """Ishxona yozuvi: foydalanuvchi sozlagan kataklar + narx/valyuta/to'lov."""
    KV = 'kv'
    XONABAY = 'xonabay'
    KELISHILGAN = 'kelishilgan'
    TYPE_CHOICES = [
        (KV, 'Kv (m²)'),
        (XONABAY, 'Xonabay'),
        (KELISHILGAN, 'Kelishilgan'),
    ]
    AVANS = 'avans'
    BUTUN = 'butun'
    KARTA = 'karta'
    PAY_CHOICES = [
        (AVANS, 'Avans'),
        (BUTUN, 'Butun'),
        (KARTA, 'Karta'),
    ]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='work_entries')
    workplace = models.ForeignKey(Workplace, on_delete=models.CASCADE, related_name='entries',
                                  null=True, blank=True, verbose_name='Ishxona')
    job_name = models.CharField('Ish nomi', max_length=150, default='', blank=True,
                                help_text='Masalan: 3 xonali kvartira loyihasi')
    description = models.TextField('Ish haqida', blank=True, default='')
    price_type = models.CharField('Hisob turi', max_length=15, choices=TYPE_CHOICES, default=KELISHILGAN)
    pay_type = models.CharField('Haq turi', max_length=10, choices=PAY_CHOICES, default=BUTUN)
    quantity = models.DecimalField('Qiymat', max_digits=12, decimal_places=2, default=1)
    custom_data = models.JSONField('Sozlangan kataklar qiymatlari', default=dict, blank=True)
    currency = models.CharField('Valyuta', max_length=5, choices=CURRENCY_CHOICES, default='som')
    price = models.DecimalField('Narx (summa)', max_digits=14, decimal_places=2)
    paid_amount = models.DecimalField('To‘langan summa', max_digits=14, decimal_places=2, default=0,
                                      help_text='Keyinchalik tahrirlab oshirib borishingiz mumkin')
    note = models.CharField('Izoh', max_length=255, blank=True)
    date = models.DateField('Sana', default=timezone.localdate)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['date', 'created_at']
        verbose_name = 'Ishxona yozuvi'
        verbose_name_plural = 'Ishxona yozuvlari'

    def __str__(self):
        return f'{self.job_name or self.get_price_type_display()}: {self.quantity} — {self.price}'

    @property
    def quantity_unit(self):
        if self.price_type == self.KV:
            return 'm²'
        if self.price_type == self.XONABAY:
            return 'xona'
        return ''

    @property
    def total_due(self):
        """To'lanishi kerak = Narx."""
        return self.price or 0

    @property
    def remaining(self):
        """Qoldiq = To'lanishi kerak − To'langan."""
        return self.total_due - (self.paid_amount or 0)

    @property
    def is_fully_paid(self):
        return self.remaining <= 0
