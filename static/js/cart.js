document.addEventListener("click", function (event) {

    const button = event.target.closest(".add-cart-btn");

    if (!button) {
        return;
    }

    event.preventDefault();

    const productId = button.dataset.productId;
    const quantityInput = document.getElementById("quantityInput");
    const quantity = quantityInput ? Math.max(1, parseInt(quantityInput.value, 10) || 1) : 1;

    const csrfToken = document
        .querySelector('meta[name="csrf-token"]')
        .getAttribute("content");

    console.log(quantity);
    fetch(`/orders/cart/add/${productId}/`, {
        method: "POST",
        headers: {
            "X-CSRFToken": csrfToken,
            "Content-Type": "application/json",
        },
        body: JSON.stringify({ quantity: quantity })
    })
    .then(response => response.json())
    .then(data => {
        if (!data.success) {
            alert(data.message || "Unable to add product to cart.");
        }
    })
    .catch(error => {
        console.error(error);
    });

});