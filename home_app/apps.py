from django.apps import AppConfig


class HomeConfig(AppConfig):
    name = "home_app"
    # Keep the old app label so templates folders and migration history do not change.
    label = "home"
