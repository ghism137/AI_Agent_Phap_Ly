"""PRELOAD_MODELS offline tests: off (default) = models load on the first question as before; on = loaded at startup
in a background thread, and a failed preload never stops the server. No model, no Qdrant."""

import asyncio
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from api import main


def start_and_stop() -> None:
    async def run():
        async with main._lifespan(main.app):
            pass
    asyncio.run(run())


class PreloadTests(unittest.TestCase):
    def test_off_by_default_loads_nothing(self):
        env = {k: v for k, v in os.environ.items() if k != "PRELOAD_MODELS"}
        with patch.dict(os.environ, env, clear=True), patch.object(main, "get_pipeline") as load:
            start_and_stop()
        load.assert_not_called()

    def test_on_loads_the_pipeline_in_background(self):
        with patch.dict(os.environ, {"PRELOAD_MODELS": "1"}), patch("threading.Thread") as thread:
            start_and_stop()
        self.assertIs(thread.call_args.kwargs["target"], main._preload)
        thread.return_value.start.assert_called_once()

    def test_failed_preload_only_warns(self):
        with patch.object(main, "get_pipeline", side_effect=RuntimeError("no qdrant")), \
                self.assertLogs("api", level="WARNING") as logs:
            main._preload()
        self.assertIn("RuntimeError", "\n".join(logs.output))


if __name__ == "__main__":
    unittest.main()
