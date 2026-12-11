
from decimal import Decimal
from functools import wraps

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q, Sum
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from .forms import RegisterForm, ProductForm, CategoryForm
from .models import (
    Product,
    Category,
    Cart,
    CartItem,
    Order,
    OrderItem,
)


# ==========================================================
# FUNCIONES AUXILIARES
# ==========================================================

def get_user_cart(user):
    cart, created = Cart.objects.get_or_create(user=user)
    return cart


def seller_required(view_func):
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):

        if not request.user.is_authenticated:
            return redirect("store:login")

        if not request.user.is_seller and not request.user.is_superuser:
            messages.error(
                request,
                "No tienes permisos para acceder al panel de vendedor."
            )
            return redirect("store:home")

        return view_func(request, *args, **kwargs)

    return wrapper


def get_safe_next(request, default="store:home"):
    next_url = request.POST.get("next") or request.GET.get("next")

    if next_url and next_url.startswith("/") and not next_url.startswith("//"):
        return next_url

    return reverse(default)


# ==========================================================
# PÁGINA PRINCIPAL
# ==========================================================

def home(request):

    products = Product.objects.filter(stock__gt=0)

    search = request.GET.get("q", "").strip()
    category_id = request.GET.get("category", "").strip()
    sort = request.GET.get("sort", "recent")

    if search:
        products = products.filter(
            Q(name__icontains=search)
            | Q(description__icontains=search)
        )

    if category_id:
        products = products.filter(categories__id=category_id)

    sorting_options = {
        "recent": "-created_at",
        "oldest": "created_at",
        "price_asc": "price",
        "price_desc": "-price",
        "name": "name",
    }

    products = products.distinct().order_by(
        sorting_options.get(sort, "-created_at")
    )

    paginator = Paginator(products, 12)
    page_obj = paginator.get_page(request.GET.get("page"))

    context = {
        "products": page_obj,
        "page_obj": page_obj,
        "categories": Category.objects.all(),
        "search": search,
        "q": search,
        "selected_category": category_id,
        "selected_sort": sort,
    }

    return render(request, "store/home.html", context)


# ==========================================================
# DETALLE DEL PRODUCTO
# ==========================================================

def product_detail(request, product_id):

    product = get_object_or_404(
        Product.objects.prefetch_related("categories"),
        id=product_id
    )

    related_products = (
        Product.objects.filter(
            categories__in=product.categories.all(),
            stock__gt=0
        )
        .exclude(id=product.id)
        .distinct()[:4]
    )

    return render(
        request,
        "store/product_detail.html",
        {
            "product": product,
            "related_products": related_products,
        }
    )


# ==========================================================
# REGISTRO
# ==========================================================

def register(request):

    if request.user.is_authenticated:
        return redirect("store:home")

    if request.method == "POST":

        form = RegisterForm(request.POST)

        if form.is_valid():

            user = form.save()
            login(request, user)

            messages.success(
                request,
                "Tu cuenta se creó correctamente."
            )

            return redirect("store:home")

    else:
        form = RegisterForm()

    return render(
        request,
        "store/register.html",
        {
            "form": form,
        }
    )


# ==========================================================
# INICIAR SESIÓN
# ==========================================================

def login_view(request):

    if request.user.is_authenticated:
        return redirect("store:home")

    error = None

    if request.method == "POST":

        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:

            login(request, user)

            messages.success(
                request,
                "Has iniciado sesión correctamente."
            )

            return redirect(get_safe_next(request))

        error = "El usuario o la contraseña son incorrectos."

    return render(
        request,
        "store/login.html",
        {
            "error": error,
            "next": get_safe_next(request),
        }
    )


# ==========================================================
# CERRAR SESIÓN
# ==========================================================

@login_required
@require_POST
def logout_view(request):

    logout(request)

    messages.success(
        request,
        "Has cerrado sesión."
    )

    return redirect("store:home")


# ==========================================================
# PANEL DEL VENDEDOR
# ==========================================================

@login_required
@seller_required
def dashboard(request):

    if request.user.is_superuser:
        products = Product.objects.all()
        orders = Order.objects.select_related("user").all()
    else:
        products = Product.objects.filter(owner=request.user)

        # Solo muestra pedidos que contienen productos
        # pertenecientes al vendedor.
        orders = Order.objects.filter(
            items__product__owner=request.user
        ).select_related("user").distinct()

    products = products.order_by("-created_at")

    context = {
        "products": products,
        "categories": Category.objects.all(),
        "total_products": products.count(),
        "total_stock": products.aggregate(
            total=Sum("stock")
        )["total"] or 0,
        "orders": orders.order_by("-created_at")[:10],
    }

    return render(
        request,
        "store/dashboard.html",
        context
    )


