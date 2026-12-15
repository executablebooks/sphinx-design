from pathlib import Path

import pytest
import tinycss2

from sphinx_design.shared import is_component

COMPILED_CSS = (
    Path(__file__).parent.parent / "sphinx_design" / "static" / "sphinx-design.min.css"
)


@pytest.mark.parametrize(
    ("directive", "body"),
    [
        ("tab-set", "   .. tab-item:: Example\n\n      Tab content\n"),
        ("tab-set-code", "   .. code-block:: python\n\n      answer = 42\n"),
    ],
)
@pytest.mark.parametrize("print_all", [False, True])
def test_print_all_tab_set_class(sphinx_builder, directive, body, print_all):
    builder = sphinx_builder(conf_kwargs={"extensions": ["sphinx_design"]})
    option = "   :print-all:\n" if print_all else ""
    builder.src_path.joinpath("index.rst").write_text(
        f"Tabs\n====\n\n.. {directive}::\n{option}\n{body}", encoding="utf8"
    )
    builder.build()

    doctree = builder.get_doctree("index", post_transforms=True)
    tab_set = next(doctree.findall(lambda node: is_component(node, "tab-set")))
    assert ("sd-tab-set-print-all" in tab_set["classes"]) == print_all


def test_print_all_style_is_scoped_to_print_media():
    rules = tinycss2.parse_stylesheet(
        COMPILED_CSS.read_text(encoding="utf8"), skip_whitespace=True
    )
    selector = ".sd-tab-set-print-all>.sd-tab-content"
    assert not any(
        rule.type == "qualified-rule" and selector in tinycss2.serialize(rule.prelude)
        for rule in rules
    )
    print_rules = [
        child
        for rule in rules
        if rule.type == "at-rule"
        and rule.at_keyword == "media"
        and tinycss2.serialize(rule.prelude).strip() == "print"
        for child in tinycss2.parse_rule_list(rule.content, skip_whitespace=True)
        if child.type == "qualified-rule"
        and tinycss2.serialize(child.prelude).strip() == selector
    ]
    assert len(print_rules) == 1
    properties = {
        declaration.name: tinycss2.serialize(declaration.value).strip()
        for declaration in tinycss2.parse_declaration_list(
            print_rules[0].content, skip_whitespace=True
        )
        if declaration.type == "declaration"
    }
    assert properties["display"] == "block"
