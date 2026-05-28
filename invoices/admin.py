from django.contrib import admin
from .models import Invoice, InvoiceLine


class InvoiceLineInline(admin.TabularInline):
    model = InvoiceLine
    extra = 1


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ('code', 'doc_date', 'customer', 'vat_percent', 'updated_at')
    inlines = [InvoiceLineInline]
    search_fields = ('code', 'customer__code', 'customer__name')
