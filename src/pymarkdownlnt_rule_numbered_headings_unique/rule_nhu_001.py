"""PyMarkdownLnt rule that requires numbered heading IDs to be unique."""

import re
import unicodedata
from importlib.metadata import version as package_version

from pymarkdown.plugin_manager.plugin_details import PluginDetailsV3
from pymarkdown.plugin_manager.plugin_scan_context import PluginScanContext
from pymarkdown.plugin_manager.rule_plugin import RulePlugin
from pymarkdown.tokens.markdown_token import MarkdownToken
from pymarkdown.tokens.setext_heading_markdown_token import SetextHeadingMarkdownToken

_NUMBERED_ID = re.compile(r"^(?P<prefix>.*[^0-9])?(?P<number>[0-9]+)$")
_CUSTOM_ID = re.compile(r"\{#(?P<id>[^\s}]+)[^}]*\}$")
_ATX_START = re.compile(r"^#{1,6}(?:[ \t]+|$)")
_ATX_END = re.compile(r"[ \t]+#+[ \t]*$")


def _slugify(text: str) -> str:
    """Generate the GitHub-style heading ID used by markdownlint."""
    slug = "".join(
        character
        for character in text.lower()
        if character in "- "
        or unicodedata.category(character)[0] in {"L", "M", "N"}
        or unicodedata.category(character) == "Pc"
    )
    return slug.replace(" ", "-")


class RuleNhu001(RulePlugin):
    """Require heading IDs ending in a number to be unique per document."""

    def __init__(self) -> None:
        super().__init__()
        self.__headings: list[MarkdownToken] = []
        self.__lines: list[str] = []

    def get_details(self) -> PluginDetailsV3:
        return PluginDetailsV3(
            plugin_name="numbered-headings-unique",
            plugin_id="NHU001",
            plugin_enabled_by_default=True,
            plugin_description="Headings ending in a number must be unique in the document.",
            plugin_version=package_version(
                "pymarkdownlnt-rule-numbered-headings-unique"
            ),
            plugin_url=(
                "https://github.com/tomasdahlqvist/"
                "markdownlint-rule-numbered-headings-unique"
            ),
        )

    def starting_new_file(self) -> None:
        self.__headings = []
        self.__lines = []

    def next_token(self, context: PluginScanContext, token: MarkdownToken) -> None:
        if token.is_atx_heading or token.is_setext_heading:
            self.__headings.append(token)

    def next_line(self, context: PluginScanContext, line: str) -> None:
        self.__lines.append(line)

    def completed_file(self, context: PluginScanContext) -> None:
        seen: set[str] = set()
        for token in self.__headings:
            text = self.__get_heading_text(token)
            custom_id = _CUSTOM_ID.search(text)
            key = custom_id.group("id") if custom_id else _slugify(text)
            match = _NUMBERED_ID.fullmatch(key)
            if not match:
                continue

            display = custom_id.group("id") if custom_id else text
            if key in seen:
                is_setext = token.is_setext_heading
                self.report_next_token_error(
                    context,
                    token,
                    extra_error_information=(
                        f'Heading number "{display}" is not unique in the document.'
                    ),
                    use_original_position=is_setext,
                )
            else:
                seen.add(key)

    def __get_heading_text(self, token: MarkdownToken) -> str:
        if token.is_atx_heading:
            line = self.__lines[token.line_number - 1]
            start_index = token.column_number - 1
            text = line[start_index:]
            text = _ATX_START.sub("", text, count=1)
            text = _ATX_END.sub("", text, count=1)
            return text.strip()

        setext_token = token
        assert isinstance(setext_token, SetextHeadingMarkdownToken)
        first_line_index = setext_token.original_line_number - 1
        end_line_index = setext_token.line_number - 1
        heading_lines = self.__lines[first_line_index:end_line_index]
        if heading_lines:
            heading_lines[0] = heading_lines[0][
                setext_token.original_column_number - 1 :
            ]
        return "\n".join(heading_lines).strip()
