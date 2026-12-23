from typing import Any

from docutils import nodes
from docutils.parsers.rst import directives
from sphinx.application import Sphinx
from sphinx.transforms.post_transforms import SphinxPostTransform
from sphinx.util.logging import getLogger

from .shared import (
    WARNING_TYPE,
    SdDirective,
    create_component,
    is_component,
    is_ignorable_child,
    make_choice,
)

LOGGER = getLogger(__name__)

ORIENTATIONS = ("horizontal", "vertical")
"""Layouts a tab set can be rendered in, the first one being the default."""


def orientation_classes(orientation: str | None) -> list[str]:
    """Return the modifier classes carrying a tab set's orientation.

    :param orientation: One of :data:`ORIENTATIONS`, or ``None`` for the default.
    :return: The classes to append to the tab set's own.
    """
    if orientation == "vertical":
        return ["sd-tab-set-vertical"]
    return []


def setup_tabs(app: Sphinx) -> None:
    app.add_directive("tab-set", TabSetDirective)
    app.add_directive("tab-item", TabItemDirective)
    app.add_directive("tab-set-code", TabSetCodeDirective)
    app.add_post_transform(TabSetHtmlTransform)
    app.add_post_transform(TabSetLatexTransform)
    app.add_node(sd_tab_input, html=(visit_tab_input, depart_tab_input))
    app.add_node(sd_tab_label, html=(visit_tab_label, depart_tab_label))


class TabSetDirective(SdDirective):
    """A container for a set of tab items."""

    has_content = True
    option_spec = {
        "orientation": make_choice(ORIENTATIONS),
        "sync-group": directives.unchanged_required,
        "class": directives.class_option,
    }

    def run_with_defaults(self) -> list[nodes.Node]:
        self.assert_has_content()
        tab_set = create_component(
            "tab-set",
            classes=[
                "sd-tab-set",
                *orientation_classes(self.options.get("orientation")),
                *self.options.get("class", []),
            ],
        )
        self.set_source_info(tab_set)
        self.state.nested_parse(self.content, self.content_offset, tab_set)
        valid_children = []
        for item in tab_set.children:
            if is_ignorable_child(item):
                # comments and system messages can be safely dropped,
                # but hyperlink targets must be kept,
                # so that references to them still resolve
                if isinstance(item, nodes.target):
                    valid_children.append(item)
                continue
            if not is_component(item, "tab-item"):
                LOGGER.warning(
                    f"All children of a 'tab-set' "
                    f"should be 'tab-item' [{WARNING_TYPE}.tab]",
                    location=item,
                    type=WARNING_TYPE,
                    subtype="tab",
                )
                continue  # Skip invalid children instead of breaking
            if "sync_id" in item.children[0]:
                item.children[0]["sync_group"] = self.options.get("sync-group", "tab")
            valid_children.append(item)

        tab_set.children = valid_children
        return [tab_set]


class TabItemDirective(SdDirective):
    """A single tab item in a tab set.

    Note: This directive generates a single container,
    for the label and content::

        <container design_component="tab-item" has_title=True>
            <rubric>
                ...title nodes
            <container design_component="tab-content">
                ...content nodes

    This allows for a default rendering in non-HTML outputs.

    The ``TabHtmlTransform`` then transforms this container
    into the HTML specific structure.
    """

    required_arguments = 1  # the tab label is the first argument
    final_argument_whitespace = True
    has_content = True
    option_spec = {
        "selected": directives.flag,
        "sync": directives.unchanged_required,
        "name": directives.unchanged,
        "class-container": directives.class_option,
        "class-label": directives.class_option,
        "class-content": directives.class_option,
    }

    def run_with_defaults(self) -> list[nodes.Node]:
        self.assert_has_content()
        if not is_component(self.state_machine.node, "tab-set"):
            LOGGER.warning(
                f"The parent of a 'tab-item' should be a 'tab-set' [{WARNING_TYPE}.tab]",
                location=(self.env.docname, self.lineno),
                type=WARNING_TYPE,
                subtype="tab",
            )
        tab_item = create_component(
            "tab-item",
            classes=["sd-tab-item", *self.options.get("class-container", [])],
            selected=("selected" in self.options),
        )

        # add tab label
        textnodes, _ = self.state.inline_text(self.arguments[0], self.lineno)
        tab_label = nodes.rubric(
            self.arguments[0],
            "",
            *textnodes,
            classes=["sd-tab-label", *self.options.get("class-label", [])],
        )
        if "sync" in self.options:
            tab_label["sync_id"] = self.options["sync"]
        self.add_name(tab_label)
        tab_item += tab_label

        # add tab content
        tab_content = create_component(
            "tab-content",
            classes=["sd-tab-content", *self.options.get("class-content", [])],
        )
        self.state.nested_parse(self.content, self.content_offset, tab_content)
        tab_item += tab_content

        return [tab_item]


