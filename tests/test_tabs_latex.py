"""Regression tests for the non-heading representation of LaTeX tabs."""

import pytest

SOURCE = """\
Tabs regression
===============

Commands
--------

.. rubric:: Ordinary rubric

.. _before-tabs:

.. tab-set::

   .. tab-item:: Install *fast*
      :name: install-tab

      .. code-block:: python

         print("Fast path")

   .. _settings-tab:

   .. tab-item:: Configure A_B & C

      Configure the runtime. See install-tab_.

      .. tab-set::

         .. tab-item:: Nested choice

            Nested content

See before-tabs_.

.. tab-set-code::

   .. code-block:: python

      x = 1

   .. code-block:: javascript

      const x = 1;
"""


def test_latex_renders_tab_labels_as_terms(sphinx_builder) -> None:
    builder = sphinx_builder(
        buildername="latex",
        conf_kwargs={
            "extensions": ["sphinx_design"],
            "project": "Tabs Regression",
            "latex_documents": [("index", "tabs-regression.tex", "Tabs", "", "manual")],
        },
    )
    builder.src_path.joinpath("index.rst").write_text(SOURCE, encoding="utf8")
    builder.build()
    latex = builder.out_path.joinpath("tabs-regression.tex").read_text(encoding="utf8")

    assert latex.count(r"\begin{description}") == 3
    assert r"\sphinxlineitem{Install \sphinxstyleemphasis{fast}" in latex
    assert r"\sphinxlineitem{Configure A\_B \& C" in latex
    assert r"\sphinxlineitem{Nested choice}" in latex
    assert r"\sphinxlineitem{PYTHON}" in latex
    assert r"\sphinxlineitem{JAVASCRIPT}" in latex
    assert r"\label{\detokenize{index:install-tab}}" in latex
    assert r"\label{\detokenize{index:before-tabs}}" in latex
    assert r"\label{\detokenize{index:settings-tab}}" in latex
    assert "Fast path" in latex
    assert "Nested content" in latex
    assert latex.count(r"\subsubsection*") == 1
    assert r"\subsubsection*{Ordinary rubric}" in latex


@pytest.mark.parametrize("buildername", ["html", "text"])
def test_other_builders_keep_existing_tabs(sphinx_builder, buildername: str) -> None:
    builder = sphinx_builder(
        buildername=buildername, conf_kwargs={"extensions": ["sphinx_design"]}
    )
    builder.src_path.joinpath("index.rst").write_text(SOURCE, encoding="utf8")
    builder.build()
    suffix = "html" if buildername == "html" else "txt"
    output = builder.out_path.joinpath(f"index.{suffix}").read_text(encoding="utf8")

    if buildername == "html":
        assert "<label " in output and 'class="sd-tab-label"' in output
        assert "<input " in output
        assert "<em>fast</em>" in output
        assert "<dl>" not in output
    else:
        assert "-[ Install *fast* ]-" in output
        assert "-[ Nested choice ]-" in output
