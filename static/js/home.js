document.addEventListener("DOMContentLoaded", function () {
    const messages = document.querySelectorAll(".auto-hide-message");

    messages.forEach((message) => {
        setTimeout(() => {
            message.style.transition = "opacity 0.45s ease";
            message.style.opacity = "0";

            setTimeout(() => {
                message.remove();
            }, 450);
        }, 3000);
    });

    document.querySelectorAll(".favorite-btn").forEach((button) => {
        button.addEventListener("click", function (event) {
            event.preventDefault();
            event.stopPropagation();

            const url = button.dataset.favoriteUrl;
            const csrfToken = document.querySelector('meta[name="csrf-token"]')?.getAttribute("content");
            const icon = button.querySelector("i");

            if (!url) return;

            fetch(url, {
                method: "POST",
                headers: {
                    "X-CSRFToken": csrfToken || "",
                    "X-Requested-With": "XMLHttpRequest"
                }
            })
            .then((response) => {
                if (!response.ok) {
                    throw new Error("Request failed");
                }
                return response.json();
            })
            .then((data) => {
                if (data && data.success !== undefined) {
                    button.classList.toggle("active", data.is_favorite);
                    if (icon) {
                        icon.className = data.is_favorite
                            ? "fa-solid fa-heart"
                            : "fa-regular fa-heart";
                    }
                }
            })
            .catch(() => {
                window.location.reload();
            });
        });
    });
});
