from uuid import UUID
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Q, F
from django.http import HttpResponseForbidden
from django.views.decorators.http import require_POST

from .forms import RegisterForm, ProductForm, CategoryForm
from .models import User, Product, Category, Cart, CartItem, Order


def tiene_permiso_panel(user):
    return user.is_authenticated and (user.is_staff or user.is_superuser or getattr(user, 'is_seller', False))


# =====================================
# INICIO Y CATÁLOGO DE PRODUCTOS (ORM OPTIMIZADO)
# =====================================
def home(request):
    products = (
        Product.objects
        .select_related('owner')
        .prefetch_related('categories')
        .order_by('-created_at')
    )

    q = request.GET.get('q', '').strip()
    if q:
        products = products.filter(Q(name__icontains=q) | Q(description__icontains=q))

    category = request.GET.get('category', '').strip()
    if category:
        try:
            category_uuid = UUID(category)
            products = products.filter(categories__id=category_uuid)
        except ValueError:
            pass

    products = products.distinct()
    categories = Category.objects.only('id', 'name').order_by('name')

    paginator = Paginator(products, 9)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'store/home.html', {
        'products': page_obj,
        'categories': categories,
        'page_obj': page_obj,
        'q': q,
        'selected_category': category,
    })


# =====================================
# REGISTRO E INICIO DE SESIÓN
# =====================================
def register(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, '¡Tu cuenta fue creada correctamente!')
            return redirect('home')
        messages.error(request, 'Por favor corrige los errores del formulario.')
    else:
        form = RegisterForm()

    return render(request, 'store/register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard' if tiene_permiso_panel(request.user) else 'home')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)
            messages.success(request, f'¡Bienvenido a BarberBook, {user.username}!')
            return redirect('dashboard' if tiene_permiso_panel(user) else 'home')

        messages.error(request, 'Usuario o contraseña incorrectos. Verifica tus datos.')

    return render(request, 'store/login.html')


def logout_view(request):
    logout(request)
    messages.success(request, 'Has cerrado sesión correctamente.')
    return redirect('home')


# =====================================
# 📊 DASHBOARD ADMINISTRATIVO
# =====================================
@login_required(login_url='login')
def dashboard(request):
    if not tiene_permiso_panel(request.user):
        return HttpResponseForbidden("Acceso denegado: Se requieren permisos de Administrador o Vendedor.")

    products = Product.objects.select_related('owner').prefetch_related('categories').order_by('-created_at')
    if not (request.user.is_staff or request.user.is_superuser):
        products = products.filter(owner=request.user)

    context = {
        'products': products,
        'categories': Category.objects.all().order_by('name'),
        'total_users': User.objects.count(),
        'total_products': Product.objects.count(),
        'total_categories': Category.objects.count(),
        'available_products': Product.objects.filter(stock__gt=0).count(),
        'low_or_out_stock': Product.objects.filter(stock__lte=5).count(),
        'total_sales': Order.objects.count(),
    }
    return render(request, 'store/dashboard.html', context)


# =====================================
# 📦 CRUD PRODUCTOS
# =====================================
@login_required(login_url='login')
def product_create(request):
    if not tiene_permiso_panel(request.user):
        return HttpResponseForbidden("No tienes permisos para registrar productos.")

    form = ProductForm(request.POST or None, request.FILES or None)
    if form.is_valid():
        product = form.save(commit=False)
        product.owner = request.user
        product.save()
        form.save_m2m()
        messages.success(request, 'Producto registrado correctamente.')
        return redirect('dashboard')

    return render(request, 'store/product_form.html', {'form': form, 'titulo': 'Nuevo Producto'})


@login_required(login_url='login')
def product_update(request, pk):
    product = get_object_or_404(Product, pk=pk)

    if not (request.user.is_staff or request.user.is_superuser or product.owner == request.user):
        return HttpResponseForbidden("No tienes permisos para editar este producto.")

    form = ProductForm(request.POST or None, request.FILES or None, instance=product)
    if form.is_valid():
        form.save()
        messages.success(request, 'Producto actualizado correctamente.')
        return redirect('dashboard')

    return render(request, 'store/product_form.html', {'form': form, 'titulo': 'Editar Producto'})