# ==========================================================
# CREAR PRODUCTO
# ==========================================================

@login_required
@seller_required
def product_create(request):

    if request.method == "POST":

        form = ProductForm(
            request.POST,
            request.FILES
        )

        if form.is_valid():

            product = form.save(commit=False)
            product.owner = request.user
            product.save()

            form.save_m2m()

            messages.success(
                request,
                "El producto se creó correctamente."
            )

            return redirect("store:dashboard")

    else:
        form = ProductForm()

    return render(
        request,
        "store/form.html",
        {
            "form": form,
            "title": "Agregar producto",
        }
    )


# ==========================================================
# EDITAR PRODUCTO
# ==========================================================

@login_required
@seller_required
def product_update(request, product_id):

    product = get_object_or_404(
        Product,
        id=product_id
    )

    if not request.user.is_superuser and product.owner_id != request.user.id:

        return HttpResponseForbidden(
            "No tienes permiso para modificar este producto."
        )

    if request.method == "POST":

        form = ProductForm(
            request.POST,
            request.FILES,
            instance=product
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                "El producto se actualizó correctamente."
            )

            return redirect("store:dashboard")

    else:
        form = ProductForm(instance=product)

    return render(
        request,
        "store/form.html",
        {
            "form": form,
            "title": "Editar producto",
            "product": product,
        }
    )


# ==========================================================
# ELIMINAR PRODUCTO
# ==========================================================

@login_required
@seller_required
def product_delete(request, product_id):

    product = get_object_or_404(
        Product,
        id=product_id
    )

    if not request.user.is_superuser and product.owner_id != request.user.id:

        return HttpResponseForbidden(
            "No tienes permiso para eliminar este producto."
        )

    if request.method == "POST":

        product.delete()

        messages.success(
            request,
            "El producto se eliminó correctamente."
        )

        return redirect("store:dashboard")

    return render(
        request,
        "store/product_confirm_delete.html",
        {
            "product": product,
        }
    )


# ==========================================================
# CREAR CATEGORÍA
# ==========================================================

@login_required
@user_passes_test(lambda user: user.is_superuser)
def category_create(request):

    if request.method == "POST":

        form = CategoryForm(request.POST)

        if form.is_valid():

            form.save()

            messages.success(
                request,
                "La categoría se creó correctamente."
            )

            return redirect("store:dashboard")

    else:
        form = CategoryForm()

    return render(
        request,
        "store/form.html",
        {
            "form": form,
            "title": "Agregar categoría",
        }
    )


# ==========================================================
# EDITAR CATEGORÍA
# ==========================================================

@login_required
@user_passes_test(lambda user: user.is_superuser)
def category_update(request, category_id):

    category = get_object_or_404(
        Category,
        id=category_id
    )

    if request.method == "POST":

        form = CategoryForm(
            request.POST,
            instance=category
        )

        if form.is_valid():

            form.save()

            messages.success(
                request,
                "La categoría se actualizó correctamente."
            )

            return redirect("store:dashboard")

    else:
        form = CategoryForm(instance=category)

    return render(
        request,
        "store/form.html",
        {
            "form": form,
            "title": "Editar categoría",
            "category": category,
        }
    )


# ==========================================================
# ELIMINAR CATEGORÍA
# ==========================================================

@login_required
@user_passes_test(lambda user: user.is_superuser)
def category_delete(request, category_id):

    category = get_object_or_404(
        Category,
        id=category_id
    )

    if request.method == "POST":

        category.delete()

        messages.success(
            request,
            "La categoría se eliminó correctamente."
        )

        return redirect("store:dashboard")

    return render(
        request,
        "store/category_confirm_delete.html",
        {
            "category": category,
        }
    )


# ==========================================================
# DETALLE DEL CARRITO
# ==========================================================

@login_required
def cart_detail(request):

    cart = get_user_cart(request.user)

    items = cart.items.select_related(
        "product"
    ).all()

    return render(
        request,
        "store/cart_detail.html",
        {
            "cart": cart,
            "items": items,
        }
    )


# ==========================================================
# AGREGAR PRODUCTO AL CARRITO
# ==========================================================

