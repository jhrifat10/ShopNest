
# ShopNest – Django E-commerce Platform

ShopNest is a Django-based e-commerce web application that provides an online shopping experience with product browsing, search and filtering, shopping cart management, checkout, online payment integration, and order management.

## Features

- **User Authentication:** Registration, login, logout, and Google sign-in.
- **Product Management:** Browse products, explore categories, and view product details.
- **Product Search and Filtering:** Search products and filter by category and price.
- **Shopping Cart:** Add products, update quantities, and remove items.
- **Checkout:** Submit customer and delivery information.
- **Online Payment:** SSLCommerz payment gateway integration.
- **Order Management:** View order information and order history.
- **Order Confirmation Email:** Send confirmation emails to customers.
- **Product Ratings:** Customers can submit product ratings.
- **User Profile:** View profile information and order history.
- **Django Admin:** Manage products, categories, orders, and application data.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend programming language |
| Django 6.0 | Web framework |
| SQLite | Development database |
| HTML5 | Page structure |
| CSS3 | Styling |
| JavaScript | Client-side functionality |
| Bootstrap | Responsive UI components |
| Font Awesome | Icons |
| django-allauth | Authentication and Google sign-in |
| SSLCommerz | Online payment gateway |
| Requests | HTTP requests |
| Pillow | Image handling |

## Project Structure

```text
ShopNest/
│
├── ShopNest/
│   ├── __init__.py
│   ├── settings.py
│   ├── urls.py
│   ├── asgi.py
│   └── wsgi.py
│
├── shop/
│   ├── migrations/
│   ├── templates/
│   ├── __init__.py
│   ├── admin.py
│   ├── apps.py
│   ├── Context_Processors.py
│   ├── forms.py
│   ├── models.py
│   ├── urls.py
│   ├── utils.py
│   └── views.py
│
├── tempelates/
│   └── shop/
│       ├── email/
│       └── ...
│
├── static/
├── media/
├── .gitignore
├── manage.py
└── README.md
```

**Note:** The project currently uses the folder name `tempelates`. Keep this exact spelling unless you also update the template directory in `settings.py`.

## Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/jhrifat10/ShopNest.git
cd ShopNest
```

### 2. Create a Virtual Environment

**Windows (PowerShell):**

```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install "Django>=6.0,<6.1" "django-allauth[socialaccount]" requests Pillow
```

If you have a `requirements.txt` file:

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Set the following environment variables before running the application.

**Windows PowerShell:**

```powershell
$env:DJANGO_SECRET_KEY="your-django-secret-key"
$env:SSLCOMMERZ_STORE_ID="your-store-id"
$env:SSLCOMMERZ_STORE_PASSWORD="your-store-password"
$env:EMAIL_HOST_USER="your-email@gmail.com"
$env:EMAIL_HOST_PASSWORD="your-gmail-app-password"
```

Use your own credentials. Never publish secret keys or passwords on GitHub.

### 5. Apply Database Migrations

```bash
py manage.py makemigrations
py manage.py migrate
```

### 6. Create a Superuser

```bash
py manage.py createsuperuser
```

### 7. Run the Development Server

```bash
py manage.py runserver
```

Open the application:

```text
http://127.0.0.1:8000/
```

Django Admin:

```text
http://127.0.0.1:8000/admin/
```

## Google Sign-In Configuration

To enable Google sign-in:

1. Open Google Cloud Console.
2. Create or select a project.
3. Configure the OAuth consent screen.
4. Create an OAuth 2.0 Client ID.
5. Add the following local redirect URI:

```text
http://127.0.0.1:8000/accounts/google/login/callback/
```

6. Open Django Admin.
7. Navigate to **Social Applications**.
8. Add a Google application.
9. Enter the Google Client ID and Client Secret.
10. Select the configured site and save.

For deployment, configure the correct HTTPS redirect URI.

## SSLCommerz Payment Configuration

ShopNest uses SSLCommerz for online payment processing.

Configure these environment variables:

```text
SSLCOMMERZ_STORE_ID
SSLCOMMERZ_STORE_PASSWORD
SSLCOMMERZ_API_URL
SSLCOMMERZ_VALIDATION_URL
```

For testing, use the SSLCommerz sandbox environment.

Use production credentials and production API endpoints only when your merchant account is approved and the website is ready.

Never expose payment credentials in source code or public repositories.

## Email Configuration

The application uses SMTP to send order confirmation emails.

Configure:

```text
EMAIL_HOST_USER
EMAIL_HOST_PASSWORD
```

For Gmail SMTP, use a Google App Password where required.

Never publish your Gmail App Password on GitHub.

## Useful Django Commands

**Run system checks:**

```bash
py manage.py check
```

**Create migrations:**

```bash
py manage.py makemigrations
```

**Apply migrations:**

```bash
py manage.py migrate
```

**Run development server:**

```bash
py manage.py runserver
```

**Collect static files:**

```bash
py manage.py collectstatic
```

## Security and Deployment Notes

Before deploying ShopNest:

- Set `DEBUG = False`.
- Use a strong and private `DJANGO_SECRET_KEY`.
- Configure `ALLOWED_HOSTS` for your deployed domain.
- Enable HTTPS.
- Configure secure cookie settings.
- Use a production-ready database.
- Configure production SSLCommerz credentials.
- Configure email credentials through environment variables.
- Run database migrations.
- Collect and configure static files.
- Keep `.env`, database files, and secret credentials out of Git.
- Test payment success, failure, and cancellation handling.

The development settings are not automatically production-ready. Review all deployment settings before publishing the application.

## Author

**Jihadul Islam Rifat**

- GitHub: [jhrifat10](https://github.com/jhrifat10)
- Project Repository: [ShopNest](https://github.com/jhrifat10/ShopNest)

---

If you find this project useful, feel free to explore the repository and share your feedback.
