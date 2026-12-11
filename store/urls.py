
from django.urls import path

from . import views


app_name = "store"


urlpatterns = [

    # Inicio y catálogo
    path(
        "",
        views.home,
        name="home"
    ),

    # Productos
    path(
        "producto/<uuid:product_id>/",
        views.product_detail,
        name="product_detail"
    ),

    path(
        "vendedor/productos/agregar/",
        views.product_create,
        name="product_create"
    ),

    path(
        "vendedor/productos/<uuid:product_id>/editar/",
        views.product_update,
        name="product_update"
    ),

    path(
        "vendedor/productos/<uuid:product_id>/eliminar/",
        views.product_delete,
        name="product_delete"
    ),

    # Categorías
    path(
        "vendedor/categorias/agregar/",
        views.category_create,
        name="category_create"
    ),

    path(
        "vendedor/categorias/<uuid:category_id>/editar/",
        views.category_update,
        name="category_update"
    ),

    path(
        "vendedor/categorias/<uuid:category_id>/eliminar/",
        views.category_delete,
        name="category_delete"
    ),

    # Autenticación
    path(
        "registro/",
        views.register,
        name="register"
    ),

    path(
        "login/",
        views.login_view,
        name="login"
    ),

    path(
        "logout/",
        views.logout_view,
        name="logout"
    ),

    # Panel del vendedor
    path(
        "vendedor/panel/",
        views.dashboard,
        name="dashboard"
    ),

    # Carrito
    path(
        "carrito/",
        views.cart_detail,
        name="cart_detail"
    ),

    path(
        "carrito/agregar/<uuid:product_id>/",
        views.cart_add,
        name="cart_add"
    ),

    path(
        "carrito/actualizar/<uuid:item_id>/",
        views.cart_update,
        name="cart_update"
    ),

    path(
        "carrito/eliminar/<uuid:item_id>/",
        views.cart_remove,
        name="cart_remove"
    ),

    path(
        "carrito/finalizar/",
        views.cart_checkout,
        name="cart_checkout"
    ),

    # Pedidos
    path(
        "pedidos/",
        views.order_history,
        name="order_history"
    ),

]
