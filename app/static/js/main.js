// absolute GPT-inema

'use strict';





const API_URL = '/api';

const PRODUCTS_PER_PAGE = 9;

const CURRENCY_FORMATTER = new Intl.NumberFormat('ru-RU', {
    style: 'currency',
    currency: 'RUB'
});





const searchForm = document.getElementById('search-form');
const searchInput = document.getElementById('search-input');

const filtersForm = document.getElementById('filters-form');
const categoryFilter = document.getElementById('category-filter');
const minPriceInput = document.getElementById('min-price');
const maxPriceInput = document.getElementById('max-price');
const resetFiltersButton = document.getElementById('reset-filters-button');

const productsGrid = document.getElementById('products-grid');
const productTemplate = document.getElementById('product-template');
const productsCount = document.getElementById('products-count');

const loadingMessage = document.getElementById('loading-message');
const errorMessage = document.getElementById('error-message');
const emptyMessage = document.getElementById('empty-message');

const pagination = document.getElementById('pagination');
const previousPageButton = document.getElementById('previous-page-button');
const nextPageButton = document.getElementById('next-page-button');
const paginationInfo = document.getElementById('pagination-info');

const productModal = document.getElementById('product-modal');
const closeProductModalButton = document.getElementById('close-product-modal');
const modalCloseButton = document.getElementById('modal-close-button');
const modalAddToCartButton = document.getElementById('modal-add-to-cart-button');

const modalProductName = document.getElementById('modal-product-name');
const modalProductCategory = document.getElementById('modal-product-category');
const modalProductPrice = document.getElementById('modal-product-price');
const modalProductStock = document.getElementById('modal-product-stock');
const modalProductDescription = document.getElementById('modal-product-description');





let categories = [];

let currentPage = 1;

let totalProducts = 0;

let currentFilters = {
    name: '',
    category_id: null,
    min_price: null,
    max_price: null
};

let currentProduct = null;





async function apiRequest(endpoint) {
    const response = await fetch(`${API_URL}${endpoint}`);

    if (!response.ok) {
        throw new Error(`HTTP error: ${response.status}`);
    }

    return await response.json();
}





function formatPrice(price) {
    return CURRENCY_FORMATTER.format(price);
}

function showError(message) {
    errorMessage.textContent = message;
    errorMessage.hidden = false;
}

function hideError() {
    errorMessage.textContent = '';
    errorMessage.hidden = true;
}

function getTotalPages() {
    return Math.max(1, Math.ceil(totalProducts / PRODUCTS_PER_PAGE));
}





async function loadCategories() {
    categories = await apiRequest('/categories');

    for (const category of categories) {
        const option = document.createElement('option');

        option.value = category.id;
        option.textContent = category.name;

        categoryFilter.appendChild(option);
    }
}

function getCategoryName(categoryId) {
    const category = categories.find(
        item => item.id === categoryId
    );

    return category ? category.name : 'Неизвестная категория';
}





async function loadProducts() {
    loadingMessage.hidden = false;
    emptyMessage.hidden = true;
    pagination.hidden = true;

    productsGrid.replaceChildren();

    hideError();

    const params = new URLSearchParams({
        limit: PRODUCTS_PER_PAGE,
        offset: (currentPage - 1) * PRODUCTS_PER_PAGE
    });

    for (const [key, value] of Object.entries(currentFilters)) {
        if (value !== null && value !== '') {
            params.append(key, value);
        }
    }

    try {
        const result = await apiRequest(`/products?${params}`);

        totalProducts = result.pagination.total;

        renderProducts(result.products);

        productsCount.textContent =
            `Найдено товаров: ${totalProducts}`;

        updatePagination();

        if (result.products.length === 0) {
            emptyMessage.hidden = false;
        }

    } catch (error) {
        console.error('Failed to load products:', error);

        showError('Не удалось загрузить товары. Попробуйте обновить страницу.');
        productsCount.textContent = 'Ошибка загрузки';

    } finally {
        loadingMessage.hidden = true;
    }
}





