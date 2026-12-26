# Architecture

Velvet Hall is a Django project with six apps. Pages are rendered on the server. JavaScript only adds the slideshow, the seat picker, the confirm dialog and the time slot lookup in the screening form.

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

A `ShowTime` is a daily slot of a cinema, such as 18:00. A `Screening` puts one film in one slot on one date.

## How a booking works

1. The customer chooses 1 to 10 seats. The site checks the seats left and the wallet balance, then keeps the choice in the session.
2. On the review page the site checks both again, and also that the film has not started.
3. After **Pay**, it saves the reservation with a tracking code, takes the price from the wallet, adds the seats to the screening and writes a transaction.

The reservation also keeps its own copy of the film title, cinema name, date and start time. If the screening is deleted later, the ticket still shows what was booked.

## When something is cancelled or deleted

| Action | Bookings | Money |
| --- | --- | --- |
| Customer cancels, before the film starts | Marked as cancelled by customer, seats go back on sale | Full refund to the wallet |
| Admin deletes a screening | Marked as cancelled by cinema | Full refund to every customer |
| Admin deletes a cinema | All its bookings marked as cancelled by cinema | Full refund to every customer |
| Admin deletes a film | Nothing changes, its screenings still take place | No refund |

Deleting a film only hides it, by setting `is_active` to false. People who already hold a ticket can still use it.

Every change to a wallet writes a `Transaction` with the balance after it.

## Rules the site enforces

- Two screenings cannot overlap in the same cinema. The end time is the start time plus the running time of the film.
- A screening cannot sell more seats than its hall has.
- A cinema with no active time slot is saved as inactive, after the admin confirms it.

## Who can see what

| Pages | Access |
| --- | --- |
| Cinemas, tracking a booking | Everyone |
| Films, showtimes | Logged-in users |
| Booking, tickets, wallet | Customers |
| Dashboard, films, cinemas, screenings, bookings, customers | Admins |

`accounts/backends.py` logs users in by phone number. A user made with `createsuperuser` gets the admin role.

## Settings

With no configuration the site runs on SQLite, in a `db.sqlite3` file next to `manage.py`. `config/settings.py` also reads an optional `.env` file, where you can set `SECRET_KEY` or switch to PostgreSQL. `.env.example` lists the options. Git ignores `.env`, `db.sqlite3` and uploaded film images, so each computer keeps its own data.

## Known limits

- The payment gateway is simulated. A real one would replace the `payment_gateway` view in `wallet/views.py`.
- Customers choose a number of seats, not numbered places.
- Bookings do not lock the screening row. If two people pay for the last seats at the same moment, both could succeed.
- The settings are for local use. Before putting the site online, turn off `DEBUG`, set `ALLOWED_HOSTS` and a private `SECRET_KEY`, and serve static and uploaded files from a web server.