class TabSetCodeDirective(SdDirective):
    """A container for a set of tab items, generated from code blocks."""

    has_content = True
    option_spec = {
        "no-sync": directives.flag,
        "orientation": make_choice(ORIENTATIONS),
        "sync-group": directives.unchanged_required,
        "class-set": directives.class_option,
        "class-item": directives.class_option,
    }

    def run_with_defaults(self) -> list[nodes.Node]:
        self.assert_has_content()
        tab_set = create_component(
            "tab-set",
            classes=[
                "sd-tab-set",
                *orientation_classes(self.options.get("orientation")),
                *self.options.get("class-set", []),
            ],
        )
        self.set_source_info(tab_set)
        self.state.nested_parse(self.content, self.content_offset, tab_set)
        new_children = []
        for item in tab_set.children:
            if is_ignorable_child(item):
                # comments and system messages can be safely dropped,
                # but hyperlink targets must be kept,
                # so that references to them still resolve
                if isinstance(item, nodes.target):
                    new_children.append(item)
                continue
            if not isinstance(item, nodes.literal_block):
                LOGGER.warning(
                    f"All children of a 'tab-code-set' "
                    f"should be a 'literal_block' [{WARNING_TYPE}.tab_code]",
                    location=tab_set,
                    type=WARNING_TYPE,
                    subtype="tab_code",
                )
                continue
            language = item.get("language", "unknown")
            tab_label = nodes.rubric(
                language.upper(),
                nodes.Text(language.upper()),
                classes=["sd-tab-label", *self.options.get("class-label", [])],
            )
            if "no-sync" not in self.options:
                tab_label["sync_group"] = self.options.get("sync-group", "code")
                tab_label["sync_id"] = language
            tab_content = create_component(
                "tab-content",
                children=[item],
                classes=["sd-tab-content", *self.options.get("class-content", [])],
            )
            tab_item = create_component(
                "tab-item",
                children=[tab_label, tab_content],
                classes=["sd-tab-item", *self.options.get("class-item", [])],
            )
            new_children.append(tab_item)
        tab_set.children = new_children
        return [tab_set]


class sd_tab_input(nodes.Element, nodes.General):  # noqa: N801
    pass


class sd_tab_label(nodes.TextElement, nodes.General):  # noqa: N801
    pass


def visit_tab_input(self, node):
    attributes = {"ids": [node["id"]], "type": node["type"], "name": node["set_id"]}
    if node["checked"]:
        attributes["checked"] = "checked"
    self.body.append(self.starttag(node, "input", **attributes))


def depart_tab_input(self, node):
    # note do not add a closing tag, since this is a void element:
    # https://developer.mozilla.org/en-US/docs/Glossary/Void_element
    pass


def visit_tab_label(self, node):
    attributes = {"for": node["input_id"]}
    if "aria_controls" in node:
        # programmatically associate the label with the content panel it toggles
        attributes["aria-controls"] = node["aria_controls"]
    if "sync_id" in node and "sync_group" in node:
        attributes["data-sync-id"] = node["sync_id"]
        attributes["data-sync-group"] = node["sync_group"]
    self.body.append(self.starttag(node, "label", **attributes))


def depart_tab_label(self, node):
    self.body.append("</label>")


