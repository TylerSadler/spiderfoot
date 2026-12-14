import pytest
import unittest
from io import BytesIO
from unittest.mock import patch

from pypdf import PdfWriter

from modules.sfp_filemeta import sfp_filemeta
from sflib import SpiderFoot
from spiderfoot import SpiderFootEvent


@pytest.mark.usefixtures
class TestModuleFilemeta(unittest.TestCase):

    def test_opts(self):
        module = sfp_filemeta()
        self.assertEqual(len(module.opts), len(module.optdescs))

    def test_setup(self):
        sf = SpiderFoot(self.default_options)
        module = sfp_filemeta()
        module.setup(sf, dict())

    def test_watchedEvents_should_return_list(self):
        module = sfp_filemeta()
        self.assertIsInstance(module.watchedEvents(), list)

    def test_producedEvents_should_return_list(self):
        module = sfp_filemeta()
        self.assertIsInstance(module.producedEvents(), list)

    def test_pdf_metadata_events(self):
        metadata = {"/Producer": "Fixture Producer", "/Creator": "Fixture Creator"}
        for document_metadata in (metadata, None):
            with self.subTest(has_metadata=document_metadata is not None):
                writer = PdfWriter()
                # The module skips files smaller than 512 bytes.
                for _ in range(3):
                    writer.add_blank_page(width=72, height=72)
                writer.metadata = document_metadata
                pdf = BytesIO()
                writer.write(pdf)

                sf = SpiderFoot(self.default_options)
                module = sfp_filemeta()
                module.opts = module.opts.copy()
                module.setup(sf, {"_useragent": self.default_options["_useragent"]})
                root = SpiderFootEvent("ROOT", "fixture.test", "fixture", None)
                source = SpiderFootEvent("INTERESTING_FILE", "https://fixture.test/test.pdf", "fixture", root)
                with (
                    patch.object(sf, "fetchUrl", return_value={"content": pdf.getvalue()}) as fetch,
                    patch.object(module, "notifyListeners") as notify,
                    patch.object(module, "error") as error,
                ):
                    module.handleEvent(source)

                fetch.assert_called_once()
                error.assert_not_called()
                events = [call.args[0] for call in notify.call_args_list]
                if document_metadata is None:
                    self.assertEqual(events, [])
                    continue

                self.assertEqual([event.eventType for event in events], [
                    "RAW_FILE_META_DATA", "SOFTWARE_USED", "SOFTWARE_USED",
                ])
                raw, *software = events
                self.assertIs(raw.sourceEvent, source)
                self.assertIn("Fixture Producer", raw.data)
                self.assertIn("Fixture Creator", raw.data)
                self.assertEqual([event.data for event in software], ["Fixture Producer", "Fixture Creator"])
                self.assertTrue(all(event.sourceEvent is raw for event in software))
