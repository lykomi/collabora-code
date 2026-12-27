import contextlib
import io
import os
import runpy
import sys
import tempfile
import types
import unittest
from unittest import mock


SCRIPT = os.path.join(
    os.path.dirname(os.path.dirname(__file__)), "scripts", "untranslated.py"
)


class Entry:
    def __init__(self, msgid):
        self.msgid = msgid
        self.msgctxt = ""


class PoFile:
    def __init__(self, entries):
        self.entries = entries

    def untranslated_entries(self):
        return self.entries

    def fuzzy_entries(self):
        return []


class UntranslatedSummaryTest(unittest.TestCase):
    def run_tool(self, summary):
        with tempfile.TemporaryDirectory() as temp_dir:
            online_dir = os.path.join(temp_dir, "online")
            translations_dir = os.path.join(temp_dir, "translations")
            os.makedirs(os.path.join(online_dir, "browser", "src"))
            os.makedirs(os.path.join(online_dir, "browser", "po"))
            os.makedirs(
                os.path.join(
                    translations_dir,
                    "source",
                    "fr",
                    "officecfg",
                    "registry",
                    "data",
                    "org",
                    "openoffice",
                    "Office",
                )
            )

            open(
                os.path.join(online_dir, "browser", "src", "unocommands.js"),
                "w",
                encoding="utf-8",
            ).close()
            ui_po = os.path.join(online_dir, "browser", "po", "ui-fr.po")
            help_po = os.path.join(online_dir, "browser", "po", "help-fr.po")
            registry_po = os.path.join(
                translations_dir,
                "source",
                "fr",
                "officecfg",
                "registry",
                "data",
                "org",
                "openoffice",
                "Office",
                "UI.po",
            )
            for po_path in (ui_po, help_po, registry_po):
                open(po_path, "w", encoding="utf-8").close()

            po_entries = {
                ui_po: [Entry("First string"), Entry("Second string")],
                help_po: [Entry("First string")],
                registry_po: [],
            }
            polib = types.ModuleType("polib")
            polib.pofile = lambda path, **kwargs: PoFile(po_entries[path])
            argv = [SCRIPT, online_dir, translations_dir, "fr"]
            if summary:
                argv.insert(1, "--summary")

            output = io.StringIO()
            with mock.patch.dict(sys.modules, {"polib": polib}):
                with mock.patch.object(sys, "argv", argv):
                    with contextlib.redirect_stdout(output):
                        runpy.run_path(SCRIPT, run_name="__main__")

            return output.getvalue()

    def test_default_output_is_unchanged(self):
        self.assertEqual(
            self.run_tool(summary=False),
            "First string\nSecond string\n",
        )

    def test_summary_counts_unique_untranslated_strings(self):
        self.assertEqual(
            self.run_tool(summary=True),
            "First string\nSecond string\nUntranslated strings: 2\n",
        )


if __name__ == "__main__":
    unittest.main()
