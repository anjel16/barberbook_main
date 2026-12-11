
from io import BytesIO

from PIL import Image

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import ValidationError
from django.db.models import Q

from .models import Product, Category


User = get_user_model()


INPUT_CLASS = (
    "w-full rounded-xl border border-gray-300 "
    "bg-white px-4 py-3 text-gray-900 "
    "outline-none transition "
    "focus:border-orange-500 focus:ring-2 "
    "focus:ring-orange-500/20"
)


IMAGE_CLASS = (
    "block w-full text-sm text-gray-700 "
    "file:mr-4 file:rounded-lg "
    "file:border-0 file:bg-orange-500 "
    "file:px-4 file:py-2 file:font-semibold "
    "file:text-black hover:file:bg-orange-400"
)


# ==========================================================
# FORMULARIO DE REGISTRO
# ==========================================================

class RegisterForm(UserCreationForm):

    email = forms.EmailField(
        required=True,
        label="Correo electrónico",
        widget=forms.EmailInput(attrs={
            "class": INPUT_CLASS,
            "placeholder": "correo@ejemplo.com",
            "autocomplete": "email"
        })
    )

    class Meta:
        model = User
        fields = [
            "username",
            "email",
            "password1",
            "password2"
        ]

        labels = {
            "username": "Nombre de usuario",
            "password1": "Contraseña",
            "password2": "Confirmar contraseña"
        }

        widgets = {
            "username": forms.TextInput(attrs={
                "class": INPUT_CLASS,
                "placeholder": "Nombre de usuario",
                "autocomplete": "username",
                "maxlength": "150"
            })
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for field in self.fields.values():
            field.widget.attrs.setdefault(
                "class",
                INPUT_CLASS
            )

        self.fields["password1"].widget.attrs.update({
            "placeholder": "Crea una contraseña",
            "autocomplete": "new-password"
        })

        self.fields["password2"].widget.attrs.update({
            "placeholder": "Confirma tu contraseña",
            "autocomplete": "new-password"
        })

    def clean_username(self):
        username = self.cleaned_data["username"].strip()

        if User.objects.filter(
            username__iexact=username
        ).exists():
            raise ValidationError(
                "Este nombre de usuario ya está registrado."
            )

        return username

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()

        if User.objects.filter(
            email__iexact=email
        ).exists():
            raise ValidationError(
                "Este correo electrónico ya está registrado."
            )

        return email


# ==========================================================
# FORMULARIO DE PRODUCTOS
# ==========================================================

class ProductForm(forms.ModelForm):

    class Meta:
        model = Product

        fields = [
            "name",
            "description",
            "price",
            "stock",
            "image",
            "categories"
        ]

        labels = {
            "name": "Nombre del producto",
            "description": "Descripción",
            "price": "Precio (MXN)",
            "stock": "Existencias",
            "image": "Imagen del producto",
            "categories": "Categorías"
        }

        widgets = {
            "name": forms.TextInput(attrs={
                "class": INPUT_CLASS,
                "placeholder": "Nombre del producto",
                "maxlength": "150"
            }),

            "description": forms.Textarea(attrs={
                "class": INPUT_CLASS,
                "placeholder": "Describe el producto...",
                "rows": 4
            }),

            "price": forms.NumberInput(attrs={
                "class": INPUT_CLASS,
                "placeholder": "0.00",
                "min": "0.01",
                "step": "0.01"
            }),

            "stock": forms.NumberInput(attrs={
                "class": INPUT_CLASS,
                "placeholder": "Cantidad disponible",
                "min": "0",
                "step": "1"
            }),

            "image": forms.ClearableFileInput(attrs={
                "class": IMAGE_CLASS,
                "accept": ".jpg,.jpeg,.png,.webp"
            }),

            "categories": forms.CheckboxSelectMultiple(
                attrs={
                    "class": "accent-orange-500"
                }
            )
        }

    def clean_name(self):
        name = self.cleaned_data["name"].strip()

        if not name:
            raise ValidationError(
                "El nombre del producto es obligatorio."
            )

        return name

    def clean_description(self):
        return self.cleaned_data.get("description", "").strip()

    def clean_price(self):
        price = self.cleaned_data["price"]

        if price <= 0:
            raise ValidationError(
                "El precio debe ser mayor que cero."
            )

        return price

    def clean_stock(self):
        stock = self.cleaned_data["stock"]

        if stock < 0:
            raise ValidationError(
                "Las existencias no pueden ser negativas."
            )

        return stock

    def clean_image(self):
        image = self.cleaned_data.get("image")

        if not image:
            return image

        max_size = 5 * 1024 * 1024

        if image.size > max_size:
            raise ValidationError(
                "La imagen no puede superar los 5 MB."
            )

        allowed_extensions = (".jpg", ".jpeg", ".png", ".webp")
        filename = image.name.lower()

        if not filename.endswith(allowed_extensions):
            raise ValidationError(
                "Utiliza una imagen JPG, PNG o WEBP."
            )

        try:
            image.seek(0)

            with Image.open(image) as img:
                img.verify()

            image.seek(0)

        except Exception:
            raise ValidationError(
                "El archivo seleccionado no es una imagen válida."
            )

        return image


# ==========================================================
# FORMULARIO DE CATEGORÍAS
# ==========================================================

class CategoryForm(forms.ModelForm):

    class Meta:
        model = Category

        fields = [
            "name",
            "description"
        ]

        labels = {
            "name": "Nombre de la categoría",
            "description": "Descripción"
        }

        widgets = {
            "name": forms.TextInput(attrs={
                "class": INPUT_CLASS,
                "placeholder": "Ej. Máquinas y herramientas",
                "maxlength": "100"
            }),

            "description": forms.Textarea(attrs={
                "class": INPUT_CLASS,
                "placeholder": "Describe esta categoría...",
                "rows": 3
            })
        }

    def clean_name(self):
        name = self.cleaned_data["name"].strip()

        if not name:
            raise ValidationError(
                "El nombre de la categoría es obligatorio."
            )

        duplicates = Category.objects.filter(
            name__iexact=name
        )

        if self.instance.pk:
            duplicates = duplicates.exclude(
                pk=self.instance.pk
            )

        if duplicates.exists():
            raise ValidationError(
                "Ya existe una categoría con ese nombre."
            )

        return name

    def clean_description(self):
        return self.cleaned_data.get("description", "").strip()
