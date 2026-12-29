import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts import model_efficiency as app


class ModelSelection(unittest.TestCase):
    def test_dedicated_key(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(app, "load_catalog", return_value={}), \
                patch.object(app, "fetch_gemini_models_live", return_value={"models": []}) as fetch, \
                patch.object(app.os, "environ", {"GOOGLE_API_KEY": "generic", "GEMINI_API_KEY": " "}), \
                contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
            args = ["sync-gemini", "--root", temp]
            self.assertEqual(app.main(args), 2)
            fetch.assert_not_called()
            fixture = Path(temp) / "response.json"
            fixture.write_text('{"models":[]}')
            self.assertEqual(app.main(args + ["--mock-response", str(fixture)]), 1)
            fetch.assert_not_called()
            app.os.environ["GEMINI_API_KEY"] = "fixture"
            self.assertEqual(app.main(args), 1)
            self.assertEqual(fetch.call_args.args[1], "fixture")

    def test_pagination(self):
        def page(token):
            payload = {"models": [{"name": "models/gemini-4-test"}], "nextPageToken": token}
            return io.BytesIO(json.dumps(payload).encode())

        with patch.object(app.urllib.request, "urlopen") as transport:
            for limit, tokens in ((1, ["more"]), (2, ["more", "more"]), (2, [42])):
                transport.side_effect = [page(token) for token in tokens]
                with self.assertRaises(ValueError):
                    app.fetch_gemini_models_live("https://fixture.invalid", "fixture", max_pages=limit)
            transport.side_effect = [page("more"), page(None)]
            data = app.fetch_gemini_models_live("https://fixture.invalid", "fixture", max_pages=2)
            self.assertEqual(len(data["models"]), 2)


if __name__ == "__main__":
    unittest.main()
