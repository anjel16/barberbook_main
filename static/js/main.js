
document.addEventListener("DOMContentLoaded", function () {

    /* =================================
       CONFIRMACIÓN DE ELIMINACIÓN
    ================================= */

    const deleteForms = document.querySelectorAll(
        "[data-confirm-delete]"
    );

    deleteForms.forEach(function (form) {
        form.addEventListener("submit", function (event) {

            if (form.dataset.confirmed === "true") {
                return;
            }

            const confirmed = window.confirm(
                "¿Estás seguro de que deseas eliminar este elemento? Esta acción no se puede deshacer."
            );

            if (!confirmed) {
                event.preventDefault();
                return;
            }

            form.dataset.confirmed = "true";
        });
    });


    /* =================================
       MOSTRAR Y OCULTAR CONTRASEÑAS
    ================================= */

    const passwordButtons = document.querySelectorAll(
        "[data-toggle-password]"
    );

    passwordButtons.forEach(function (button) {

        button.setAttribute("aria-pressed", "false");

        button.addEventListener("click", function () {

            const inputId = button.dataset.togglePassword;
            const passwordInput = document.getElementById(inputId);

            if (!passwordInput) {
                return;
            }

            const isPassword = passwordInput.type === "password";

            passwordInput.type = isPassword ? "text" : "password";

            button.textContent = isPassword ? "Ocultar" : "Mostrar";

            button.setAttribute(
                "aria-pressed",
                String(isPassword)
            );

            button.setAttribute(
                "aria-label",
                isPassword ? "Ocultar contraseña" : "Mostrar contraseña"
            );

            passwordInput.focus();
        });
    });


    /* =================================
       CERRAR MENSAJES
    ================================= */

    const closeButtons = document.querySelectorAll(
        "[data-close-message]"
    );

    closeButtons.forEach(function (button) {

        button.addEventListener("click", function () {

            const message = button.closest("[data-message]");

            if (message) {
                message.remove();
            }
        });
    });


    /* =================================
       PREVISUALIZACIÓN DE IMÁGENES
    ================================= */

    const imageInputs = document.querySelectorAll(
        "[data-image-preview]"
    );

    imageInputs.forEach(function (input) {

        input.addEventListener("change", function () {

            const previewId = input.dataset.imagePreview;
            const preview = document.getElementById(previewId);

            if (!preview) {
                return;
            }

            const file = input.files && input.files[0];

            if (!file) {
                preview.removeAttribute("src");
                preview.classList.add("hidden");
                return;
            }

            const allowedTypes = [
                "image/jpeg",
                "image/png",
                "image/webp"
            ];

            const maxSize = 5 * 1024 * 1024;

            if (!allowedTypes.includes(file.type)) {
                window.alert(
                    "Formato no válido. Selecciona una imagen JPG, PNG o WEBP."
                );

                input.value = "";
                preview.removeAttribute("src");
                preview.classList.add("hidden");
                return;
            }

            if (file.size > maxSize) {
                window.alert(
                    "La imagen no puede superar los 5 MB."
                );

                input.value = "";
                preview.removeAttribute("src");
                preview.classList.add("hidden");
                return;
            }

            const imageURL = URL.createObjectURL(file);

            if (preview.dataset.objectUrl) {
                URL.revokeObjectURL(preview.dataset.objectUrl);
            }

            preview.dataset.objectUrl = imageURL;
            preview.src = imageURL;
            preview.classList.remove("hidden");

            preview.onerror = function () {
                preview.removeAttribute("src");
                preview.classList.add("hidden");

                URL.revokeObjectURL(imageURL);
                delete preview.dataset.objectUrl;

                window.alert("No se pudo cargar la imagen seleccionada.");
            };
        });
    });


    /* =================================
       BOTONES DE CANTIDAD
    ================================= */

    const quantityButtons = document.querySelectorAll(
        "[data-quantity-action]"
    );

    quantityButtons.forEach(function (button) {

        button.addEventListener("click", function () {

            const action = button.dataset.quantityAction;
            const inputId = button.dataset.target;
            const input = document.getElementById(inputId);

            if (!input || input.disabled || input.readOnly) {
                return;
            }

            const minimum = input.min !== ""
                ? Number(input.min)
                : 1;

            const maximum = input.max !== ""
                ? Number(input.max)
                : 999;

            const step = input.step && input.step !== "any"
                ? Number(input.step)
                : 1;

            const currentValue = Number(input.value);

            const safeCurrentValue = Number.isFinite(currentValue)
                ? currentValue
                : minimum;

            if (action === "increase") {
                input.value = Math.min(
                    safeCurrentValue + step,
                    maximum
                );
            }

            if (action === "decrease") {
                input.value = Math.max(
                    safeCurrentValue - step,
                    minimum
                );
            }

            input.dispatchEvent(
                new Event("input", { bubbles: true })
            );

            input.dispatchEvent(
                new Event("change", { bubbles: true })
            );
        });
    });


    /* =================================
       EVITAR ENVÍOS REPETIDOS
    ================================= */

    const submitForms = document.querySelectorAll(
        "form[data-prevent-double-submit]"
    );

    submitForms.forEach(function (form) {

        form.addEventListener("submit", function () {

            if (!form.checkValidity()) {
                return;
            }

            if (form.dataset.submitting === "true") {
                return;
            }

            form.dataset.submitting = "true";

            const submitButtons = form.querySelectorAll(
                'button[type="submit"], input[type="submit"]'
            );

            submitButtons.forEach(function (button) {
                button.disabled = true;

                if (button.tagName === "BUTTON") {
                    button.dataset.originalText = button.textContent;
                    button.textContent = "Procesando...";
                }
            });
        });
    });


    /* =================================
       MENÚ MÓVIL
    ================================= */

    const menuButton = document.getElementById("menu-button");
    const mobileMenu = document.getElementById("mobile-menu");

    if (menuButton && mobileMenu) {

        menuButton.addEventListener("click", function () {

            const isHidden = mobileMenu.classList.contains("hidden");

            mobileMenu.classList.toggle("hidden");

            menuButton.setAttribute(
                "aria-expanded",
                String(isHidden)
            );
        });

        const menuLinks = mobileMenu.querySelectorAll("a");

        menuLinks.forEach(function (link) {

            link.addEventListener("click", function () {

                mobileMenu.classList.add("hidden");

                menuButton.setAttribute(
                    "aria-expanded",
                    "false"
                );
            });
        });
    }

});