@login_required(login_url='login')
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)

    if not (request.user.is_staff or request.user.is_superuser or product.owner == request.user):
        return HttpResponseForbidden("No tienes permisos para eliminar este producto.")

    if request.method == 'POST':
        product.delete()
        messages.success(request, 'Producto eliminado de la base de datos.')
        return redirect('dashboard')

    return render(request, 'store/product_confirm_delete.html', {'product': product, 'tipo': 'producto'})


# =====================================
# 🏷️ CRUD CATEGORÍAS
# =====================================
@login_required(login_url='login')
def category_create(request):
    if not tiene_permiso_panel(request.user):
        return HttpResponseForbidden("No tienes permisos para crear categorías.")

    form = CategoryForm(request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request, 'Categoría creada correctamente.')
        return redirect('dashboard')

    return render(request, 'store/product_form.html', {'form': form, 'titulo': 'Nueva Categoría'})


@login_required(login_url='login')
def category_update(request, pk):
    if not tiene_permiso_panel(request.user):
        return HttpResponseForbidden("No tienes permisos para editar categorías.")

    category = get_object_or_404(Category, pk=pk)
    form = CategoryForm(request.POST or None, instance=category)
    if form.is_valid():
        form.save()
        messages.success(request, 'Categoría actualizada correctamente.')
        return redirect('dashboard')

    return render(request, 'store/product_form.html', {'form': form, 'titulo': 'Editar Categoría'})


@login_required(login_url='login')
def category_delete(request, pk):
    if not tiene_permiso_panel(request.user):
        return HttpResponseForbidden("No tienes permisos para eliminar categorías.")

    category = get_object_or_404(Category, pk=pk)
    if request.method == 'POST':
        category.delete()
        messages.success(request, 'Categoría eliminada correctamente.')
        return redirect('dashboard')

    return render(request, 'store/product_confirm_delete.html', {'product': category, 'tipo': 'categoría'})


# =====================================
# 🛒 CARRITO DE COMPRAS Y VALIDACIÓN DE STOCK (TICKET #17)
# =====================================
@login_required(login_url='login')
def cart_detail(request):
    cart, _ = Cart.objects.get_or_create(user=request.user)
    items = CartItem.objects.filter(cart=cart).select_related('product')
    return render(request, 'store/cart_detail.html', {
        'cart': cart,
        'items': items,
        'subtotal_general': cart.subtotal_general,
        'total': cart.total,
    })


@login_required(login_url='login')
@require_POST
def cart_add(request, pk):
    product = get_object_or_404(Product, pk=pk)

    if product.stock <= 0:
        messages.error(request, f'El producto "{product.name}" está agotado.')
        return redirect('home')

    try:
        quantity = int(request.POST.get('quantity', 1))
    except (TypeError, ValueError):
        quantity = 1

    if quantity <= 0:
        messages.error(request, 'La cantidad debe ser mayor a 0.')
        return redirect('home')

    cart, _ = Cart.objects.get_or_create(user=request.user)
    cart_item, _ = CartItem.objects.get_or_create(
        cart=cart,
        product=product,
        defaults={'quantity': 0, 'unit_price': product.price}
    )

    nueva_cantidad = cart_item.quantity + quantity
    if nueva_cantidad > product.stock:
        messages.error(
            request,
            f'Stock insuficiente para "{product.name}". Disponible: {product.stock} uds.'
        )
        return redirect('home')

    cart_item.quantity = nueva_cantidad
    cart_item.unit_price = product.price
    cart_item.save()
    messages.success(request, f'"{product.name}" se agregó al carrito.')
    return redirect('cart_detail')


# =====================================
# ACTUALIZAR CANTIDAD DEL CARRITO
# =====================================
@login_required(login_url='login')
@require_POST
def cart_update(request, pk):
    cart = get_object_or_404(Cart, user=request.user)

    item = get_object_or_404(
        CartItem,
        pk=pk,
        cart=cart
    )

    try:
        quantity = int(request.POST.get('quantity', 1))
    except (TypeError, ValueError):
        messages.error(request, 'Cantidad no válida.')
        return redirect('cart_detail')

    if quantity <= 0:
        item.delete()
        messages.success(request, 'Producto eliminado del carrito.')
    elif quantity > item.product.stock:
        messages.error(
            request,
            f'Stock insuficiente. Disponible: {item.product.stock}.'
        )
    else:
        item.quantity = quantity
        item.save()
        messages.success(request, 'Cantidad actualizada correctamente.')

    return redirect('cart_detail')


