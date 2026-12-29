# Timesheet

## Data

This folder contains the data used by the project.

**db.sqlite3** is the database used by the Django application. It is not tracked by git, so it is created on your computer:

```bash
uv run python manage.py migrate
uv run python manage.py seed_demo_data
```

`seed_demo_data` fills the database with made up days, working days and paychecks for 2019 and 2020 (731 days and 24 paychecks), so you can try the application. The data is always the same. It only runs when the database has no days yet. Use `--reset` to delete the existing days and paychecks and create the demo data again:

```bash
uv run python manage.py seed_demo_data --reset
```

To start with your own data instead, skip `seed_demo_data` and add your years from the home page.
