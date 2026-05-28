from django.urls import path
from . import views

app_name = 'invoices'

urlpatterns = [
    path('', views.invoice_list, name='list'),
    path('new/', views.invoice_create, name='create'),
    path('<int:id>/edit/', views.invoice_edit, name='edit'),
    path('<int:id>/delete/', views.invoice_delete, name='delete'),
    path('lookup/customer/', views.customer_lookup, name='customer_lookup'),
    path('lookup/product/', views.product_lookup, name='product_lookup'),
]
