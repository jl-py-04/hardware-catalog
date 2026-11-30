"""Reflex application setup and homepage."""

import reflex as rx

from .cpu_state import CPUState
from .cpu_page import cpu_page
from .gpu_state import GPUState
from .gpu_page import gpu_page
from .motherboard_state import MotherboardState
from .motherboard_page import motherboard_page
from .ram_state import RAMState
from .ram_page import ram_page
from .storage_state import StorageState
from .storage_page import storage_page
from .power_supply_state import PowerSupplyState
from .power_supply_page import power_supply_page
from .case_state import CaseState
from .case_page import case_page
from .cpu_cooler_state import CPUCoolerState
from .cpu_cooler_page import cpu_cooler_page
from .case_fan_state import CaseFanState
from .case_fan_page import case_fan_page
from .auth_state import AuthState
from .account_page import account_page
from .cpu_admin_state import CPUAdminState
from .cpu_admin_page import cpu_admin_page
from .gpu_admin_state import GPUAdminState
from .gpu_admin_page import gpu_admin_page
from .motherboard_admin_state import MotherboardAdminState
from .motherboard_admin_page import motherboard_admin_page
from .ram_admin_state import RAMAdminState
from .ram_admin_page import ram_admin_page
from .storage_admin_state import StorageAdminState
from .storage_admin_page import storage_admin_page
from .power_supply_admin_state import PowerSupplyAdminState
from .power_supply_admin_page import power_supply_admin_page
from .case_admin_state import CaseAdminState
from .case_admin_page import case_admin_page
from .cpu_cooler_admin_state import CPUCoolerAdminState
from .cpu_cooler_admin_page import cpu_cooler_admin_page
from .case_fan_admin_state import CaseFanAdminState
from .case_fan_admin_page import case_fan_admin_page
from .catalog_chat import catalog_chat
from .project_author import project_author


def category_card(title: str, description: str) -> rx.Component:
    return rx.card(
        rx.vstack(
            rx.hstack(
                rx.heading(title, size="5", as_="h3"),
                rx.center(
                    rx.icon("arrow-up-right", size=18, aria_hidden=True),
                    width="2.25rem",
                    height="2.25rem",
                    flex_shrink="0",
                    background="#142a46",
                    color="white",
                    border_radius="0.75rem",
                ),
                justify="between",
                align="center",
                width="100%",
            ),
            rx.text(
                description,
                size="3",
                color=rx.color("gray", 11),
                line_height="1.65",
            ),
            spacing="4",
            align="start",
            width="100%",
        ),
        size="3",
        width="100%",
        height="100%",
        min_height="10rem",
        background=rx.color_mode_cond(light="#ffffff", dark="#181818"),
        border="1px solid #243f60",
        border_radius="1rem",
        transition="border-color 160ms ease, background-color 160ms ease",
        _hover={
            "border_color": "#355578",
            "background_color": rx.color_mode_cond(light="#f7f8fa", dark="#1c1f24"),
        },
    )


def index() -> rx.Component:
    categories = [
        ("CPUs", "Processors for gaming, work, and everyday tasks.", "/cpus"),
        ("GPUs", "Graphics cards for gaming and creative workloads.", "/gpus"),
        ("Motherboards", "The foundation that connects your components.", "/motherboards"),
        ("RAM", "Memory for smooth multitasking.", "/ram"),
        ("Storage", "SSDs and hard drives for your files and applications.", "/storage"),
        ("Power Supplies", "Power supplies for your PC build.", "/power-supplies"),
        ("Cases", "Find a home for your hardware.", "/cases"),
        ("CPU Coolers", "Air and liquid cooling for your processor.", "/cpu-coolers"),
        ("Case Fans", "Fans to keep air moving through your case.", "/case-fans"),
    ]

    return rx.container(
        rx.color_mode.button(position="top-right"),
        catalog_chat(),
        rx.vstack(
            rx.box(
                rx.link(
                    rx.icon("user-round", size=18, aria_hidden=True),
                    rx.text("Account", size="2", weight="medium"),
                    href="/account",
                    display="inline-flex",
                    align_items="center",
                    gap="0.5rem",
                    padding="0.6rem 0.85rem",
                    color=rx.color("gray", 12),
                    underline="none",
                    border="1px solid #243f60",
                    border_radius="0.75rem",
                    _hover={
                        "background_color": rx.color("gray", 3),
                        "border_color": "#355578",
                    },
                    _focus_visible={
                        "outline": "2px solid #476f9c",
                        "outline_offset": "4px",
                    },
                ),
                min_height="4rem",
                padding_right="4rem",
                width="100%",
            ),
            rx.flex(
                rx.vstack(
                    rx.heading(
                        "Hardware Catalog",
                        size=rx.breakpoints(initial="7", sm="8", md="9"),
                        as_="h1",
                        letter_spacing="-0.035em",
                    ),
                    rx.text(
                        "Explore PC components and find the hardware for your next build.",
                        size=rx.breakpoints(initial="4", sm="5"),
                        color=rx.color("gray", 11),
                        line_height="1.7",
                        max_width="40rem",
                    ),
                    spacing="4",
                    align="start",
                    width="100%",
                    flex="1",
                    min_width="0",
                ),
                project_author(),
                direction=rx.breakpoints(initial="column", md="row"),
                align=rx.breakpoints(initial="start", md="center"),
                gap=rx.breakpoints(initial="6", md="8"),
                width="100%",
            ),
            rx.vstack(
                rx.heading("Explore categories", size="6", as_="h2"),
                rx.grid(
                    *(
                        rx.link(
                            category_card(title, description),
                            href=route,
                            display="block",
                            height="100%",
                            underline="none",
                            color="inherit",
                            border_radius="1rem",
                            _focus_visible={
                                "outline": "2px solid #476f9c",
                                "outline_offset": "4px",
                            },
                        )
                        for title, description, route in categories
                    ),
                    columns=rx.breakpoints(initial="1", sm="2", lg="3"),
                    spacing="4",
                    width="100%",
                ),
                spacing="4",
                align="start",
                width="100%",
            ),
            spacing=rx.breakpoints(initial="6", md="7"),
            align="start",
            width="100%",
        ),
        size="4",
        padding_top="2rem",
        padding_bottom="4rem",
    )


