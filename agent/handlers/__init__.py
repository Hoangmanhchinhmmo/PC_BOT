from telegram.ext import Application

from . import (
    system, process, power, screen, media, files, shell,
    activity, network, notify, admin, policy, multi,
    inventory, scheduler,
)


def register_all(app: Application) -> None:
    for mod in (
        system, process, power, screen, media, files, shell,
        activity, network, notify, admin, policy, multi,
        inventory, scheduler,
    ):
        mod.register(app)
