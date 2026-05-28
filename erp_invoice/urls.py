from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('core.urls')),

    # Customer app
    path('customers/', include('customers.urls')),

    # Product app
    path('products/', include('products.urls')),

    # Invoice app
    path('invoices/', include('invoices.urls')),
]