"""Tests for LaTeX rendering of ``dropdown`` directives (see #107).

In LaTeX builds, :class:`~sphinx_design.dropdown.DropdownLatexTransform`
replaces each dropdown container with a ``nodes.admonition`` so its title
renders as a boxed admonition header instead of a ``\\subsubsection*`` heading.
"""

from __future__ import annotations

from docutils import nodes
import pytest

from sphinx_design.dropdown import dropdown_main

try:
    import myst_parser  # noqa: F401

    MYST_INSTALLED = True
except ImportError:
    MYST_INSTALLED = False

MYST_PARAM = pytest.param(
    "myst",
    marks=pytest.mark.skipif(not MYST_INSTALLED, reason="myst-parser not installed"),
)


def _latex_tex(builder) -> str:
    """Return the built ``.tex`` output."""
    return next(builder.out_path.glob("*.tex")).read_text(encoding="utf8")


def _build_doc(sphinx_builder, fmt: str, rst_src: str, myst_src: str, buildername: str):
    """Build either an rST or MyST document with the requested Sphinx builder."""
    if fmt == "rst":
        builder = sphinx_builder(
            buildername=buildername,
            conf_kwargs={"extensions": ["sphinx_design"]},
        )
        builder.src_path.joinpath("index.rst").write_text(rst_src, encoding="utf8")
    else:
        builder = sphinx_builder(buildername=buildername)
        builder.src_path.joinpath("index.md").write_text(myst_src, encoding="utf8")
    builder.build()
    return builder


TITLED_RST = """\
Test Doc
========

.. dropdown:: Dropdown *Title*
   :icon: quote
   :color: primary
   :open:

   Dropdown body.
"""

TITLED_MYST = """\
# Test Doc

:::{dropdown} Dropdown *Title*
:icon: quote
:color: primary
:open:

Dropdown body.
:::
"""


@pytest.mark.parametrize("fmt", ["rst", MYST_PARAM])
def test_dropdown_latex_renders_admonition(fmt, sphinx_builder):
    """A titled dropdown renders as a ``sphinxadmonition`` box, not ``\\subsubsection*``."""
    builder = _build_doc(sphinx_builder, fmt, TITLED_RST, TITLED_MYST, "latex")

    doctree = builder.get_doctree("index", post_transforms=True)
    admonitions = list(doctree.findall(nodes.admonition))
    assert len(admonitions) == 1
    assert "sd-dropdown" in admonitions[0]["classes"]
    assert isinstance(admonitions[0][0], nodes.title)
    assert list(doctree.findall(nodes.rubric)) == []

    tex = _latex_tex(builder)
    assert r"\subsubsection*" not in tex
    assert (
        r"\begin{sphinxadmonition}{note}{Dropdown \sphinxstyleemphasis{Title}}" in tex
    )
    assert "Dropdown body." in tex
    assert r"\end{sphinxadmonition}" in tex


def test_dropdown_latex_untitled(sphinx_builder):
    """An untitled dropdown renders as an admonition with an empty title argument."""
    builder = sphinx_builder(
        buildername="latex",
        conf_kwargs={"extensions": ["sphinx_design"]},
    )
    builder.src_path.joinpath("index.rst").write_text(
        """\
Test Doc
========

.. dropdown::

   Untitled body.
""",
        encoding="utf8",
    )
    builder.build()

    doctree = builder.get_doctree("index", post_transforms=True)
    admonitions = list(doctree.findall(nodes.admonition))
    assert len(admonitions) == 1
    assert isinstance(admonitions[0][0], nodes.title)
    assert admonitions[0][0].astext() == ""

    tex = _latex_tex(builder)
    assert r"\subsubsection*" not in tex
    assert r"\begin{sphinxadmonition}{note}{}" in tex
    assert "Untitled body." in tex
    assert r"\end{sphinxadmonition}" in tex


TARGETS_RST = """\
Test Doc
========

Refs: :ref:`named-dd`, :ref:`Untitled link <untitled-dd>`, :ref:`Explicit link <explicit-dd>`.

.. dropdown:: Named Dropdown
   :name: named-dd

   Named body.

.. dropdown::
   :name: untitled-dd

   Untitled body.

.. _explicit-dd:

.. dropdown:: Explicit Target Dropdown

   Explicit body.
"""

TARGETS_MYST = """\
# Test Doc

Refs: {ref}`named-dd`, {ref}`Untitled link <untitled-dd>`, {ref}`Explicit link <explicit-dd>`.

:::{dropdown} Named Dropdown
:name: named-dd

Named body.
:::

:::{dropdown}
:name: untitled-dd

Untitled body.
:::

(explicit-dd)=
:::{dropdown} Explicit Target Dropdown

Explicit body.
:::
"""


