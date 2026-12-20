"""Grid items remain separate in LaTeX, including image-only cells (#179)."""

from collections.abc import Callable

from .conftest import SphinxBuilder


def test_grid_images(sphinx_builder: Callable[..., SphinxBuilder]) -> None:
    builder: SphinxBuilder = sphinx_builder(
        buildername="latex", conf_kwargs={"extensions": ["sphinx_design"]}
    )
    builder.src_path.joinpath("index.rst").write_text(
        """\
Grid gallery
============

.. grid:: 2

    .. grid-item-card:: *North*
        :img-top: north.png

    .. grid-item::

        .. image:: south.png
""",
        encoding="utf8",
    )
    for name in ("north.png", "south.png"):
        builder.src_path.joinpath(name).touch()
    builder.build()
    tex = next(builder.out_path.glob("*.tex")).read_text(encoding="utf8")
    first, second = tex.split(r"\par\addvspace{\medskipamount}")
    assert "north" in first and "North" in first
    assert "south" in second
