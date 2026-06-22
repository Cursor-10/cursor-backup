// document.addEventListener("click", function (event) {

//     const button = event.target.closest(".favorite-btn");

//     if (!button) return;

//     event.preventDefault();

//     const form = button.closest(".favorite-form");

//     fetch(form.action, {
//         method: "POST",
//         headers: {
//             "X-CSRFToken":
//                 form.querySelector("[name=csrfmiddlewaretoken]").value,
//             "X-Requested-With": "XMLHttpRequest",
//         }
//     })
//     .then(response => response.json())
//     .then(data => {

//         const icon = button.querySelector("i");

//         if (data.is_favorite) {
//             button.classList.add("active");
//             icon.className = "fa-solid fa-heart";
//         } else {
//             button.classList.remove("active");
//             icon.className = "fa-regular fa-heart";
//         }

//     })
//     .catch(error => console.error(error));

// });