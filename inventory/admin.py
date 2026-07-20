from django.contrib import admin
from .models import Product, StockBatch, StockMovement, Alert

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        'name', 
        'sku', 
        'product_type', 
        'unit', 
        'min_stock', 
        'current_stock_display', 
        'is_perishable'
    )
    search_fields = ('name', 'sku')
    list_filter = ('product_type', 'unit', 'is_perishable')

    def current_stock_display(self, obj):
        return obj.current_stock
    current_stock_display.short_description = 'Stock actuel'

@admin.register(StockBatch)
class StockBatchAdmin(admin.ModelAdmin):
    list_display = ('product', 'received_at', 'quantity', 'expires_at')
    list_filter = ('received_at', 'expires_at', 'product__is_perishable')
    search_fields = ('product__name', 'product__sku')

@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = ('product', 'movement_type', 'quantity', 'created_at', 'batch', 'note')
    list_filter = ('movement_type', 'created_at')
    search_fields = ('product__name', 'product__sku')
    date_hierarchy = 'created_at'

@admin.register(Alert)
class AlertAdmin(admin.ModelAdmin):
    list_display = ('product', 'message', 'created_at', 'resolved')
    list_filter = ('resolved', 'created_at')
    search_fields = ('product__name', 'product__sku')
    list_editable = ('resolved',)  # Permet de résoudre directement une alerte depuis la liste
