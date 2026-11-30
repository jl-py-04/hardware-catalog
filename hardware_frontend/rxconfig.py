"""Reflex application configuration and frontend plugins."""

import reflex as rx

config = rx.Config(
    app_name="hardware_frontend",
    backend_port=8001,
    plugins=[
        rx.plugins.SitemapPlugin(),
        rx.plugins.TailwindV4Plugin(),
        rx.plugins.RadixThemesPlugin(),
    ]
)