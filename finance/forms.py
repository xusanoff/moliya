from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.utils import timezone
from .models import CURRENCY_CHOICES, Transaction, Debt, WorkEntry, Workplace


class RegisterForm(UserCreationForm):
    class Meta:
        model = User
        fields = ('username',)


class TransactionForm(forms.ModelForm):
    class Meta:
        model = Transaction
        fields = ('category', 'amount', 'currency', 'date', 'note')
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'category': forms.TextInput(attrs={'placeholder': 'Masalan: Oziq-ovqat, Maosh, Transport'}),
            'amount': forms.NumberInput(attrs={'placeholder': '0', 'step': '0.01', 'min': '0'}),
            'note': forms.TextInput(attrs={'placeholder': 'Ixtiyoriy izoh'}),
        }


class DebtForm(forms.ModelForm):
    class Meta:
        model = Debt
        fields = ('person', 'phone', 'amount', 'currency', 'given_date', 'due_date', 'reminder_text', 'note')
        widgets = {
            'given_date': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'due_date': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
            'person': forms.TextInput(attrs={'placeholder': 'Masalan: Qo‘shnim Akmal'}),
            'phone': forms.TextInput(attrs={'placeholder': '+998 ...'}),
            'amount': forms.NumberInput(attrs={'placeholder': '0', 'step': '0.01', 'min': '0'}),
            'reminder_text': forms.TextInput(attrs={'placeholder': 'Muddat kelganda ekranda chiqadigan xabar'}),
            'note': forms.Textarea(attrs={'rows': 2, 'placeholder': 'Ixtiyoriy izoh'}),
        }


class WorkplaceForm(forms.ModelForm):
    class Meta:
        model = Workplace
        fields = ('name',)
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': 'Masalan: Arxitektura byurosi'}),
        }


class WorkEntryDynamicForm(forms.Form):
    """Ishxona yozuvi formasi: kataklar Sozlamalardan dinamik olinadi.
    Narx, valyuta, to'langan summa va sana doim mavjud."""

    def __init__(self, workplace, *args, **kwargs):
        entry = kwargs.pop('instance', None)
        super().__init__(*args, **kwargs)
        self.workplace = workplace

        for cf in workplace.custom_fields.all():
            initial = ''
            if entry:
                initial = (entry.custom_data or {}).get(str(cf.id), '')
            options = [o for o in (cf.options or []) if str(o).strip()]
            if options:
                # Sozlamalarda qiymatlar berilgan — select ko'rinishida
                choices = [('', '— tanlang —')] + [(str(o), str(o)) for o in options]
                if initial and str(initial) not in [c[0] for c in choices]:
                    choices.append((str(initial), str(initial)))  # eski qiymat yo'qolmasin
                self.fields[f'cf_{cf.id}'] = forms.ChoiceField(
                    label=cf.name, required=False, initial=initial, choices=choices,
                )
            else:
                self.fields[f'cf_{cf.id}'] = forms.CharField(
                    label=cf.name, required=False, initial=initial, max_length=500,
                    widget=forms.TextInput(attrs={'placeholder': cf.name}),
                )

        self.fields['price'] = forms.DecimalField(
            label='To‘lov summasi', min_value=0, max_digits=14, decimal_places=2,
            initial=entry.price if entry else None,
            widget=forms.NumberInput(attrs={'placeholder': '0', 'step': '0.01', 'min': '0'}),
        )
        self.fields['currency'] = forms.ChoiceField(
            label='Valyuta', choices=CURRENCY_CHOICES,
            initial=entry.currency if entry else 'som',
        )
        self.fields['paid_amount'] = forms.DecimalField(
            label='To‘langan summa', min_value=0, max_digits=14, decimal_places=2,
            required=False, initial=entry.paid_amount if entry else 0,
            help_text='Qoldiq = To‘lov summasi − To‘langan. Keyinchalik tahrirlab oshirib borishingiz mumkin',
            widget=forms.NumberInput(attrs={'placeholder': '0', 'step': '0.01', 'min': '0'}),
        )
        self.fields['date'] = forms.DateField(
            label='Sana', initial=entry.date if entry else timezone.localdate(),
            widget=forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d'),
        )

    def save(self, user, entry=None):
        cd = self.cleaned_data
        if entry is None:
            entry = WorkEntry(user=user, workplace=self.workplace)
        entry.price = cd['price']
        entry.currency = cd['currency']
        entry.paid_amount = cd['paid_amount'] or 0
        entry.date = cd['date']
        entry.custom_data = {k[3:]: (v or '') for k, v in cd.items() if k.startswith('cf_')}
        entry.save()
        return entry
