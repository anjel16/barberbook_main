
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import (
    User,
    Category,
    Product,
    Cart,
    CartItem,
    Order,
    OrderItem,
)


# ==========================================================
# PERSONALIZACIÓN DEL ADMINISTRADOR
# ==========================================================

admin.site.site_header = "BarberBook Administration"
admin.site.site_title = "BarberBook"
admin.site.index_title = "Panel de administración"


# ==========================================================
# USUARIOS
# ==========================================================

@admin.register(User)
class UserAdmin(BaseUserAdmin):

    list_display = (
        "username",
        "email",
        "is_seller",
        "is_staff",
        "is_superuser",
        "is_active",
    )

    list_filter = (
        "is_seller",
        "is_staff",
        "is_superuser",
        "is_active",
    )

    search_fields = (
        "username",
        "email",
        "first_name",
        "last_name",
    )

    ordering = ("username",)

    fieldsets = BaseUserAdmin.fieldsets + (
        (
            "Información de BarberBook",
            {
                "fields": ("is_seller",)
            },
        ),
    )

    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        (
            "Información de BarberBook",
            {
                "fields": ("is_seller",)
            },
        ),
    )

    list_per_page = 25


# ==========================================================
# CATEGORÍAS
# ==========================================================

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "description",
    )

    search_fields = (
        "name",
        "description",
    )

    ordering = ("name",)

    list_per_page = 20


# ==========================================================
# PRODUCTOS
# ==========================================================

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):

    list_display = (
        "name",
        "price",
        "stock",
        "availability",
        "owner",
        "created_at",
    )

    list_filter = (
        "categories",
        "created_at",
    )

    search_fields = (
        "name",
        "description",
        "owner__username",
    )

    list_editable = (
        "price",
        "stock",
    )

    list_select_related = (
        "owner",
    )

    filter_horizontal = (
        "categories",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    ordering = (
        "-created_at",
    )

    list_per_page = 20

    @admin.display(
        description="Disponibilidad",
        boolean=True,
    )
    def availability(self, obj):
        return obj.is_available


# ==========================================================
# ARTÍCULOS DEL CARRITO
# ==========================================================

class CartItemInline(admin.TabularInline):

    model = CartItem

    extra = 0

    autocomplete_fields = (
        "product",
    )

    readonly_fields = (
        "added_at",
        "subtotal_display",
    )

    fields = (
        "product",
        "quantity",
        "unit_price",
        "subtotal_display",
        "added_at",
    )

    @admin.display(description="Subtotal")
    def subtotal_display(self, obj):

        if not obj.pk:
            return "-"

        return f"${obj.subtotal:,.2f}"


# ==========================================================
# CARRITOS
# ==========================================================

@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):

    list_display = (
        "user",
        "created_at",
        "updated_at",
        "cart_total",
        "cart_quantity",
    )

    search_fields = (
        "user__username",
        "user__email",
    )

    list_select_related = (
        "user",
    )

    inlines = (
        CartItemInline,
    )

    readonly_fields = (
        "created_at",
        "updated_at",
    )

    ordering = (
        "-updated_at",
    )

    list_per_page = 20

    @admin.display(description="Total del carrito")
    def cart_total(self, obj):
        return f"${obj.total:,.2f}"

    @admin.display(description="Productos")
    def cart_quantity(self, obj):
        return obj.cantidad_productos


# ==========================================================
# ARTÍCULOS INDIVIDUALES DEL CARRITO
# ==========================================================

@admin.register(CartItem)
class CartItemAdmin(admin.ModelAdmin):

    list_display = (
        "product",
        "cart",
        "quantity",
        "unit_price",
        "subtotal_display",
        "added_at",
    )

    search_fields = (
        "product__name",
        "cart__user__username",
    )

    list_select_related = (
        "cart",
        "product",
        "cart__user",
    )

    readonly_fields = (
        "added_at",
    )

    autocomplete_fields = (
        "product",
        "cart",
    )

    list_per_page = 20

    @admin.display(description="Subtotal")
    def subtotal_display(self, obj):
        return f"${obj.subtotal:,.2f}"


# ==========================================================
# ARTÍCULOS DE LOS PEDIDOS
# ==========================================================

class OrderItemInline(admin.TabularInline):

    model = OrderItem

    extra = 0

    fields = (
        "product",
        "product_name",
        "quantity",
        "unit_price",
        "subtotal_display",
    )

    readonly_fields = (
        "product",
        "product_name",
        "quantity",
        "unit_price",
        "subtotal_display",
    )

    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False

    @admin.display(description="Subtotal")
    def subtotal_display(self, obj):

        if not obj.pk:
            return "-"

        return f"${obj.subtotal:,.2f}"


# ==========================================================
# PEDIDOS
# ==========================================================

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):

    list_display = (
        "id",
        "user",
        "total",
        "created_at",
        "items_count",
    )

    search_fields = (
        "id",
        "user__username",
        "user__email",
    )

    list_filter = (
        "created_at",
    )

    list_select_related = (
        "user",
    )

    readonly_fields = (
        "id",
        "user",
        "total",
        "created_at",
    )

    inlines = (
        OrderItemInline,
    )

    ordering = (
        "-created_at",
    )

    list_per_page = 20

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    @admin.display(description="Artículos")
    def items_count(self, obj):
        return obj.items.count()
