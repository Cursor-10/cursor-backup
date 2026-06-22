 function changeMainImage(button, imageUrl){
        const mainImage = document.getElementById("mainProductImage");

        if(mainImage){
            mainImage.src = imageUrl;
        }

        const thumbnails = document.querySelectorAll(".thumbnail-item");

        thumbnails.forEach(function(item){
            item.classList.remove("active");
        });

        button.classList.add("active");
    }

    function increaseQuantity(maxQuantity){
        const quantityInput = document.getElementById("quantityInput");

        if(!quantityInput){
            return;
        }

        let currentValue = parseInt(quantityInput.value);

        if(currentValue < maxQuantity){
            quantityInput.value = currentValue + 1;
        }
    }

    function decreaseQuantity(){
        const quantityInput = document.getElementById("quantityInput");

        if(!quantityInput){
            return;
        }

        let currentValue = parseInt(quantityInput.value);

        if(currentValue > 1){
            quantityInput.value = currentValue - 1;
        }
    }