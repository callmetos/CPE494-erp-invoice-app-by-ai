from django.urls import path
from . import views

app_name = 'products'

urlpatterns = [
    path('', views.product_list, name='list'),
    path('new/', views.product_create, name='create'),
    path('<int:id>/edit/', views.product_edit, name='edit'),
    path('<int:id>/delete/', views.product_delete, name='delete'),
]
