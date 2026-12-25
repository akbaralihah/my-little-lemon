# Little Lemon API

Website and REST API for the Little Lemon restaurant, built with Django REST Framework and Djoser.

## Run

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py loaddata demo_menu
python manage.py createsuperuser
python manage.py runserver
```

Run the tests with `python manage.py test`.

## Pages

| Page | Content |
|---|---|
| `/` | Home |
| `/about/` | About the restaurant |
| `/menu/`, `/menu_item/{id}/` | Menu and a single dish |
| `/book/` | Table booking form |
| `/reservations/` | All reservations |

## Endpoints

| Endpoint | Methods | Who |
|---|---|---|
| `/api/users/` | POST | Anyone (registration) |
| `/token/login/` | POST | Anyone with an account |
| `/api/users/me/` | GET | Authenticated |
| `/api/groups/manager/users`, `/api/groups/delivery-crew/users` | GET, POST | Manager, admin |
| `/api/groups/.../users/{id}` | DELETE | Manager, admin |
| `/api/categories` | GET / POST | Authenticated / manager, admin |
| `/api/menu-items` | GET / POST | Authenticated / manager, admin |
| `/api/menu-items/{id}` | GET / PUT, PATCH, DELETE | Authenticated / manager, admin |
| `/api/cart/menu-items` | GET, POST, DELETE | Customer |
| `/api/orders` | GET / POST | Authenticated (scoped by role) / customer |
| `/api/orders/{id}` | GET / PUT, PATCH / DELETE | Scoped by role / manager, admin, assigned crew / manager, admin |
| `/api/bookings` | GET (`?date=YYYY-MM-DD`), POST | Anyone |

Menu query parameters: `category` (slug), `featured`, `min_price`, `max_price`, `search`, `ordering`, `page`.
