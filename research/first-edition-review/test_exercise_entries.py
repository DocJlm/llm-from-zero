"""Regression tests for the exercise inventory. No build directory required."""
from importlib import import_module
import unittest

entries = import_module('exercise-entries')


class Disclosures(unittest.TestCase):
    def test_marked_class_is_one_token(self):
        for html in [
            '<details class="check-question">',
            '<details class="check-question compact-numbers">',
            "<details open class='compact-numbers  check-question'>",
            '<details id="step" class="x\tcheck-question\ny">',
        ]:
            with self.subTest(opening=html):
                self.assertEqual(entries.question_count(html), 1)
                text = html+'<summary>算到第几步</summary><p>6</p></details>'
                self.assertEqual(entries.Panels().scan(text)[0]['role'], 'question')

    def test_unmarked_and_similarly_named_classes(self):
        for html in [
            '<details>', '<details class="compact-numbers">', '<details class="check-question-alt">',
            '<details aria-label="check-question">', '<p class="check-question">', '<details class>',
        ]:
            with self.subTest(opening=html):
                self.assertEqual(entries.question_count(html), 0)

    def test_several_blocks(self):
        html = ('<details class="check-question"></details><details></details>'
                '<details class="compact-numbers check-question"></details>')
        self.assertEqual(entries.question_count(html), 2)


if __name__ == '__main__':
    unittest.main()
