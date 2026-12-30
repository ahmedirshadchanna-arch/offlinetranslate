import socket
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import documents
import offlinetranslate
from offline import NetworkBlocked, no_network


def shout(sentence):
    return sentence.upper()


class Tests(unittest.TestCase):
    def translator(self):
        return documents.Translator(shout)

    def test_sentences(self):
        self.assertEqual(documents.sentences("Dr. Ali arrived. Did you see? Yes."),
                         ["Dr. Ali arrived.", "Did you see?", "Yes."])
        long = documents.sentences("word, " * 200)
        self.assertTrue(all(len(piece) <= documents.MAX_SENTENCE for piece in long))
        self.assertEqual(" ".join(long).split(), ("word, " * 200).split())

    def test_markdown_layout_is_kept(self):
        source = "# Title\n\n- [ ] buy milk\n2) call\n| name | age |\n|---|---|\n```\nprint(x)\n```\n42"
        expected = "# TITLE\n\n- [ ] BUY MILK\n2) CALL\n| NAME | AGE |\n|---|---|\n```\nprint(x)\n```\n42"
        self.assertEqual(documents.translate_text(source, self.translator()), expected)

    def test_join_wrapped(self):
        source = "This line was\nwrapped here.\n\n- one\n- two"
        self.assertEqual(documents.join_wrapped_lines(source.split("\n")),
                         ["This line was wrapped here.", "", "- one", "- two"])

    def test_subtitles_keep_numbers_and_times(self):
        source = "1\n00:00:01,000 --> 00:00:02,000\n<i>hello</i>\nthere\n\n2\n00:00:03,000 --> 00:00:04,000\n- hi\n- bye\n"
        result = documents.translate_subtitles(source, self.translator())
        self.assertEqual(result, "1\n00:00:01,000 --> 00:00:02,000\nHELLO THERE\n\n2\n"
                                 "00:00:03,000 --> 00:00:04,000\n- HI\n- BYE\n")
        vtt = "WEBVTT\n\n00:01.000 --> 00:02.000 align:start\nok"
        self.assertIn("WEBVTT\n\n00:01.000 --> 00:02.000 align:start\nOK",
                      documents.translate_subtitles(vtt, self.translator()))

    def test_repeated_sentences_are_translated_once(self):
        calls = []
        translator = documents.Translator(lambda s: calls.append(s) or s)
        translator.text("Yes. Yes. Yes.")
        self.assertEqual(calls, ["Yes."])

    def test_file_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder, "a.txt")
            source.write_text("hello", encoding="utf-8")
            result = offlinetranslate.translate_file(source, shout, "en", "fr")
            self.assertEqual((result.name, result.read_text(encoding="utf-8")), ("a.fr.txt", "HELLO"))
            for kwargs in ({}, {"out": source, "force": True}):
                with self.assertRaises(offlinetranslate.TranslateError):
                    offlinetranslate.translate_file(source, shout, "en", "fr", **kwargs)

    def test_argos_splitters_are_replaced(self):
        engine = types.ModuleType("argostranslate.translate")
        engine.StanzaSentencizer = engine.MiniSBDSentencizer = engine.SpacySentencizerSmall = object
        package = types.ModuleType("argostranslate.package")
        parent = types.ModuleType("argostranslate")
        parent.translate, parent.package = engine, package
        fake = {"argostranslate": parent, "argostranslate.translate": engine, "argostranslate.package": package}
        with mock.patch.dict(sys.modules, fake), mock.patch.dict("os.environ"):
            offlinetranslate.load_argos()
        self.assertIs(engine.StanzaSentencizer, offlinetranslate.WholeText)
        self.assertEqual(offlinetranslate.WholeText(None).split_sentences("A. B."), ["A. B."])

    def test_network_is_blocked_and_restored(self):
        original = socket.getaddrinfo
        with no_network():
            with self.assertRaises(NetworkBlocked):
                socket.create_connection(("example.com", 80))
            with self.assertRaises(NetworkBlocked), socket.socket() as sock:
                sock.connect(("93.184.216.34", 80))
        self.assertIs(socket.getaddrinfo, original)


if __name__ == "__main__":
    unittest.main()