# =====================================
# ELIMINAR PRODUCTO DEL CARRITO
# =====================================
@login_required(login_url='login')
@require_POST
def cart_remove(request, pk):
    cart = get_object_or_404(Cart, user=request.user)

    item = get_object_or_404(
        CartItem,
        pk=pk,
        cart=cart
    )

    item.delete()
    messages.success(request, 'Producto eliminado del carrito.')

    return redirect('cart_detail')


# =====================================
# CARRITO DE COMPRAS
# =====================================

@login_required(login_url='login')
def cart_detail(request):
    cart, _ = Cart.objects.get_or_create(user=request.user)

    items = CartItem.objects.filter(
        cart=cart
    ).select_related('product')

    return render(request, 'store/cart_detail.html', {
        'cart': cart,
        'items': items,
        'subtotal_general': cart.subtotal_general,
        'total': cart.total,
    })


@login_required(login_url='login')
@require_POST
def cart_add(request, pk):
    product = get_object_or_404(Product, pk=pk)

    if product.stock <= 0:
        messages.error(request, 'Producto agotado.')
        return redirect('home')

    try:
        quantity = int(request.POST.get('quantity', 1))
    except (TypeError, ValueError):
        quantity = 1

    if quantity <= 0:
        messages.error(request, 'Cantidad no válida.')
        return redirect('home')

    cart, _ = Cart.objects.get_or_create(user=request.user)

    item, created = CartItem.objects.get_or_create(
        cart=cart,
        product=product,
        defaults={
            'quantity': 0,
            'unit_price': product.price
        }
    )

    nueva_cantidad = item.quantity + quantity

    if nueva_cantidad > product.stock:
        if created:
            item.delete()

        messages.error(request, 'No hay suficiente stock.')
        return redirect('home')

    item.quantity = nueva_cantidad

    if created:
        item.unit_price = product.price

    item.save()

    messages.success(request, 'Producto agregado al carrito.')
    return redirect('cart_detail')


@login_required(login_url='login')
@require_POST
def cart_update(request, pk):
    cart = get_object_or_404(Cart, user=request.user)

    item = get_object_or_404(
        CartItem,
        pk=pk,
        cart=cart
    )

    action = request.POST.get('action')

    if action == 'increase':
        if item.quantity < item.product.stock:
            item.quantity += 1
            item.save()
            messages.success(request, 'Cantidad aumentada.')
        else:
            messages.error(request, 'No hay más existencias disponibles.')

    elif action == 'decrease':
        if item.quantity > 1:
            item.quantity -= 1
            item.save()
            messages.success(request, 'Cantidad reducida.')
        else:
            messages.info(request, 'La cantidad mínima es 1.')

    else:
        messages.error(request, 'Acción no válida.')

    return redirect('cart_detail')


@login_required(login_url='login')
@require_POST
def cart_remove(request, pk):
    cart = get_object_or_404(Cart, user=request.user)

    item = get_object_or_404(
        CartItem,
        pk=pk,
        cart=cart
    )

    item.delete()

    messages.success(request, 'Producto eliminado del carrito.')

    return redirect('cart_detail')

@login_required(login_url='login')
@require_POST
def cart_checkout(request):
    cart = get_object_or_404(Cart, user=request.user)

    items = CartItem.objects.filter(
        cart=cart
    ).select_related('product')

    if not items.exists():
        messages.error(request, 'Tu carrito está vacío.')
        return redirect('cart_detail')

    with transaction.atomic():
        items = list(
            CartItem.objects.filter(
                cart=cart
            ).select_related('product').select_for_update()
        )

        # Verificar que haya productos y existencias suficientes
        for item in items:
            product = Product.objects.select_for_update().get(
                pk=item.product_id
            )

            if item.quantity > product.stock:
                messages.error(
                    request,
                    f'No hay existencias suficientes de {product.name}.'
                )
                return redirect('cart_detail')

        total = sum(item.subtotal for item in items)

        # Registrar la orden
        Order.objects.create(
            user=request.user,
            total=total
        )

        # Descontar existencias
        for item in items:
            product = Product.objects.get(pk=item.product_id)
            product.stock -= item.quantity
            product.save(update_fields=['stock'])

        # Vaciar carrito
        CartItem.objects.filter(cart=cart).delete()

    messages.success(request, '¡Tu compra se realizó correctamente!')
    return redirect('cart_detail')