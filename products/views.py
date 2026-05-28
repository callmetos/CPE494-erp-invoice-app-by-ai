from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.views.decorators.http import require_POST
from django.core.paginator import Paginator

from .models import Product
from .forms import ProductForm


def product_list(request):
    qs = Product.objects.all().order_by('code')
    paginator = Paginator(qs, 50)
    page_obj = paginator.get_page(request.GET.get('page'))
    return render(request, 'products/product_list.html', {'object_list': page_obj})


def product_create(request):
    if request.method == 'POST':
        form = ProductForm(request.POST)
        if form.is_valid():
            obj = form.save()
            messages.success(request, "Saving... Save successful")
            return redirect('products:edit', id=obj.id)
    else:
        form = ProductForm()
    return render(request, 'products/product_form.html', {'form': form, 'obj': None})


def product_edit(request, id):
    product = get_object_or_404(Product, pk=id)
    if request.method == 'POST':
        form = ProductForm(request.POST, instance=product)
        if form.is_valid():
            obj = form.save()
            messages.success(request, "Saving... Save successful")
            return redirect('products:edit', id=obj.id)
    else:
        form = ProductForm(instance=product)
    return render(request, 'products/product_form.html', {'form': form, 'obj': product})


@require_POST
def product_delete(request, id):
    product = get_object_or_404(Product, pk=id)
    product.delete()
    return redirect('products:list')
