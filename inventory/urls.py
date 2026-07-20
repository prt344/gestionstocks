from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),

    path('products/', views.product_list, name='product_list'),
    path('products/new/', views.product_create, name='product_create'),
    path('products/<int:pk>/', views.product_detail, name='product_detail'),
    path('products/<int:pk>/edit/', views.product_update, name='product_update'),
    path('products/<int:pk>/delete/', views.product_delete, name='product_delete'),

    path('movements/', views.movement_list, name='movement_list'),
    path('movements/new/', views.movement_create, name='movement_create'),
    path('movements/<int:pk>/delete/', views.movement_delete, name='movement_delete'),

    path('batches/new/', views.batch_create, name='batch_create'),
    path('alerts/<int:pk>/resolve/', views.alert_resolve, name='alert_resolve'),
]
