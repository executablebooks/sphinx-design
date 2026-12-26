"""Test the documented snippets run correctly, and are the same for both RST and MyST."""

from collections.abc import Callable
from pathlib import Path

from docutils import nodes
import pytest

from .conftest import SphinxBuilder

try:
    import myst_parser  # noqa: F401

    MYST_INSTALLED = True
except ImportError:
    MYST_INSTALLED = False

SNIPPETS_PATH = Path(__file__).parent.parent / "docs" / "snippets"
SNIPPETS_GLOB_RST = list((SNIPPETS_PATH / "rst").glob("[!_]*"))
SNIPPETS_GLOB_MYST = list((SNIPPETS_PATH / "myst").glob("[!_]*"))
EXPECTED_PATH = Path(__file__).parent / "test_snippets"
I18N_GLOB_MYST = [
    p
    for p in SNIPPETS_GLOB_MYST
    if (EXPECTED_PATH / f"snippet_i18n_{p.stem}.pot").exists()
]


def sort_ids(doctree: nodes.document) -> nodes.document:
    """Sort the ``ids`` of every element, in place.

    The order of an element's ids is a parser detail, not sphinx-design output:
    for a section with an explicit target, docutils lists the title slug first,
    while MyST-Parser's heading-anchor rework (executablebooks/MyST-Parser#1158)
    lists the explicit target first. Sorting keeps the RST and MyST snippets
    comparing against the same fixture, and still checks the full set of ids.
    """
    for node in doctree.findall(nodes.Element):
        if len(node["ids"]) > 1:
            node["ids"] = sorted(node["ids"])
    return doctree


def write_assets(src_path: Path):
    """Write additional assets to the src directory."""
    src_path.joinpath("snippet.py").write_text("a = 1")
    src_path.joinpath("images").mkdir()
    src_path.joinpath("images", "tiles.svg").touch()
    src_path.joinpath("images", "ebp-logo.png").touch()
    src_path.joinpath("images", "particle_background.jpg").touch()


@pytest.mark.parametrize(
    "path",
    SNIPPETS_GLOB_RST,
    ids=[path.name[: -len(path.suffix)] for path in SNIPPETS_GLOB_RST],
)
def test_snippets_rst(
    sphinx_builder: Callable[..., SphinxBuilder],
    path: Path,
    file_regression,
    normalize_doctree_xml,
):
    """Test snippets written in RestructuredText (before post-transforms)."""
    builder = sphinx_builder(conf_kwargs={"extensions": ["sphinx_design"]})
    content = "Heading\n-------" + "\n\n" + path.read_text(encoding="utf8")
    builder.src_path.joinpath("index.rst").write_text(content, encoding="utf8")
    write_assets(builder.src_path)
    builder.build()
    doctree = sort_ids(builder.get_doctree("index", post_transforms=False))
    doctree.attributes.pop("translation_progress", None)  # added in sphinx 7.1
    file_regression.check(
        normalize_doctree_xml(doctree.pformat()),
        basename=f"snippet_pre_{path.name[: -len(path.suffix)]}",
        extension=".xml",
        encoding="utf8",
    )


@pytest.mark.parametrize(
    "path",
    SNIPPETS_GLOB_MYST,
    ids=[path.name[: -len(path.suffix)] for path in SNIPPETS_GLOB_MYST],
)
@pytest.mark.skipif(not MYST_INSTALLED, reason="myst-parser not installed")
def test_snippets_myst(
    sphinx_builder: Callable[..., SphinxBuilder],
    path: Path,
    file_regression,
    normalize_doctree_xml,
):
    """Test snippets written in MyST Markdown (before post-transforms)."""
    builder = sphinx_builder()
    content = "# Heading" + "\n\n\n" + path.read_text(encoding="utf8")
    builder.src_path.joinpath("index.md").write_text(content, encoding="utf8")
    write_assets(builder.src_path)
    builder.build()
    doctree = sort_ids(builder.get_doctree("index", post_transforms=False))
    doctree.attributes.pop("translation_progress", None)  # added in sphinx 7.1
    file_regression.check(
        normalize_doctree_xml(doctree.pformat()),
        basename=f"snippet_pre_{path.name[: -len(path.suffix)]}",
        extension=".xml",
        encoding="utf8",
    )


@pytest.mark.parametrize(
    "path",
    SNIPPETS_GLOB_RST,
    ids=[path.name[: -len(path.suffix)] for path in SNIPPETS_GLOB_RST],
)
def test_snippets_rst_post(
    sphinx_builder: Callable[..., SphinxBuilder],
    path: Path,
    file_regression,
    normalize_doctree_xml,
):
    """Test snippets written in RestructuredText (after HTML post-transforms)."""
    builder = sphinx_builder(conf_kwargs={"extensions": ["sphinx_design"]})
    content = "Heading\n-------" + "\n\n" + path.read_text(encoding="utf8")
    builder.src_path.joinpath("index.rst").write_text(content, encoding="utf8")
    write_assets(builder.src_path)
    builder.build()
    doctree = sort_ids(builder.get_doctree("index", post_transforms=True))
    doctree.attributes.pop("translation_progress", None)  # added in sphinx 7.1
    file_regression.check(
        normalize_doctree_xml(doctree.pformat()),
        basename=f"snippet_post_{path.name[: -len(path.suffix)]}",
        extension=".xml",
        encoding="utf8",
    )


