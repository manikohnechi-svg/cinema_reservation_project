# Velvet Hall

A cinema booking site built with Django. Customers pick a film, choose how many seats they want and pay from a wallet. Admins run the films, cinemas and showtimes.

![The home page: a cinema screen showing six films in turn, with the light of each film falling on rows of velvet seats](docs/screenshots/slideshow.webp)

The light on the seats comes from the film on the screen, so the hall changes color with every slide.

## What it does

**Customers**

- Sign up and log in with a phone number
- Browse films by title or genre and see their showtimes by date
- Book up to 10 seats at a time and get a ticket with a tracking code
- Cancel before the film starts and get the full price back in the wallet
- Check any booking by its tracking code, without logging in

**Admins**

- Add films with a poster and a slideshow image
- Add cinemas and their daily time slots
- Schedule screenings, with a check that stops two films from overlapping in the same cinema
- Delete a screening or a whole cinema, and every booking in it is refunded automatically
- See customers, bookings and wallet transactions

## Screens

![The films page with a genre filter, a search box and six posters](docs/screenshots/films.jpg)

| Film and showtimes | Choosing seats |
| --- | --- |
| ![A film page with its poster, story, cast and showtimes](docs/screenshots/film.jpg) | ![Ten velvet seats, three of them selected, next to the running total](docs/screenshots/seats.jpg) |
| **Tickets** | **Sign in** |
| ![Two paper tickets with tracking codes, and one stamped Cancelled](docs/screenshots/tickets.jpg) | ![A stage with open red curtains around the phone number form](docs/screenshots/sign-in.jpg) |
| **Admin dashboard** | **Scheduling a screening** |
| ![Counts of films, cinemas, screenings, bookings and customers above the next screenings](docs/screenshots/admin-dashboard.jpg) | ![The screening form, showing when the chosen film starts and ends](docs/screenshots/admin-screening.jpg) |

It works on phones too:

![Four phone screens: home, a film, the seat picker and the tickets](docs/screenshots/phone.jpg)

## Run it on your computer

You need [Python](https://www.python.org) 3.10 or newer and [Git](https://git-scm.com). There is no database server to install, the site uses SQLite.

**Windows**

```
git clone https://github.com/manikohnechi-svg/cinema_reservation_project
cd cinema_reservation_project
py -m venv venv
venv\Scripts\python -m pip install -r requirements.txt
venv\Scripts\python manage.py migrate
venv\Scripts\python manage.py load_demo
venv\Scripts\python manage.py createsuperuser
venv\Scripts\python manage.py runserver
```

**macOS and Linux**

```
git clone https://github.com/manikohnechi-svg/cinema_reservation_project
cd cinema_reservation_project
python3 -m venv venv
venv/bin/python -m pip install -r requirements.txt
venv/bin/python manage.py migrate
venv/bin/python manage.py load_demo
venv/bin/python manage.py createsuperuser
venv/bin/python manage.py runserver
```

Then open http://127.0.0.1:8000.

- `load_demo` is optional. It adds six films, three cinemas and a week of screenings.
- `createsuperuser` makes the admin account. Use an 11-digit phone number, because that is how you log in.
- Any other 11-digit number opens a new customer account.
- The payment page is a simulation. It charges nothing, so use a made-up card number.

To use PostgreSQL or set your own secret key, copy `.env.example` to `.env` and edit it. Git ignores that file.

## Built with

- Django 5.2 and Pillow
- SQLite by default, PostgreSQL if you prefer it
- Plain HTML, CSS and JavaScript, with no front-end framework and nothing loaded from other sites

## Project layout

```
accounts/       users, phone login, customer home, admin dashboard
movies/         films, genres, posters, the load_demo command
cinemas/        cinemas and their time slots
screenings/     a film, in a cinema, in a time slot, on a date
reservations/   bookings, tickets, tracking codes, cancelling
wallet/         balance, top-ups, transaction history
config/         settings and main URLs
templates/      every page, plus shared parts in templates/partials
static/         stylesheet, script and fonts
docs/           screenshots and architecture notes
```

[docs/architecture.md](docs/architecture.md) explains the data model, how a booking moves money, and the known limits.

## Credits

A student project at Sharif University of Technology.

The six demo films, their crews and their posters are made up for this project. The fonts are Yesteryear, Figtree, Vazirmatn and Noto Nastaliq Urdu, under the [SIL Open Font License](static/fonts/OFL.txt).
