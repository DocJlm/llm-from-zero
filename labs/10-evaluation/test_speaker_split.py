"""Offline checks for the speaker-split exercise."""
from io import BytesIO
from unittest import TestCase, main
from unittest.mock import patch

import speaker_split as task


class Reply(BytesIO):
    status = 206

    def __init__(self, data, content_range):
        super().__init__(data)
        self.headers = {"Content-Range":content_range}


class Checks(TestCase):
    def test_default(self):
        r = task.compare(task.EXAMPLE, show_ids=True)
        v = r["by_utterance"]
        self.assertEqual(v["validation"]["ids"], ["2-21-0001","5-50-0003"])
        self.assertEqual((v["shared_speakers"],v["known_speaker_utterances"],v["known_chapter_utterances"]), (2,2,1))
        self.assertEqual(v["known_speaker_frames"],13)
        w = r["by_speaker"]
        self.assertEqual((w["train"]["speakers"],w["validation"]["speakers"]), (4,1))
        self.assertEqual((w["validation"]["utterances"],w["validation"]["frames"]), (3,14))
        self.assertEqual(w["shared_speakers"],0)

    def test_identity(self):
        for seed in range(100):
            pair = task.compare(task.EXAMPLE,seed,True)
            repeat = task.compare(task.EXAMPLE,seed,True)
            self.assertEqual(pair,repeat)
            for mode in ('by_utterance','by_speaker'):
                row = pair[mode]
                t, v = (row[key]["ids"] for key in ("train","validation"))
                self.assertTrue(set(t).isdisjoint(v))
                self.assertCountEqual(t+v,dict(task.EXAMPLE).keys())
                self.assertEqual(row["train"]["frames"]+row["validation"]["frames"],36)
                overlap = set(map(task.speaker,t)).intersection(map(task.speaker,v))
                self.assertEqual(len(overlap),row["shared_speakers"])
                if mode=="by_speaker":
                    self.assertFalse(overlap)
                    self.assertEqual(row["validation"]["speakers"],1)
                else:
                    self.assertEqual(len(v),2)
                self.assertLessEqual(row["known_chapter_utterances"],row["known_speaker_utterances"])

    def test_numeric_sort(self):
        rows = [("10-1-1",1),("2-1-1",1),("30-1-1",2),("4-1-1",3)]
        for seed in range(20):
            x = task.compare(rows,seed)
            y = task.compare(list(reversed(rows)),seed)
            self.assertEqual(x["by_speaker"],y["by_speaker"])

    def test_incorrect_inputs(self):
        for rows in ([],task.EXAMPLE[:1],task.EXAMPLE*2,[("bad",3),("1-1-1",2)],
                     [("1-1-1",0),("2-1-1",2)],[("1-1-1",True),("2-1-1",2)]):
            with self.assertRaises(ValueError):
                task.compare(rows)

    def test_whole_archive_refused_before_read(self):
        with patch.object(task,"urlopen") as open_url:
            reply = Reply(b"", "")
            reply.status = 200
            open_url.return_value = reply
            with patch.object(reply,"read",side_effect=AssertionError("unexpected full read")):
                with self.assertRaisesRegex(ValueError,"byte range"):
                    task.verified_part("text")

    def test_wrong_digest(self):
        start, stop, _ = task.RANGES["text"]
        fake = Reply(bytes(stop-start),f"bytes {start}-{stop-1}/{task.SIZE}")
        with patch.object(task,"urlopen",return_value=fake):
            with self.assertRaisesRegex(ValueError,"unexpected text bytes"):
                task.verified_part("text")


if __name__=="__main__":
    main()
