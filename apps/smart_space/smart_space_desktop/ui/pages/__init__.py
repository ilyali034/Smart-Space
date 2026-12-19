from smart_space_desktop.core.context import AppContext
from smart_space_desktop.ui.pages.placeholder import Availability as A
from smart_space_desktop.ui.pages.placeholder import PlaceholderPage
from smart_space_desktop.ui.pages.dashboard_page import DashboardPage
from smart_space_desktop.ui.pages.devices_page import DevicesPage
from smart_space_desktop.ui.pages.commands_page import CommandsPage
from smart_space_desktop.ui.pages.rooms_page import RoomsPage
from smart_space_desktop.ui.pages.activity_page import ActivityPage
from smart_space_desktop.ui.pages.safety_page import SafetyPage


def build_placeholder_pages(ctx: AppContext) -> dict[str, object]:
    """Build navigable pages; unsupported backend capabilities stay explicit stubs."""
    return {
        "dashboard": DashboardPage(ctx),
        "rooms": RoomsPage(ctx),
        "devices": DevicesPage(ctx),
        "commands": CommandsPage(ctx),
        "automations": PlaceholderPage(
            "Automations",
            "The automation module is missing from the backend.",
            "None",
            A.BACKEND_MISSING,
        ),
        "activity": ActivityPage(ctx),
        "safety": SafetyPage(ctx),
        "assistant": PlaceholderPage(
            "AI Assistant",
            "The assistant interface is disabled until a desktop API is exposed.",
            "None",
            A.COMING_SOON,
        ),
    }
