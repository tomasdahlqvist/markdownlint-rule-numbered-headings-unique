# PyMarkdownLnt numbered headings plugin

A third-party [PyMarkdownLnt][pymarkdownlnt] rule plugin that requires heading
IDs ending in numbers to be unique within each document. It supports both
GitHub-style IDs generated from heading text and explicit heading IDs such as
`{#release-1}`.

The rule reports violations as `NHU001` and supports auto-fixing duplicates.
Python 3.11 or later is required.

## Installation

```sh
python -m pip install pymarkdownlnt-rule-numbered-headings-unique
```

PyMarkdownLnt loads third-party plugins by file path. Print the installed path:

```sh
python -c "import pathlib, pymarkdownlnt_rule_numbered_headings_unique as p; print(pathlib.Path(p.__file__).with_name('rule_nhu_001.py'))"
```

Pass that path to PyMarkdownLnt:

```sh
pymarkdown --add-plugin <plugin-path> scan *.md
```

To fix duplicate numbers and custom IDs, use `fix` instead of `scan`:

```sh
pymarkdown --add-plugin <plugin-path> fix *.md
```

Fixes use the next available number above the current maximum for the same ID
prefix, preserving leading zeros. Headings whose numeric suffix cannot be
located safely are reported but left unchanged.

For permanent setup, add the path to your PyMarkdown configuration:

```yaml
plugins:
  additional_paths:
    - <plugin-path>
  MD024:
    siblings_only: true
  NHU001:
    enabled: true
```

`MD024` may also report identical sibling headings. Setting `siblings_only` keeps
its scope aligned with the companion markdownlint rule.

## Development

```sh
python -m pip install .
python -m unittest discover --start-directory tests --verbose
```

[pymarkdownlnt]: https://github.com/jackdewinter/pymarkdown