class TabSetHtmlTransform(SphinxPostTransform):
    """Transform tab-set to HTML specific AST structure."""

    default_priority = 200
    formats = ("html",)

    def run(self, **kwargs: Any) -> None:
        """Run the transform."""

        # setup id generators
        tab_set_id_base = "sd-tab-set-"
        tab_item_id_base = "sd-tab-item-"
        tab_item_id_num = 0

        for tab_set_id_num, tab_set in enumerate(
            self.document.findall(lambda node: is_component(node, "tab-set"))
        ):
            tab_set_identity = tab_set_id_base + str(tab_set_id_num)
            children = []
            # keep non tab-item children (e.g. hyperlink targets),
            # placing them at the front of the rebuilt tab-set
            preserved = [
                child
                for child in tab_set.children
                if not is_component(child, "tab-item")
            ]
            tab_items = [
                child for child in tab_set.children if is_component(child, "tab-item")
            ]
            # get the first selected node
            selected_idx = None
            for idx, tab_item in enumerate(tab_items):
                if tab_item.get("selected", False):
                    if selected_idx is None:
                        selected_idx = idx
                    else:
                        LOGGER.warning(
                            f"Multiple selected 'tab-item' directives [{WARNING_TYPE}.tab]",
                            location=tab_item,
                            type=WARNING_TYPE,
                            subtype="tab",
                        )
            selected_idx = 0 if selected_idx is None else selected_idx

            for idx, tab_item in enumerate(tab_items):
                if len(tab_item.children) != 2:
                    LOGGER.warning(
                        f"Malformed 'tab-item' directive [{WARNING_TYPE}.tab]",
                        location=tab_item,
                        type=WARNING_TYPE,
                        subtype="tab",
                    )
                    continue
                tab_label, tab_content = tab_item.children
                tab_item_identity = tab_item_id_base + str(tab_item_id_num)
                tab_item_id_num += 1

                # create: <input checked="checked" id="id" type="radio">
                input_node = sd_tab_input(
                    "",
                    id=tab_item_identity,
                    set_id=tab_set_identity,
                    type="radio",
                    checked=(idx == selected_idx),
                )
                input_node.source, input_node.line = tab_item.source, tab_item.line
                children.append(input_node)

                # create: <label for="id">...</label>
                label_node = sd_tab_label(
                    "",
                    "",
                    *tab_label.children,
                    input_id=tab_item_identity,
                    classes=tab_label["classes"],
                )
                if tab_label.get("ids"):
                    label_node["ids"] += tab_label["ids"]
                if tab_item.get("ids"):
                    # ids propagated onto the container (e.g. from a preceding
                    # hyperlink target, via docutils PropagateTargets) must
                    # survive the container's removal, or anchors break
                    label_node["ids"] += tab_item["ids"]
                if "sync_group" in tab_label and "sync_id" in tab_label:
                    label_node["sync_group"] = tab_label["sync_group"]
                    label_node["sync_id"] = tab_label["sync_id"]
                label_node.source, label_node.line = tab_item.source, tab_item.line
                children.append(label_node)

                # give the content panel a stable id and point the label at it
                # via aria-controls; prepend so any existing ids (e.g. anchors
                # propagated from a preceding hyperlink target) still resolve
                tab_content_identity = f"{tab_item_identity}-content"
                tab_content["ids"].insert(0, tab_content_identity)
                label_node["aria_controls"] = tab_content_identity

                # add content
                children.append(tab_content)

            tab_set.children = preserved + children


class TabSetLatexTransform(SphinxPostTransform):
    """Render tabs in LaTeX as native definition lists, not headings."""

    default_priority = 200
    formats = ("latex",)

    def run(self, **kwargs: Any) -> None:
        """Keep the printed labels and contents of each tab set."""
        for tab_set in reversed(
            list(self.document.findall(lambda node: is_component(node, "tab-set")))
        ):
            tab_items = [
                child for child in tab_set.children if is_component(child, "tab-item")
            ]
            if not tab_items or any(
                len(item.children) != 2
                or not isinstance(item.children[0], nodes.rubric)
                or not is_component(item.children[1], "tab-content")
                for item in tab_items
            ):
                continue

            tab_list = nodes.definition_list()
            for tab_item in tab_items:
                label, content = tab_item.children
                term = nodes.term(label.rawsource, "", *label.children)
                # Sphinx emits the label anchors from the term, including IDs
                # propagated to the original tab-item container.
                term["ids"] = list(dict.fromkeys([*label["ids"], *tab_item["ids"]]))
                term.source, term.line = label.source, label.line
                definition = nodes.definition("", content)
                tab_list += nodes.definition_list_item("", term, definition)

            preserved = [
                child
                for child in tab_set.children
                if not is_component(child, "tab-item")
            ]
            tab_set.children = preserved
            tab_set.append(tab_list)