@pytest.mark.parametrize("fmt", ["rst", MYST_PARAM])
def test_dropdown_latex_targets_and_refs(fmt, sphinx_builder):
    """Named and explicitly targeted dropdowns emit unique LaTeX labels."""
    builder = _build_doc(sphinx_builder, fmt, TARGETS_RST, TARGETS_MYST, "latex")
    tex = _latex_tex(builder)

    assert r"\subsubsection*" not in tex
    for label in ("named-dd", "untitled-dd", "explicit-dd"):
        marker = rf"\label{{\detokenize{{index:{label}}}}}"
        assert tex.count(marker) == 1, f"expected single label {marker} in:\n{tex}"


def test_dropdown_latex_nested_and_accordion(sphinx_builder):
    """Nested dropdowns and accordion children all convert to admonitions."""
    builder = sphinx_builder(
        buildername="latex",
        conf_kwargs={"extensions": ["sphinx_design"]},
    )
    builder.src_path.joinpath("index.rst").write_text(
        """\
Test Doc
========

.. dropdown:: Outer dropdown

   .. dropdown:: Inner dropdown

      Nested content.

.. admonition:: Surrounding admonition

   .. dropdown:: Inside admonition

      Admonition dropdown content.

.. accordion::

   .. dropdown:: First item

      First body.

   .. dropdown:: Second item

      Second body.
""",
        encoding="utf8",
    )
    builder.build()

    tex = _latex_tex(builder)
    assert r"\subsubsection*" not in tex
    assert tex.count(r"\begin{sphinxadmonition}{note}{") == 6
    assert tex.count(r"\end{sphinxadmonition}") == 6
    for title in (
        "Outer dropdown",
        "Inner dropdown",
        "Surrounding admonition",
        "Inside admonition",
        "First item",
        "Second item",
    ):
        assert rf"\begin{{sphinxadmonition}}{{note}}{{{title}}}" in tex


def test_dropdown_latex_preserves_standalone_rubric_and_other_builders(sphinx_builder):
    """Standalone rubrics and non-LaTeX builders remain unchanged."""
    src = """\
Test Doc
========

.. rubric:: Standalone Rubric

.. dropdown:: Dropdown Title

   Dropdown body.
"""
    latex_builder = sphinx_builder(
        buildername="latex",
        conf_kwargs={"extensions": ["sphinx_design"]},
    )
    latex_builder.src_path.joinpath("index.rst").write_text(src, encoding="utf8")
    latex_builder.build()
    tex = _latex_tex(latex_builder)
    assert r"\subsubsection*{Standalone Rubric}" in tex
    assert r"\subsubsection*{Dropdown Title}" not in tex
    assert r"\begin{sphinxadmonition}{note}{Dropdown Title}" in tex


def test_dropdown_html_unaffected(sphinx_builder):
    """The LaTeX transform does not run for HTML builds."""
    src = """\
Test Doc
========

.. dropdown:: Dropdown Title

   Dropdown body.
"""
    html_builder = sphinx_builder(
        buildername="html",
        conf_kwargs={"extensions": ["sphinx_design"]},
    )
    html_builder.src_path.joinpath("index.rst").write_text(src, encoding="utf8")
    html_builder.build()
    html_doctree = html_builder.get_doctree("index", post_transforms=True)
    assert len(list(html_doctree.findall(dropdown_main))) == 1
    assert list(html_doctree.findall(nodes.admonition)) == []

    html = (html_builder.out_path / "index.html").read_text(encoding="utf8")
    assert "<details" in html
    assert "<summary" in html


def test_dropdown_text_unaffected(sphinx_builder):
    """The LaTeX transform does not run for text builds."""
    src = """\
Test Doc
========

.. dropdown:: Dropdown Title

   Dropdown body.
"""
    text_builder = sphinx_builder(
        buildername="text",
        conf_kwargs={"extensions": ["sphinx_design"]},
    )
    text_builder.src_path.joinpath("index.rst").write_text(src, encoding="utf8")
    text_builder.build()
    text_doctree = text_builder.get_doctree("index", post_transforms=True)
    assert list(text_doctree.findall(nodes.admonition)) == []
    assert len(list(text_doctree.findall(nodes.rubric))) == 1

    text = (text_builder.out_path / "index.txt").read_text(encoding="utf8")
    assert "Dropdown Title" in text
    assert "Dropdown body." in text
