from django.apps import AppConfig


class HelloWorldConfig(AppConfig):
    name = "hello_world_app"
    # Keep the old app label so templates folders and migration history do not change.
    label = "hello_world"
