"""Author logo and GitHub profile link for the catalog homepage."""

import reflex as rx


def project_author() -> rx.Component:
    return rx.link(
        rx.vstack(
            rx.image(
                src="/jl-py-04-logo-navy.png",
                alt="",
                width=rx.breakpoints(initial="8rem", md="10rem"),
                max_width="100%",
                height=rx.breakpoints(initial="8rem", md="10rem"),
                object_fit="contain",
            ),
            rx.text(
                "jl-py-04",
                size="4",
                weight="bold",
                color=rx.color("gray", 12),
            ),
            rx.hstack(
                rx.text("GitHub profile", size="2"),
                rx.icon("arrow-up-right", size=16, aria_hidden=True),
                spacing="2",
                align="center",
                color=rx.color("gray", 11),
            ),
            spacing="3",
            align="center",
            width="100%",
        ),
        href="https://github.com/jl-py-04",
        is_external=True,
        rel="noopener noreferrer",
        aria_label="Open jl-py-04 on GitHub (opens in a new tab)",
        display="block",
        width="12rem",
        max_width="100%",
        flex_shrink="0",
        padding="1rem",
        underline="none",
        color="inherit",
        background=rx.color_mode_cond(light="#ffffff", dark="#181818"),
        border="1px solid #243f60",
        border_radius="1rem",
        _hover={
            "border_color": "#355578",
            "background_color": rx.color_mode_cond(light="#f7f8fa", dark="#1c1f24"),
        },
        _focus_visible={
            "outline": "2px solid #476f9c",
            "outline_offset": "4px",
        },
    )