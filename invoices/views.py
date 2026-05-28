import json
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.views.decorators.http import require_POST
from django.core.paginator import Paginator
from django.db import transaction
from django.http import JsonResponse

from customers.models import Customer
from products.models import Product

from .models import Invoice, InvoiceLine
from .forms import InvoiceForm, InvoiceLineFormSet


def invoice_list(request):
    qs = Invoice.objects.select_related('customer').order_by('-doc_date', '-id')
    page_obj = Paginator(qs, 25).get_page(request.GET.get('page'))
    return render(request, 'invoices/invoice_list.html', {'object_list': page_obj})


def _lov_context():
    """JSON data for LoV (List of Values) picker popups."""
    return {
        'customers_json': json.dumps([
            {'id': c.id, 'code': c.code, 'name': c.name, 'phone': c.phone, 'email': c.email}
            for c in Customer.objects.order_by('code')
        ]),
        'products_json': json.dumps([
            {'id': p.id, 'code': p.code, 'name': p.name, 'unit_price': str(p.unit_price), 'unit': p.unit}
            for p in Product.objects.order_by('code')
        ]),
    }


def invoice_create(request):
    if request.method == 'POST':
        form = InvoiceForm(request.POST)
        formset = InvoiceLineFormSet(request.POST)
        if form.is_valid() and formset.is_valid():
            with transaction.atomic():
                invoice = form.save()
                formset.instance = invoice
                formset.save()
            messages.success(request, "Saving... Save successful")
            return redirect('invoices:edit', id=invoice.id)
    else:
        form = InvoiceForm()
        formset = InvoiceLineFormSet()

    context = {
        'form': form,
        'formset': formset,
        'obj': None,
        **_lov_context(),
    }
    return render(request, 'invoices/invoice_form.html', context)


def invoice_edit(request, id):
    invoice = get_object_or_404(Invoice, pk=id)
    if request.method == 'POST':
        form = InvoiceForm(request.POST, instance=invoice)
        formset = InvoiceLineFormSet(request.POST, instance=invoice)
        if form.is_valid() and formset.is_valid():
            with transaction.atomic():
                form.save()
                formset.save()
            messages.success(request, "Saving... Save successful")
            return redirect('invoices:edit', id=invoice.id)
    else:
        form = InvoiceForm(instance=invoice)
        formset = InvoiceLineFormSet(instance=invoice)

    context = {
        'form': form,
        'formset': formset,
        'obj': invoice,
        **_lov_context(),
    }
    return render(request, 'invoices/invoice_form.html', context)


@require_POST
def invoice_delete(request, id):
    invoice = get_object_or_404(Invoice, pk=id)
    invoice.delete()
    return redirect('invoices:list')


def customer_lookup(request):
    """JSON endpoint for LoV picker - returns customer detail."""
    customer_id = request.GET.get('id')
    if not customer_id:
        return JsonResponse({'error': 'id required'}, status=400)
    try:
        c = Customer.objects.get(pk=customer_id)
    except Customer.DoesNotExist:
        return JsonResponse({'error': 'not found'}, status=404)
    return JsonResponse({
        'id': c.id, 'code': c.code, 'name': c.name,
        'phone': c.phone, 'email': c.email,
        'address_line_1': c.address_line_1, 'address_line_2': c.address_line_2,
        'city': c.city, 'country': c.country,
    })


def product_lookup(request):
    """JSON endpoint for LoV picker - returns product detail."""
    product_id = request.GET.get('id')
    if not product_id:
        return JsonResponse({'error': 'id required'}, status=400)
    try:
        p = Product.objects.get(pk=product_id)
    except Product.DoesNotExist:
        return JsonResponse({'error': 'not found'}, status=404)
    return JsonResponse({
        'id': p.id, 'code': p.code, 'name': p.name,
        'unit_price': str(p.unit_price), 'unit': p.unit,
    })