@login_required
@require_POST
def cart_add(request, product_id):

    product = get_object_or_404(
        Product,
        id=product_id
    )

    try:
        quantity = int(request.POST.get("quantity", 1))
    except (TypeError, ValueError):
        quantity = 1

    if quantity < 1:
        messages.error(
            request,
            "La cantidad debe ser mayor que cero."
        )
        return redirect(
            "store:product_detail",
            product_id=product.id
        )

    cart = get_user_cart(request.user)

    with transaction.atomic():

        product = Product.objects.select_for_update().get(
            id=product.id
        )

        item = CartItem.objects.filter(
            cart=cart,
            product=product
        ).first()

        current_quantity = item.quantity if item else 0
        new_quantity = current_quantity + quantity

        if product.stock < new_quantity:

            messages.error(
                request,
                "No hay suficiente inventario disponible."
            )

            return redirect(
                "store:product_detail",
                product_id=product.id
            )

        if item:

            item.quantity = new_quantity
            item.unit_price = product.price
            item.save(update_fields=["quantity", "unit_price"])

        else:

            CartItem.objects.create(
                cart=cart,
                product=product,
                quantity=quantity,
                unit_price=product.price
            )

    messages.success(
        request,
        "Producto agregado al carrito."
    )

    return redirect("store:cart_detail")


# ==========================================================
# ACTUALIZAR CANTIDAD DEL CARRITO
# ==========================================================

@login_required
@require_POST
def cart_update(request, item_id):

    cart = get_user_cart(request.user)

    item = get_object_or_404(
        CartItem.objects.select_related("product"),
        id=item_id,
        cart=cart
    )

    try:
        quantity = int(request.POST.get("quantity", 1))
    except (TypeError, ValueError):
        quantity = 0

    if quantity <= 0:

        item.delete()

        messages.success(
            request,
            "Producto eliminado del carrito."
        )

        return redirect("store:cart_detail")

    with transaction.atomic():

        product = Product.objects.select_for_update().get(
            id=item.product_id
        )

        if quantity > product.stock:

            messages.error(
                request,
                "La cantidad supera el inventario disponible."
            )

            return redirect("store:cart_detail")

        item.quantity = quantity
        item.unit_price = product.price

        item.save(
            update_fields=["quantity", "unit_price"]
        )

    messages.success(
        request,
        "El carrito se actualizó correctamente."
    )

    return redirect("store:cart_detail")


# ==========================================================
# ELIMINAR PRODUCTO DEL CARRITO
# ==========================================================

@login_required
@require_POST
def cart_remove(request, item_id):

    cart = get_user_cart(request.user)

    item = get_object_or_404(
        CartItem,
        id=item_id,
        cart=cart
    )

    item.delete()

    messages.success(
        request,
        "El producto se eliminó del carrito."
    )

    return redirect("store:cart_detail")


# ==========================================================
# FINALIZAR COMPRA
# ==========================================================

@login_required
@require_POST
def cart_checkout(request):

    cart = get_user_cart(request.user)

    with transaction.atomic():

        items = list(
            CartItem.objects.filter(
                cart=cart
            ).select_related("product")
        )

        if not items:

            messages.error(
                request,
                "Tu carrito está vacío."
            )

            return redirect("store:cart_detail")

        product_ids = sorted(
            item.product_id for item in items
        )

        locked_products = {
            product.id: product
            for product in Product.objects.select_for_update()
            .filter(id__in=product_ids)
            .order_by("id")
        }

        total = Decimal("0.00")

        for item in items:

            product = locked_products.get(item.product_id)

            if product is None or product.stock < item.quantity:

                messages.error(
                    request,
                    f"No hay suficiente inventario de {item.product.name}."
                )

                return redirect("store:cart_detail")

            # Se utiliza el precio actual del producto.
            total += product.price * item.quantity

        order = Order.objects.create(
            user=request.user,
            total=total
        )

        for item in items:

            product = locked_products[item.product_id]

            OrderItem.objects.create(
                order=order,
                product=product,
                product_name=product.name,
                quantity=item.quantity,
                unit_price=product.price
            )

            product.stock -= item.quantity

            product.save(
                update_fields=["stock"]
            )

        CartItem.objects.filter(
            cart=cart
        ).delete()

    messages.success(
        request,
        f"Tu pedido {order.id} se registró correctamente."
    )

    return redirect("store:order_history")


# ==========================================================
# HISTORIAL DE PEDIDOS
# ==========================================================

@login_required
def order_history(request):

    orders = (
        Order.objects.filter(user=request.user)
        .prefetch_related("items")
        .order_by("-created_at")
    )

    return render(
        request,
        "store/order_history.html",
        {
            "orders": orders,
        }
    )
