import reflex as rx
from reflex_base.plugins import tailwind_v4


def _compile_root_style_with_source(include_radix_themes: bool = True):
    """Tailwind v4.3 never scans `.web/app` (the tree is gitignored and the
    legacy `@config` content globs don't override that), so zero utilities get
    generated. An explicit `@source` bypasses gitignore-based detection."""
    path, content = tailwind_v4.compile_root_style(include_radix_themes)
    return path, content + '@source "../app";\n'


class TailwindV4SourcedPlugin(rx.plugins.TailwindV4Plugin):
    def pre_compile(self, **context):
        super().pre_compile(**context)
        # Re-register the root-style save with the @source-augmented compiler
        # (last write wins for the same output path).
        context["add_save_task"](_compile_root_style_with_source, True)


config = rx.Config(
    app_name="reflex_perplexica",
    backend_port=8001,  # 8000 belongs to SurrealDB (compose port map)
    api_url="http://127.0.0.1:8001",
    plugins=[
        rx.plugins.SitemapPlugin(),
        TailwindV4SourcedPlugin(),
    ],
)
