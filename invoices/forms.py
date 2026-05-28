from django import forms
from django.forms import inlineformset_factory

from .models import Invoice, InvoiceLine


class InvoiceForm(forms.ModelForm):
    class Meta:
        model = Invoice
        fields = ['doc_date', 'customer', 'vat_percent', 'notes']
        widgets = {
            'doc_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'customer': forms.Select(attrs={'class': 'form-select'}),
            'vat_percent': forms.NumberInput(attrs={'class': 'form-control text-end', 'step': '0.01', 'min': '0'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }


class InvoiceLineForm(forms.ModelForm):
    class Meta:
        model = InvoiceLine
        fields = ['product', 'qty', 'unit_price']
        widgets = {
            'product': forms.Select(attrs={'class': 'form-select form-select-sm line-product'}),
            'qty': forms.NumberInput(attrs={'class': 'form-control form-control-sm text-end line-qty', 'step': '0.01', 'min': '0'}),
            'unit_price': forms.NumberInput(attrs={'class': 'form-control form-control-sm text-end line-price', 'step': '0.01', 'min': '0'}),
        }


InvoiceLineFormSet = inlineformset_factory(
    Invoice,
    InvoiceLine,
    form=InvoiceLineForm,
    extra=1,
    can_delete=True,
    min_num=0,
    validate_min=False,
)