app = rx.App(
    head_components=[
        rx.el.link(
            rel="icon",
            type="image/x-icon",
            href="/favicon.ico?v=jl-20261107",
        ),
    ],
)
app.add_page(index, route="/", title="Hardware Catalog")
app.add_page(
    cpu_page,
    route="/cpus",
    title="CPUs | Hardware Catalog",
    on_load=CPUState.load_cpus,
)
app.add_page(
    gpu_page,
    route="/gpus",
    title="GPUs | Hardware Catalog",
    on_load=GPUState.load_gpus,
)


app.add_page(
    motherboard_page,
    route="/motherboards",
    title="Motherboards | Hardware Catalog",
    on_load=MotherboardState.load_motherboards,
)


app.add_page(
    ram_page,
    route="/ram",
    title="RAM | Hardware Catalog",
    on_load=RAMState.load_ram,
)


app.add_page(
    storage_page,
    route="/storage",
    title="Storage | Hardware Catalog",
    on_load=StorageState.load_storage,
)


app.add_page(
    power_supply_page,
    route="/power-supplies",
    title="Power Supplies | Hardware Catalog",
    on_load=PowerSupplyState.load_power_supplies,
)


app.add_page(
    case_page,
    route="/cases",
    title="Cases | Hardware Catalog",
    on_load=CaseState.load_cases,
)


app.add_page(
    cpu_cooler_page,
    route="/cpu-coolers",
    title="CPU Coolers | Hardware Catalog",
    on_load=CPUCoolerState.load_cpu_coolers,
)


app.add_page(
    case_fan_page,
    route="/case-fans",
    title="Case Fans | Hardware Catalog",
    on_load=CaseFanState.load_case_fans,
)


app.add_page(
    account_page,
    route="/account",
    title="Account | Hardware Catalog",
    on_load=AuthState.refresh_user,
)


app.add_page(
    cpu_admin_page,
    route="/admin/cpus",
    title="Manage CPUs | Hardware Catalog",
    on_load=[AuthState.refresh_user, CPUAdminState.new_item],
)


app.add_page(
    gpu_admin_page,
    route="/admin/gpus",
    title="Manage GPUs | Hardware Catalog",
    on_load=[AuthState.refresh_user, GPUAdminState.new_item],
)


app.add_page(
    motherboard_admin_page,
    route="/admin/motherboards",
    title="Manage Motherboards | Hardware Catalog",
    on_load=[AuthState.refresh_user, MotherboardAdminState.new_item],
)


app.add_page(
    ram_admin_page,
    route="/admin/ram",
    title="Manage RAM | Hardware Catalog",
    on_load=[AuthState.refresh_user, RAMAdminState.new_item],
)


app.add_page(
    storage_admin_page,
    route="/admin/storage",
    title="Manage Storage | Hardware Catalog",
    on_load=[AuthState.refresh_user, StorageAdminState.new_item],
)


app.add_page(
    power_supply_admin_page,
    route="/admin/power-supplies",
    title="Manage Power Supplies | Hardware Catalog",
    on_load=[AuthState.refresh_user, PowerSupplyAdminState.new_item],
)


app.add_page(
    case_admin_page,
    route="/admin/cases",
    title="Manage Cases | Hardware Catalog",
    on_load=[AuthState.refresh_user, CaseAdminState.new_item],
)


app.add_page(
    cpu_cooler_admin_page,
    route="/admin/cpu-coolers",
    title="Manage CPU Coolers | Hardware Catalog",
    on_load=[AuthState.refresh_user, CPUCoolerAdminState.new_item],
)


app.add_page(
    case_fan_admin_page,
    route="/admin/case-fans",
    title="Manage Case Fans | Hardware Catalog",
    on_load=[AuthState.refresh_user, CaseFanAdminState.new_item],
)