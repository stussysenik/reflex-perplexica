import reflex as rx

config = rx.Config(
    app_name="reflex_perplexica",
    backend_port=8001,  # 8000 belongs to SurrealDB (compose port map)
    plugins=[
        rx.plugins.SitemapPlugin(),
        rx.plugins.TailwindV4Plugin(),
    ],
)
