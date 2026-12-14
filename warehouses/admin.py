from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Product, Stock, StockMovement, User, Warehouse


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ('Данные сотрудника / 员工信息', {'fields': ('real_name', 'role', 'phone')}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Данные сотрудника / 员工信息', {'fields': ('real_name', 'role', 'phone')}),
    )
    list_display = ('username', 'real_name', 'role', 'email', 'phone', 'is_active', 'is_staff')
    list_filter = ('role', 'is_active', 'is_staff')
    search_fields = ('username', 'real_name', 'phone', 'email')


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'sku', 'category_name', 'price', 'unit')
    list_filter = ('category_name', 'unit')
    search_fields = ('name', 'sku')


@admin.register(Warehouse)
class WarehouseAdmin(admin.ModelAdmin):
    list_display = ('name', 'address', 'manager', 'phone')
    search_fields = ('name', 'address', 'manager')


@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = ('id', 'date', 'movement_type', 'product', 'warehouse', 'quantity', 'operator')
    list_filter = ('movement_type', 'warehouse', 'date')
    search_fields = ('product__name', 'supplier_name', 'recipient', 'operator__username')
    date_hierarchy = 'date'


@admin.register(Stock)
class StockAdmin(admin.ModelAdmin):
    list_display = ('product', 'warehouse', 'quantity', 'updated_at')
    list_filter = ('warehouse',)
    search_fields = ('product__name', 'warehouse__name')
