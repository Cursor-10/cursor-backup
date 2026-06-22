const imageInput = document.getElementById("images");
const previewContainer = document.getElementById("preview-container");

const dataTransfer = new DataTransfer();

if (imageInput) {

    imageInput.addEventListener("change", function (e) {

        for (let file of e.target.files) {
            dataTransfer.items.add(file);
        }

        imageInput.files = dataTransfer.files;

        // حذف الصور المؤقتة فقط
        document.querySelectorAll(".preview-item").forEach(item => {
            item.remove();
        });

        Array.from(imageInput.files).forEach(file => {

            const reader = new FileReader();

            reader.onload = function (event) {

                const item = document.createElement("div");

                item.classList.add("gallery-item");
                item.classList.add("preview-item");

                item.innerHTML = `
                    <img src="${event.target.result}">
                `;

                // إدراج الصورة قبل مربع الإضافة
                const uploadBox = document.querySelector(".upload-box");

                previewContainer.insertBefore(item, uploadBox);

            };

            reader.readAsDataURL(file);

        });

    });

}