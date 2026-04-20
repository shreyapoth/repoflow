import unittest


class TestPackage(unittest.TestCase):
    def test_import(self):
        import repoflow

        self.assertEqual(repoflow.__version__, "0.1.0")


if __name__ == "__main__":
    unittest.main()
