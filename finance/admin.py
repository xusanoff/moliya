from django.contrib import admin
from .models import CustomField, Formula, Transaction, Debt, WorkEntry, Workplace


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ('user', 'type', 'category', 'amount', 'currency', 'date')
    list_filter = ('type', 'currency', 'date')
    search_fields = ('category', 'note')


@admin.register(Debt)
class DebtAdmin(admin.ModelAdmin):
    list_display = ('user', 'direction', 'person', 'amount', 'currency', 'due_date', 'is_paid')
    list_filter = ('direction', 'is_paid', 'currency')
    search_fields = ('person', 'note')


@admin.register(Workplace)
class WorkplaceAdmin(admin.ModelAdmin):
    list_display = ('user', 'name', 'created_at')
    search_fields = ('name',)


@admin.register(CustomField)
class CustomFieldAdmin(admin.ModelAdmin):
    list_display = ('workplace', 'name', 'order')


@admin.register(Formula)
class FormulaAdmin(admin.ModelAdmin):
    list_display = ('workplace', 'name', 'operand_a', 'operator', 'operand_b')


@admin.register(WorkEntry)
class WorkEntryAdmin(admin.ModelAdmin):
    list_display = ('user', 'workplace', 'price', 'paid_amount', 'currency', 'date')
    list_filter = ('currency', 'date')