function renderProducts(products) {
    productsGrid.replaceChildren();

    for (const product of products) {
        const fragment = productTemplate.content.cloneNode(true);

        const card = fragment.querySelector('.product-card');

        const name = fragment.querySelector('.product-card__name');
        const price = fragment.querySelector('.product-card__price');
        const stock = fragment.querySelector('.product-card__stock');

        const detailsButton = fragment.querySelector(
            '.product-card__details'
        );

        const addButton = fragment.querySelector(
            '.product-card__add'
        );

        name.textContent = product.name;
        price.textContent = formatPrice(product.price);
        stock.textContent = `В наличии: ${product.stock}`;

        addButton.disabled = product.stock === 0;

        addButton.textContent =
            product.stock === 0 ? 'Нет в наличии' : 'В корзину';

        detailsButton.addEventListener('click', () => {
            openProductModal(product.id);
        });

        productsGrid.appendChild(card);
    }
}





function updatePagination() {
    const totalPages = getTotalPages();

    pagination.hidden = totalProducts === 0;

    paginationInfo.textContent =
        `Страница ${currentPage} из ${totalPages}`;

    previousPageButton.disabled = currentPage <= 1;
    nextPageButton.disabled = currentPage >= totalPages;
}

previousPageButton.addEventListener('click', () => {
    if (currentPage > 1) {
        currentPage--;
        loadProducts();
    }
});

nextPageButton.addEventListener('click', () => {
    if (currentPage < getTotalPages()) {
        currentPage++;
        loadProducts();
    }
});





searchForm.addEventListener('submit', event => {
    event.preventDefault();

    currentFilters.name = searchInput.value.trim();

    currentPage = 1;

    loadProducts();
});

filtersForm.addEventListener('submit', event => {
    event.preventDefault();

    const categoryId = categoryFilter.value;
    const minPrice = minPriceInput.value;
    const maxPrice = maxPriceInput.value;

    if (minPrice !== '' && Number(minPrice) < 0) {
        showError('Минимальная цена не может быть отрицательной.');
        return;
    }

    if (maxPrice !== '' && Number(maxPrice) < 0) {
        showError('Максимальная цена не может быть отрицательной.');
        return;
    }

    if (
        minPrice !== '' &&
        maxPrice !== '' &&
        Number(minPrice) > Number(maxPrice)
    ) {
        showError('Минимальная цена не может превышать максимальную.');
        return;
    }

    currentFilters.category_id =
        categoryId === '' ? null : Number(categoryId);

    currentFilters.min_price =
        minPrice === '' ? null : Number(minPrice);

    currentFilters.max_price =
        maxPrice === '' ? null : Number(maxPrice);

    currentPage = 1;

    loadProducts();
});

resetFiltersButton.addEventListener('click', () => {
    filtersForm.reset();

    searchInput.value = '';

    currentFilters = {
        name: '',
        category_id: null,
        min_price: null,
        max_price: null
    };

    currentPage = 1;

    loadProducts();
});





async function openProductModal(productId) {
    try {
        const product = await apiRequest(`/products/${productId}`);

        currentProduct = product;

        modalProductName.textContent = product.name;
        modalProductCategory.textContent =
            getCategoryName(product.category_id);

        modalProductPrice.textContent = formatPrice(product.price);

        modalProductStock.textContent = `${product.stock}`;

        modalProductDescription.textContent =
            product.description || 'Описание отсутствует.';

        modalAddToCartButton.disabled = product.stock === 0;

        modalAddToCartButton.textContent =
            product.stock === 0 ? 'Нет в наличии' : 'В корзину';

        productModal.showModal();

    } catch (error) {
        console.error('Failed to load product:', error);
        showError('Не удалось загрузить информацию о товаре.');
    }
}

function closeProductModal() {
    productModal.close();
    currentProduct = null;
}

closeProductModalButton.addEventListener('click', closeProductModal);
modalCloseButton.addEventListener('click', closeProductModal);





async function initialize() {
    try {
        await loadCategories();
        await loadProducts();

    } catch (error) {
        console.error('Application initialization failed:', error);

        loadingMessage.hidden = true;

        showError(
            'Не удалось инициализировать приложение. Проверьте соединение с сервером.'
        );
    }
}

initialize();