@pytest.mark.parametrize(
    "path",
    SNIPPETS_GLOB_MYST,
    ids=[path.name[: -len(path.suffix)] for path in SNIPPETS_GLOB_MYST],
)
@pytest.mark.skipif(not MYST_INSTALLED, reason="myst-parser not installed")
def test_snippets_myst_post(
    sphinx_builder: Callable[..., SphinxBuilder],
    path: Path,
    file_regression,
    normalize_doctree_xml,
):
    """Test snippets written in MyST Markdown (after HTML post-transforms)."""
    builder = sphinx_builder()
    content = "# Heading" + "\n\n\n" + path.read_text(encoding="utf8")
    builder.src_path.joinpath("index.md").write_text(content, encoding="utf8")
    write_assets(builder.src_path)
    builder.build()
    doctree = sort_ids(builder.get_doctree("index", post_transforms=True))
    doctree.attributes.pop("translation_progress", None)  # added in sphinx 7.1
    file_regression.check(
        normalize_doctree_xml(doctree.pformat()),
        basename=f"snippet_post_{path.name[: -len(path.suffix)]}",
        extension=".xml",
        encoding="utf8",
    )


def test_sd_hide_title_rst(
    sphinx_builder: Callable[..., SphinxBuilder], file_regression
):
    """Test that the root title is hidden."""
    builder = sphinx_builder(conf_kwargs={"extensions": ["sphinx_design"]})
    content = ":sd_hide_title:\n\nHeading\n-------\n\ncontent"
    builder.src_path.joinpath("index.rst").write_text(content, encoding="utf8")
    builder.build()
    doctree = builder.get_doctree("index", post_transforms=False)
    doctree.attributes.pop("translation_progress", None)  # added in sphinx 7.1
    file_regression.check(
        doctree.pformat(),
        basename="sd_hide_title",
        extension=".xml",
        encoding="utf8",
    )


@pytest.mark.skipif(not MYST_INSTALLED, reason="myst-parser not installed")
def test_sd_hide_title_myst(
    sphinx_builder: Callable[..., SphinxBuilder], file_regression
):
    """Test that the root title is hidden."""
    builder = sphinx_builder()
    content = "---\nsd_hide_title: true\n---\n\n# Heading\n\ncontent"
    builder.src_path.joinpath("index.md").write_text(content, encoding="utf8")
    builder.build()
    doctree = builder.get_doctree("index", post_transforms=False)
    doctree.attributes.pop("translation_progress", None)  # added in sphinx 7.1
    file_regression.check(
        doctree.pformat(),
        basename="sd_hide_title",
        extension=".xml",
        encoding="utf8",
    )


@pytest.mark.skipif(not MYST_INSTALLED, reason="myst-parser not installed")
def test_sd_custom_directives(
    sphinx_builder: Callable[..., SphinxBuilder], file_regression, normalize_doctree_xml
):
    """Test that the defaults are used."""
    builder = sphinx_builder(
        conf_kwargs={
            "extensions": ["myst_parser", "sphinx_design"],
            "sd_custom_directives": {
                "dropdown-syntax": {
                    "inherit": "dropdown",
                    "argument": "Syntax",
                    "options": {
                        "color": "primary",
                        "icon": "code",
                    },
                }
            },
        }
    )
    content = "# Heading\n\n```{dropdown-syntax}\ncontent\n```"
    builder.src_path.joinpath("index.md").write_text(content, encoding="utf8")
    builder.build()
    doctree = builder.get_doctree("index", post_transforms=False)
    doctree.attributes.pop("translation_progress", None)  # added in sphinx 7.1
    file_regression.check(
        normalize_doctree_xml(doctree.pformat()),
        basename="sd_custom_directives",
        extension=".xml",
        encoding="utf8",
    )


@pytest.mark.parametrize("sphinx_builder", ["gettext"], indirect=True)
@pytest.mark.parametrize(
    "path",
    I18N_GLOB_MYST,
    ids=[path.stem for path in I18N_GLOB_MYST],
)
@pytest.mark.skipif(not MYST_INSTALLED, reason="myst-parser not installed")
def test_i18n_myst(
    sphinx_builder: Callable[..., SphinxBuilder],
    path: Path,
    normalize_doctree_xml,
    file_regression,
):
    builder = sphinx_builder()
    content = path.read_text(encoding="utf8")
    builder.src_path.joinpath("index.md").write_text(content, encoding="utf8")
    write_assets(builder.src_path)
    builder.build()

    # strip metadata (that includes a constantly-varying timestamp)
    out_path = builder.out_path / "index.pot"
    out = out_path.read_text()
    out = out[out.find("#: ../../index") :]

    file_regression.check(
        out,
        basename=f"snippet_i18n_{path.stem}",
        extension=".pot",
        encoding="utf8",
    )
