from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.wiki_sync import load_cli_commands


class WikiDiscoveryTests(unittest.TestCase):
    def test_library_extraction_does_not_create_commands(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            scripts = root / "scripts"
            scripts.mkdir()
            for name in ("pipeline_message_syntax", "pipeline_css_colors", "l10n_pipeline", "web_quality_pipeline"):
                (scripts / f"{name}.py").touch()
            self.assertEqual(
                [entry["script"] for entry in load_cli_commands(root)],
                ["scripts/l10n_pipeline.py", "scripts/web_quality_pipeline.py"],
            )
