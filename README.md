# Daily Basket

An educational online grocery storefront starter. The original project synopsis is in `DMart_Clone_Project_Synopsis_and_Structure.txt`; this implementation uses its own name, visuals, and sample content.

## Phase 1 starter

- Responsive React/Vite storefront with category navigation, product search, sample product cards, and a session-only basket.
- Login and registration screen layouts (form submissions currently return to the storefront; authentication is not connected yet).
- Django REST Framework API for customer auth, addresses, products/categories, carts, coupons, checkout, order history, cancellation, and reorder. SQLite is the local default; MySQL can be selected through environment variables.

## Backend API

The Django API is available under `/api/`. Public routes include `POST /auth/register/`, `POST /auth/login/`, `GET /categories/`, and `GET /products/` (supports `search`, `category`, `min_price`, `max_price`, and `ordering`). Send the returned token as `Authorization: Token <key>` to use customer routes for `/auth/me/`, `/addresses/`, `/cart/`, `/checkout/`, and `/orders/`. Checkout accepts an `address_id`, optional `coupon_code`, and `payment_method` (`cod` or simulated `online`). Product and order administration is available through Django Admin at `/admin/` for staff users.

## Run the frontend

```powershell
cd frontend
npm install
npm run dev
```

## Run the backend

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

To use MySQL, copy `backend/.env.example` to `backend/.env`, enter your local MySQL password, and keep `DATABASE_ENGINE=mysql`. Django loads this file automatically. SQLite remains the default when the setting is omitted. Never commit `backend/.env`.

## Next roadmap steps

1. Create Django apps and models for users, catalog, cart, and orders.
2. Add migrations and seed grocery categories and products.
3. Implement API-backed authentication, catalog, cart, coupons, and checkout.
4. Add admin workflows and order management.
