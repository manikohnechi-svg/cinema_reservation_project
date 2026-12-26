# Velvet Hall

A cinema booking site built with Django. Customers pick a film, choose how many seats they want and pay from a wallet. Admins run the films, cinemas and showtimes.

![The home page: a cinema screen showing six films in turn, with the light of each film falling on rows of velvet seats](docs/screenshots/slideshow.webp)

The light on the seats comes from the film on the screen, so the hall changes color with every slide.

**Contents:** [About](#about-the-project) | [Features](#what-it-does) | [Screens](#screens) | [Run it](#run-it-on-your-computer) | [Architecture](#architecture) | [The six apps](#the-six-apps) | [Data model](#data-model) | [Booking and refunds](#booking-and-refunds) | [Settings](#settings) | [Limits](#known-limits-and-next-steps)

## About the project

Buying a cinema ticket usually means checking several things first: which films are showing, at which cinema, at what time, and whether there are seats left. Velvet Hall puts all of that in one place and takes the customer from the film to the ticket without a visit to the box office.

A customer creates an account, tops up a wallet and browses the films. Each film page lists every cinema and showtime where it plays, and each cinema page lists what is on there, so people can start from either side. After paying, the customer gets a ticket with a tracking code.

Admins have their own panel. They add films, cinemas and time slots, put screenings on sale with a price and a number of seats, and follow the bookings, customers and wallet transactions. The site does the careful parts for them: it refuses overlapping screenings, and it returns the money when a screening or a cinema is removed.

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

## Architecture

The project follows Django's Model, View, Template pattern (MVT), which keeps the data, the logic and the pages apart.

| Part | Job | In this project |
| --- | --- | --- |
| **Model** | Describes the data and its rules | One class per database table in each app's `models.py`, linked with foreign keys. Models also hold business rules, such as checking for overlapping screenings, counting the seats left and refunding a booking. |
| **View** | Handles a request | Reads or saves data, checks who is allowed to do what, and picks the page to show. Most views are functions. The sign-in, sign-up and log-out steps are classes. |
| **Template** | Draws the page | HTML files in `templates/`. Every page extends `base.html`, and shared parts such as the ticket, the poster and the slideshow live in `templates/partials/`. |

Pages are rendered on the server. JavaScript only adds the slideshow, the seat picker, the confirm dialog and the time slot lookup in the screening form.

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
docs/           the pictures in this README
```

## The six apps

### accounts: users and login

The `User` model extends Django's `AbstractUser` with a phone number, a role (admin or customer) and a wallet balance. People log in with their phone number instead of a username, through a custom backend, `PhoneBackend`, in `accounts/backends.py`.

Signing in starts with the phone number. If the number is known, the site asks for the password. If it is new, the site opens the sign-up form. This app also has the customer home page, the admin dashboard and the customer list, where an admin can read a customer's transactions or delete the account.

### movies: films and genres

A `Movie` has a title, story, genre, director, cast, running time, poster and slideshow image. A film with no poster gets a drawn cover with its title.

Deleting a film is a soft delete: `is_active` becomes false, and the film leaves the lists and the slideshow. Its screenings and bookings stay, because people who already bought a ticket must still be able to see the film.

### cinemas: cinemas and time slots

A `Cinema` has a name, city, address, phone, photo and number of seats. Each cinema has its own daily `ShowTime` slots, for example 18:00 with the name "Evening". The same cinema cannot have two slots at the same time.

A cinema needs at least one active slot to be open for bookings. If an admin removes or switches off the last one, the site asks for confirmation and saves the cinema as inactive.

### screenings: the schedule

A `Screening` is where the other models meet: one film, in one cinema, in one time slot, on one date, with a ticket price and a number of seats on sale.

In the admin form, choosing a cinema loads its time slots without reloading the page, and choosing a film shows when the screening will end. Before saving, the model works out the end time from the running time of the film and refuses a screening that overlaps another one in the same cinema. It also refuses to sell more seats than the hall has.

### reservations: bookings and tickets

A `Reservation` records who booked, how many seats, the total price, the status and a unique tracking code of 8 characters. The status is confirmed, cancelled by customer or cancelled by cinema.

Each reservation keeps its own copy of the film title, cinema name, date and start time. If the screening is deleted later, the ticket still shows what was booked. Anyone with the tracking code can check a booking on the **Track a booking** page, without an account.

### wallet: balance and transactions

Every top-up, ticket purchase and refund is saved as a `Transaction`, with its amount, the balance after it and, for bookings, the tracking code. There are four types: top-up, tickets, refund after a customer cancels, and refund after the cinema cancels.

Customers see their last 20 transactions in the wallet, and admins see all of them for each customer. Topping up goes through a simulated bank page that checks the card fields but charges nothing.

## Data model

```mermaid
erDiagram
    USER ||--o{ RESERVATION : books
    USER ||--o{ TRANSACTION : has
    GENRE |o--o{ MOVIE : groups
    CINEMA ||--o{ SHOWTIME : offers
    MOVIE ||--o{ SCREENING : "is shown in"
    CINEMA ||--o{ SCREENING : hosts
    SHOWTIME ||--o{ SCREENING : "sets the hour of"
    SCREENING |o--o{ RESERVATION : "is booked by"

    USER {
        string phone_number "used to log in"
        string role "admin or customer"
        decimal wallet_balance
    }
    MOVIE {
        string title
        int duration "minutes"
        image poster
        image backdrop "slideshow image"
        bool is_active "false after deleting"
    }
    CINEMA {
        string name
        string city
        int capacity
        bool is_active
    }
    SHOWTIME {
        time time
        string label
        bool is_active
    }
    SCREENING {
        date date
        int price
        int capacity "empty means the whole hall"
        int reserved_seats
        bool is_active
    }
    RESERVATION {
        string tracking_code "8 characters, unique"
        int seat_count
        int total_price
        string status
    }
    TRANSACTION {
        string transaction_type
        decimal amount
        decimal balance_after
    }
```

| From | To | What happens on delete |
| --- | --- | --- |
| User | Reservation, Transaction | Deleted with the user |
| Genre | Movie | The film stays, without a genre |
| Cinema | ShowTime, Screening | Deleted with the cinema, after the refunds |
| Movie, ShowTime | Screening | Deleted with it. The site itself only soft-deletes films |
| Screening | Reservation | The booking stays, with its saved copy of the details |

## Booking and refunds

1. The customer chooses 1 to 10 seats. The site checks the seats left and the wallet balance, then keeps the choice in the session.
2. The review page shows the ticket, the total and what will be left in the wallet.
3. After **Pay**, the site checks the seats, the balance and the start time again. Then it saves the reservation with a tracking code, takes the price from the wallet, adds the seats to the screening and writes a transaction.

| Action | Bookings | Money |
| --- | --- | --- |
| Customer cancels, before the film starts | Marked as cancelled by customer, seats go back on sale | Full refund to the wallet |
| Admin deletes a screening | Marked as cancelled by cinema | Full refund to every customer |
| Admin deletes a cinema | All its bookings marked as cancelled by cinema | Full refund to every customer |
| Admin deletes a film | Nothing changes, its screenings still take place | No refund |


### Who can see what

| Pages | Access |
| --- | --- |
| Cinemas, tracking a booking | Everyone |
| Films, showtimes | Logged-in users |
| Booking and wallet | Customers |
| Dashboard and all management pages | Admins |

## Settings

With no configuration the site runs on SQLite, in a `db.sqlite3` file next to `manage.py`. To use PostgreSQL or set your own secret key, copy `.env.example` to `.env` and edit it.

Git ignores `.env`, `db.sqlite3` and uploaded film images, so each computer keeps its own data.

**Built with** Django 5.2, Pillow, SQLite or PostgreSQL, and plain HTML, CSS and JavaScript. There is no front-end framework, and the pages load nothing from other sites.

## Known limits and next steps

- **Payment is simulated.** A real gateway, such as Zarinpal, would replace the `payment_gateway` view in `wallet/views.py`.
- **Seats are not numbered.** Customers choose how many seats, not which ones. A seat map would be the next big feature.
- **Bookings do not lock the screening.** If two people pay for the last seats at the same moment, both could succeed.
- **The settings are for local use.** Before going online, turn off `DEBUG`, set `ALLOWED_HOSTS` and a private `SECRET_KEY`, and serve static and uploaded files from a web server.

## Credits

A student project at Sharif University of Technology.

The six demo films, their crews and their posters are made up for this project. The fonts are Yesteryear, Figtree, Vazirmatn and Noto Nastaliq Urdu, under the [SIL Open Font License](static/fonts/OFL.txt).
