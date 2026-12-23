# Timesheet

[![CI](https://github.com/simonerigoni/timesheet/actions/workflows/ci.yml/badge.svg?branch=master)](https://github.com/simonerigoni/timesheet/actions/workflows/ci.yml?query=branch%3Amaster) [![License](https://img.shields.io/github/license/simonerigoni/timesheet)](LICENSE.md) [![Python](https://img.shields.io/badge/python-3.15-blue)](pyproject.toml) [![uv](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json)](https://github.com/astral-sh/uv) [![pre-commit](https://img.shields.io/badge/pre--commit-enabled-brightgreen?logo=pre-commit)](https://github.com/pre-commit/pre-commit) [![Renovate](https://img.shields.io/badge/renovate-enabled-brightgreen?logo=renovatebot)](https://renovatebot.com)

## Introduction

Timesheet management Django application. The idea is to have a single app to manage the working hours, plan vacations and keep track of the paychecks. The motivation for this project came from the fact that I just wanted to get rid of a bunch of Excel spreadsheets I was using to do these tasks

The current configuration is suited for my needs regarding the types of working hours provided by the Italian legislation e.g. [CIGO](https://it.wikipedia.org/wiki/Cassa_integrazione_guadagni), PAR, [Vacation](https://it.wikipedia.org/wiki/Ferie) etc.

Day Types:
* Working Day - WOD
* Non Working Day - NWD

Hours Type:
* Office Working Hours - WOH
* Extra Working Hours - EWO
* Vacation Hours - VAC
* PAR Hours - PAR
* CIGO Hours - CIG
* Mild Illness Hours - IND
* Sick Leave Hours - SIC
* Generic Permit Hours - GPH (e.g. Blood donation)
* Smartworking Hours - SMA
* Reduction of Working Hours - RWH

The application also tracks a monthly paycheck. A payslip can be attached to a paycheck; it must be a PDF, and its size must be within `TIMESHEET_MAX_UPLOAD_MB`.

Public holidays are computed from `TIMESHEET_HOLIDAYS_COUNTRY` and `TIMESHEET_HOLIDAYS_SUBDIVISION` (see Local configuration). The defaults are Italy and Milan (MI). For example, with those defaults the holidays in 2020 are:
* New Year’s Day (Capodanno) – 01/01/2020
* Epiphany (Epifania) - 06/01/2020
* Easter Monday (Lunedì di Pasqua) – 13/04/2020
* Liberation Day (Liberazione dal nazifascismo) - 25/04/2020
* Labour Day (Festa del lavoro) - 01/05/2020
* Republic Day (Festa della Repubblica) - 02/06/2020
* Assumption of Mary (Assunzione di Maria) – 15/08/2020
* All Saint’s Day (Ognissanti) - 01/11/2020
* Saint Ambrose Patron of Milan (Sant'Ambrogio Patrono di Milano) - 07/12/2020 (only valid for Milan)
* Immaculate Conception (Immacolata Concezione) - 08/12/2020
* Christmas Day (Natale di Gesù) - 25/12/2020
* St. Stephen’s Day (Santo Stefano) - 26/12/2020

## Software and Libraries

This project uses Python 3.15 and the most important packages are:

- [Django](https://www.djangoproject.com/)
- [holidays](https://pypi.org/project/holidays/)
- [python-dateutil](https://pypi.org/project/python-dateutil/)
- [python-dotenv](https://pypi.org/project/python-dotenv/)

The front end is loaded from [jsDelivr](https://www.jsdelivr.com/):
- [Bootstrap](https://getbootstrap.com/) 4.5.0
- [jQuery](https://jquery.com/) 3.5.1
- [Chart.js](https://www.chartjs.org/) 2.9.3
- [bootstrap-select](https://developer.snapappointments.com/bootstrap-select/) 1.13.14

## Data

Have a look at the `data` folder and its [DATA.md](data/DATA.md) file.

Demo data to try the application can be created with `manage.py seed_demo_data`.

## Local configuration

To set up a local environment and install all dependencies, run `uv sync` from the project folder.

Copy `.env.example` to `.env` and adjust the values if you need to:

```bash
cp .env.example .env
```

Settings are read in `timesheet_project/config.py`. A project-root `.env` is required unless `ENV` is already set in the process environment (CI sets `ENV=github`). When `.env` is loaded, values already set in the process environment still take precedence. `DJANGO_SECRET_KEY` is always required: local development uses the dummy in `.env.example`, and CI passes a test-only dummy. There is no in-code fallback key.

For anything other than local use, set:

- `ENV` — environment name (default: `local`; does not change `DEBUG`)
- `DJANGO_DEBUG` — `true` or `false` (default: `true`)
- `DJANGO_SECRET_KEY` — required (see `.env.example` for a local dummy)
- `DJANGO_ALLOWED_HOSTS` — comma-separated hostnames (default: empty; fine for local `DEBUG`)
- `TIMESHEET_HOLIDAYS_COUNTRY` — ISO country code for public holidays (default: `IT`)
- `TIMESHEET_HOLIDAYS_SUBDIVISION` — province or state of that country (default: `MI` when the country is `IT`, otherwise empty; empty means national holidays only)
- `TIMESHEET_DEFAULT_DAILY_HOURS` — hours in a working day (default: `8`; must be between 1 and 24)
- `TIMESHEET_MAX_UPLOAD_MB` — maximum size of a payslip upload, in megabytes (default: `5`)

Then run the checks with:

```bash
uv run pre-commit run --all-files
uv run pytest
```

## Code Quality

Code quality is maintained through automated checks and linting using pre-commit.

Pre-commit is a framework for managing and maintaining multi-language pre-commit hooks. A pre-commit hook is a script that runs before a commit operation in a version control system. This allows to shift left code quality checks and remediations. You can change the hooks by updating the file `.pre-commit-config.yaml`.

To trigger the pre-commit hooks without an actual commit you can run `uv run pre-commit run --all-files -v`.

It is also possible to run manually the individual tools:

- `uv run ruff check --fix`
- `uv run ruff format .`
- `uv run pyright .`

## Testing

Tests are implemented using `pytest` and coverage is tracked with `pytest-cov`. See [tests/TESTS.md](tests/TESTS.md) for how to run them and what each test file covers; the coverage report is in [tests/COVERAGE.md](tests/COVERAGE.md).

## Running the code

Create the database and fill it with demo data (see [DATA.md](data/DATA.md)):

```bash
uv run python manage.py migrate
uv run python manage.py seed_demo_data
```

Then run the application with `uv run python manage.py runserver`. The default url to connect to it is http://127.0.0.1:8000/

## Results

The django application 

![Home](images/home.JPG)

In the home we have a list of already created Years and we can also **Add** or **Delete** a new Year. We can also use a **massive edit** feature

![Report](images/report.JPG)

In the Report section we can select the Years we want to consider and have a summary of the Day Type, Working Hours Type and Paychecks

![Year](images/year.JPG)

When selecting a Year we can see a detailed view of the year in which we can change the Day Type for a given day

![Month](images/month.JPG)

When selecting a Month we have a detailed calendar view in which we can change the composition of the Working Day

## List of activities

In the [TODO.md](TODO.md) file you can find the list of tasks and ongoing activities.

## Licensing and Acknowledgements

Have a look at [LICENSE.md](LICENSE.md).

The calendar views are based on this awesome [post](https://www.huiwenteo.com/normal/2018/07/24/django-calendar.html) from [www.huiwenteo.com](https://www.huiwenteo.com)

The dropdown is from this [post](https://web.archive.org/web/20190717091931/https://bootstrapious.com/p/bootstrap-multiselect-dropdown) from [https://bootstrapious.com](https://web.archive.org/web/20240806083243/https://bootstrapious.com/)

## Outro

I hope this repository was interesting and thank you for taking the time to check it out. On my website you can find an [article](https://www.simonerigoni.net/) about it, on Medium a [story](https://medium.com/@simone-rigoni01/just-another-boring-timesheet-django-application-39c59e55a0ee) and on my Blogspot you can find the same [post](https://simonerigoni01.blogspot.com/) in Italian. Let me know if you have any question and if you like the content that I create feel free to [buy me a coffee](https://www.buymeacoffee.com/simonerigoni).
