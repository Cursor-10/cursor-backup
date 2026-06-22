// ================= IMAGE GALLERY =================

let currentImageIndex = 0;

function changeMainImage(button, imageUrl) {
    const mainImage = document.getElementById("mainProductImage");
    const thumbnails = document.querySelectorAll(".thumbnail-item");

    if (!mainImage || !thumbnails.length || !button) {
        return;
    }

    mainImage.classList.remove("fade-in");
    void mainImage.offsetWidth;
    mainImage.classList.add("fade-in");
    mainImage.src = imageUrl;

    thumbnails.forEach(function (item) {
        item.classList.remove("active");
    });

    button.classList.add("active");
    currentImageIndex = Array.from(thumbnails).indexOf(button);
}

function showImage(index) {
    const thumbnails = document.querySelectorAll(".thumbnail-item");
    const mainImage = document.getElementById("mainProductImage");

    if (!thumbnails.length || !mainImage) {
        return;
    }

    if (index < 0) {
        index = thumbnails.length - 1;
    }

    if (index >= thumbnails.length) {
        index = 0;
    }

    currentImageIndex = index;

    thumbnails.forEach(function (item) {
        item.classList.remove("active");
    });

    thumbnails[currentImageIndex].classList.add("active");

    const image = thumbnails[currentImageIndex].querySelector("img");
    if (image) {
        mainImage.classList.remove("fade-in");
        void mainImage.offsetWidth;
        mainImage.classList.add("fade-in");
        mainImage.src = image.src;
    }
}

function nextImage() {
    showImage(currentImageIndex + 1);
}

function previousImage() {
    showImage(currentImageIndex - 1);
}

// ================= QUANTITY =================

function increaseQuantity(maxQuantity) {
    const quantityInput = document.getElementById("quantityInput");

    if (!quantityInput) {
        return;
    }

    let currentValue = parseInt(quantityInput.value, 10) || 1;
    const limit = Number.isFinite(maxQuantity) ? maxQuantity : Infinity;

    if (currentValue < limit) {
        quantityInput.value = currentValue + 1;
    }
}

function decreaseQuantity() {
    const quantityInput = document.getElementById("quantityInput");

    if (!quantityInput) {
        return;
    }

    let currentValue = parseInt(quantityInput.value, 10) || 1;

    if (currentValue > 1) {
        quantityInput.value = currentValue - 1;
    }
}

// ================= INTERACTIVE STAR REVIEW =================

document.addEventListener("DOMContentLoaded", function () {
    const starInputs = document.querySelectorAll(".interactive-stars input[type='radio']");
    const starLabels = document.querySelectorAll(".interactive-stars label");

    starLabels.forEach(function (label) {
        label.addEventListener("mouseenter", function () {
            const input = document.getElementById(label.getAttribute("for"));
            if (!input) {
                return;
            }

            starLabels.forEach(function (item) {
                const itemInput = document.getElementById(item.getAttribute("for"));
                if (itemInput && Number(itemInput.value) <= Number(input.value)) {
                    item.classList.add("hovered");
                } else {
                    item.classList.remove("hovered");
                }
            });
        });
    });

    document.querySelectorAll(".interactive-stars").forEach(function (container) {
        container.addEventListener("mouseleave", function () {
            container.querySelectorAll("label").forEach(function (label) {
                label.classList.remove("hovered");
            });
        });
    });

    starInputs.forEach(function (input) {
        input.addEventListener("change", function () {
            starLabels.forEach(function (label) {
                label.classList.remove("selected");
            });

            starInputs.forEach(function (item) {
                if (Number(item.value) <= Number(input.value)) {
                    const itemLabel = document.querySelector('label[for="' + item.id + '"]');
                    if (itemLabel) {
                        itemLabel.classList.add("selected");
                    }
                }
            });
        });
    });
});