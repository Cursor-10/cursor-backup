document.addEventListener("DOMContentLoaded", function(){

    const filterForm = document.getElementById("filterForm");
    const searchForm = document.getElementById("searchForm");
    const searchInput = document.getElementById("productSearchInput");
    const resultsContainer = document.getElementById("productsResults");
    const clearFiltersBtn = document.getElementById("clearFiltersBtn");

    let searchTimer = null;

    function buildQueryParams(){
        const params = new URLSearchParams();

        if(searchForm){
            const searchData = new FormData(searchForm);

            for(const [key, value] of searchData.entries()){
                if(value !== ""){
                    params.set(key, value);
                }
            }
        }

        if(filterForm){
            const filterData = new FormData(filterForm);

            for(const [key, value] of filterData.entries()){
                if(value !== ""){
                    params.set(key, value);
                }
            }
        }

        return params;
    }

    function fetchProducts(params, updateUrl=true){
        const queryString = params.toString();

        const url = queryString
            ? `${window.location.pathname}?${queryString}`
            : window.location.pathname;

        resultsContainer.classList.add("products-loading");

        fetch(url, {
            method: "GET",
            headers: {
                "X-Requested-With": "XMLHttpRequest",
            },
        })
        .then(response => response.json())
        .then(data => {
            resultsContainer.innerHTML = data.html;

            if(updateUrl){
                window.history.pushState({}, "", url);
            }
        })
        .catch(error => {
            console.error("AJAX filter error:", error);
        })
        .finally(() => {
            resultsContainer.classList.remove("products-loading");
        });
    }

    if(filterForm){
        filterForm.addEventListener("submit", function(event){
            event.preventDefault();
            fetchProducts(buildQueryParams());
        });

        const filterInputs = filterForm.querySelectorAll("select, input");

        filterInputs.forEach(function(input){
            input.addEventListener("change", function(){
                fetchProducts(buildQueryParams());
            });
        });
    }

    if(searchForm){
        searchForm.addEventListener("submit", function(event){
            event.preventDefault();
            fetchProducts(buildQueryParams());
        });
    }

    if(searchInput){
        searchInput.addEventListener("input", function(){
            clearTimeout(searchTimer);

            searchTimer = setTimeout(function(){
                fetchProducts(buildQueryParams());
            }, 450);
        });
    }

    if(clearFiltersBtn){
        clearFiltersBtn.addEventListener("click", function(event){
            event.preventDefault();

            if(filterForm){
                filterForm.reset();
            }

            if(searchInput){
                searchInput.value = "";
            }

            fetchProducts(new URLSearchParams());
        });
    }

    document.addEventListener("click", function(event){

        const storeLink = event.target.closest(".ajax-store-link");

        if(storeLink){
            event.preventDefault();

            const url = new URL(storeLink.href);
            const params = new URLSearchParams(url.search);

            if(filterForm){
                const sellerInput = filterForm.querySelector("[name='seller']");

                if(sellerInput && params.get("seller")){
                    sellerInput.value = params.get("seller");
                }
            }

            fetchProducts(params);
        }

    });

});
