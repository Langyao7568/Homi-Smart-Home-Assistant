"""Tests für das frühe Teilen des ersten Satzes (python -m unittest test_satzteilung)."""

import asyncio
import unittest

try:
    from server import AudioResponse, HomiHandler, split_long_sentence
except ImportError as error:  # regex/wyoming fehlen außerhalb der Dienst-venv
    raise unittest.SkipTest(f"server.py nicht importierbar: {error}") from error

LANG = "Im Wohnzimmer sind es gerade einundzwanzig Grad, die Heizung läuft aber trotzdem noch weiter."


class SplitTest(unittest.TestCase):
    def test_kurzer_satz_bleibt(self):
        self.assertEqual(split_long_sentence("Das Licht ist aus, okay."), ["Das Licht ist aus, okay."])

    def test_langer_satz_am_ersten_komma(self):
        self.assertEqual(
            split_long_sentence(LANG),
            ["Im Wohnzimmer sind es gerade einundzwanzig Grad,", "die Heizung läuft aber trotzdem noch weiter."],
        )

    def test_komma_zu_frueh_wird_uebersprungen(self):
        satz = "Ja, klar, ich habe das Licht im Wohnzimmer ausgeschaltet, die Lampe im Flur bleibt an."
        self.assertEqual(split_long_sentence(satz)[0], "Ja, klar, ich habe das Licht im Wohnzimmer ausgeschaltet,")

    def test_rest_zu_kurz(self):
        satz = "Ich habe das Licht im Wohnzimmer und im Flur ausgeschaltet und auch die Küche, gut."
        self.assertEqual(split_long_sentence(satz), [satz])

    def test_ohne_komma(self):
        satz = "Ich habe das Licht im Wohnzimmer und im Flur und in der Küche ausgeschaltet und abgedunkelt."
        self.assertEqual(split_long_sentence(satz), [satz])


class RenderTest(unittest.TestCase):
    """Nur der erste Satz einer Antwort wird geteilt."""

    class _Engine:
        def __init__(self):
            self.saetze = []

        def generate(self, sentence):
            self.saetze.append(sentence)
            return bytes(4800), 24000

    def run_render(self, batches, split_first=True):
        engine = self._Engine()
        handler = object.__new__(HomiHandler)
        handler._engine, handler._rate, handler._executor = engine, 24000, None
        handler._split_first = split_first
        handler.events = []

        async def write_event(event):
            handler.events.append(event.type)

        handler.write_event = write_event

        async def go():
            handler._gpu_lock = asyncio.Lock()
            response = AudioResponse(handler, 24000)
            for batch in batches:
                await handler._render(batch, response)

        asyncio.run(go())
        return engine.saetze

    def test_erster_satz_geteilt_spaetere_nicht(self):
        saetze = self.run_render([[LANG], [LANG]])
        self.assertEqual(len(saetze), 3)
        self.assertEqual(saetze[2], LANG)

    def test_leerer_erster_block_zaehlt_nicht(self):
        saetze = self.run_render([[], [LANG]])
        self.assertEqual(len(saetze), 2)

    def test_abschaltbar(self):
        self.assertEqual(self.run_render([[LANG]], split_first=False), [LANG])


if __name__ == "__main__":
    unittest.main()
