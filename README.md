# Timesheet

[![CI](https://github.com/simonerigoni/timesheet/actions/workflows/ci.yml/badge.svg?branch=master)](https://github.com/simonerigoni/timesheet/actions/workflows/ci.yml?query=branch%3Amaster) [![License](https://img.shields.io/github/license/simonerigoni/timesheet)](LICENSE.md) [![Python](https://img.shields.io/badge/python-3.15-blue)](pyproject.toml) [![uv](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/uv/main/assets/badge/v0.json)](https://github.com/astral-sh/uv) [![pre-commit](https://img.shields.io/badge/pre--commit-enabled-brightgreen?logo=pre-commit)](https://github.com/pre-commit/pre-commit) [![Renovate](https://img.shields.io/badge/renovate-enabled-brightgreen?logo=renovatebot)](https://renovatebot.com)

**Big refactor needed. Code is pretty messy. I'll do it as soon as I have some free time.**

## Introduction

Timesheet management Django application. The idea is to a have a single app to manage the working hours, plan vacations and keep track of the paychecks. The motivation for this project came from the fact that I just wanted to get rid of a bunch of Excel spreadsheets I was using to do this tasks

The current configuration is suited for my needs regarding the types of working hours provided by the Italian legislation e.g. [CIGO](https://it.wikipedia.org/wiki/Cassa_integrazione_guadagni), PAR, [Vacation](https://it.wikipedia.org/wiki/Ferie) ecc.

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

Monthly Paycheck 

Also the working days/non working days are based on Italian legislation:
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

Some dummy data is present in the database `db.sqlite3` that can be used as reference

## Software and Libraries

This project uses Python 3.15 and the following libraries:
* [Django](https://www.djangoproject.com/)
* [holidays](https://pypi.org/project/holidays/)

Set up the project with `uv sync` from the project folder. Then run checks with `uv run pre-commit run --all-files` or `uv run pytest`.

The calendar views are based on this awesome [post](https://www.huiwenteo.com/normal/2018/07/24/django-calendar.html) from [www.huiwenteo.com](https://www.huiwenteo.com)

The dropdown is from this [post](https://web.archive.org/web/20190717091931/https://bootstrapious.com/p/bootstrap-multiselect-dropdown) from [https://bootstrapious.com](https://web.archive.org/web/20240806083243/https://bootstrapious.com/)

## Running the code

To run the application `uv run python manage.py runserver` from the `timesheet_project` folder (or `uv run python timesheet_project/manage.py runserver` from the project root). The default url to connect to it is http://127.0.0.1:8000/

## Results

The django application 

![Home](images/home.JPG)

In the home we have a list of already created Years and we can also **Add** or **Delete** a new Year. We can also use a **massive edit** feature

![Report](images/report.JPG)

In the Report section we can select the Years we want to consider and have a summary of the Day Type, Working Hours Type and Paychecks

![Year](images/year.JPG)

When selecting an Year we can see a detailed view of the year in which we can change the Day Type for a given day

![Month](images/month.JPG)

When selecting a Month we have a detailed calendar view in which we can change the composition of the Working Day

Results are better explained in this [blog post](https://medium.com/@simone-rigoni01/just-another-boring-timesheet-django-application-39c59e55a0ee)

## List of activities

In the [TODO.md](TODO.md) file you can find the list of tasks and ongoing activities.

## Licensing and Acknowledgements

Thank you

## Outro

I hope this repository was interesting and thank you for taking the time to check it out. On my Medium you can find a more in depth [story](https://medium.com/@simone-rigoni01/just-another-boring-timesheet-django-application-39c59e55a0ee). Let me know if you have any question and if you like the content that I create feel free to [buy me a coffee](https://www.buymeacoffee.com/simonerigoni).
