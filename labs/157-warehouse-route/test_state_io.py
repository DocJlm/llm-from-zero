import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from neural_state import replace_with_retry


class AtomicWriteTests(unittest.TestCase):
    def sharing(self):
        e=PermissionError('synthetic Windows sharing violation');e.winerror=32;return e
    def test_transient_retry_then_success(self):
        with patch('neural_state.os.replace',side_effect=[self.sharing(),None]) as rename,patch('neural_state.time.sleep') as sleep:
            replace_with_retry('temporary','committed');self.assertEqual(rename.call_count,2);sleep.assert_called_once_with(.05)
    def test_permanent_sharing_has_finite_bound(self):
        with patch('neural_state.os.replace',side_effect=self.sharing()) as rename,patch('neural_state.time.sleep') as sleep:
            with self.assertRaises(PermissionError):replace_with_retry('temporary','committed')
            self.assertEqual(rename.call_count,12);self.assertEqual(sleep.call_count,11)
    def test_unrelated_error_not_retried(self):
        with patch('neural_state.os.replace',side_effect=PermissionError('permission failure')) as rename,patch('neural_state.time.sleep') as sleep:
            with self.assertRaises(PermissionError):replace_with_retry('temporary','committed')
            self.assertEqual(rename.call_count,1);sleep.assert_not_called()
    def test_windows_access_denial_is_also_bounded(self):
        e=PermissionError('synthetic Windows rename access denial');e.winerror=5
        with patch('neural_state.os.replace',side_effect=[e,None]) as rename,patch('neural_state.time.sleep'):
            replace_with_retry('temporary','committed');self.assertEqual(rename.call_count,2)

if __name__=='__main__':unittest.main(verbosity=2)
