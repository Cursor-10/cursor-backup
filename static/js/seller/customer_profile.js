document.addEventListener("DOMContentLoaded", () => {
    const stars = document.querySelectorAll(".star-rating span");
    const ratingInput = document.getElementById("rating-value");
 
    if (!stars.length || !ratingInput) return;
 
    stars.forEach((star) => {
        star.addEventListener("click", function () {
            const value = this.dataset.value;
 
            ratingInput.value = value;
 
            stars.forEach((s) => {
                if (s.dataset.value <= value) {
                    s.innerHTML = "★";
                } else {
                    s.innerHTML = "☆";
                }
            });
        });
    });
});
 