/* =================================
   CARRUSEL DE PRODUCTOS
================================= */

document.addEventListener("DOMContentLoaded", function () {

    const carousel = document.getElementById("products-carousel");
    const previousButton = document.getElementById("products-previous");
    const nextButton = document.getElementById("products-next");

    if (!carousel || !previousButton || !nextButton) {
        return;
    }

    function updateCarouselButtons() {

        const maxScroll = carousel.scrollWidth - carousel.clientWidth;

        previousButton.disabled = carousel.scrollLeft <= 2;
        nextButton.disabled = carousel.scrollLeft >= maxScroll - 2;
    }

    function getScrollAmount() {

        const firstSlide = carousel.querySelector(".product-slide");

        if (!firstSlide) {
            return carousel.clientWidth;
        }

        const styles = window.getComputedStyle(carousel);
        const gap = parseFloat(styles.columnGap) || 0;

        return firstSlide.getBoundingClientRect().width + gap;
    }

    previousButton.addEventListener("click", function () {
        carousel.scrollBy({
            left: -getScrollAmount(),
            behavior: "smooth"
        });
    });

    nextButton.addEventListener("click", function () {
        carousel.scrollBy({
            left: getScrollAmount(),
            behavior: "smooth"
        });
    });

    carousel.addEventListener("scroll", updateCarouselButtons, {
        passive: true
    });

    window.addEventListener("resize", updateCarouselButtons);

    updateCarouselButtons();

});
