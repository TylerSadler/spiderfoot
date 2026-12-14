# test_spiderfootplugin.py
import pytest
import subprocess
import sys
import unittest
from textwrap import dedent

from spiderfoot import SpiderFootThreadPool


@pytest.mark.usefixtures
class TestSpiderFootThreadPool(unittest.TestCase):
    """
    Test SpiderFoot
    """

    def test_map_makes_progress_before_other_results_are_consumed(self):
        subprocess.run([sys.executable, "-c", dedent("""
            from threading import Event

            from spiderfoot import SpiderFootThreadPool

            first_read = Event()

            def inputs():
                yield 3
                first_read.wait()
                yield 4

            with SpiderFootThreadPool(threads=1, qsize=1) as pool:
                pool.start()
                pool.submit(str, 1, taskName="submitted", saveResult=True)
                pool.submit(str, 2, taskName="submitted", saveResult=True)
                mapped = pool.map(str, inputs(), taskName="mapped", saveResult=True)
                try:
                    assert next(mapped) == "3"
                    assert list(pool.results("submitted", wait=True)) == ["1", "2"]
                finally:
                    first_read.set()
                assert list(mapped) == ["4"]
        """)], check=True, timeout=10)

    def test_threadPool(self):
        """
        Test ThreadPool(sfp, threads=10)
        """
        threads = 10

        def callback(x, *args, **kwargs):
            return (x, args, list(kwargs.items())[0])

        iterable = ["a", "b", "c"]
        args = ("arg1",)
        kwargs = {"kwarg1": "kwarg1"}
        expectedOutput = [
            ("a", ("arg1",), ("kwarg1", "kwarg1")),
            ("b", ("arg1",), ("kwarg1", "kwarg1")),
            ("c", ("arg1",), ("kwarg1", "kwarg1"))
        ]
        # Example 1: using map()
        with SpiderFootThreadPool(threads) as pool:
            map_results = sorted(
                list(pool.map(
                    callback,
                    iterable,
                    *args,
                    saveResult=True,
                    **kwargs
                )),
                key=lambda x: x[0]
            )
        self.assertEqual(map_results, expectedOutput)

        # Example 2: using submit()
        with SpiderFootThreadPool(threads) as pool:
            pool.start()
            for i in iterable:
                pool.submit(callback, *((i,) + args), saveResult=True, **kwargs)
            submit_results = sorted(
                list(pool.shutdown()["default"]),
                key=lambda x: x[0]
            )
        self.assertEqual(submit_results, expectedOutput)

        # Example 3: using both
        threads = 1
        iterable2 = ["d", "e", "f"]
        expectedOutput2 = [
            ("d", ("arg1",), ("kwarg1", "kwarg1")),
            ("e", ("arg1",), ("kwarg1", "kwarg1")),
            ("f", ("arg1",), ("kwarg1", "kwarg1"))
        ]
        pool = SpiderFootThreadPool(threads)
        pool.start()
        worker = pool.pool[0]
        for i in iterable2:
            pool.submit(callback, *((i,) + args), taskName="submitTest", saveResult=True, **kwargs)
        map_results = sorted(
            list(pool.map(
                callback,
                iterable,
                *args,
                taskName="mapTest",
                saveResult=True,
                **kwargs
            )),
            key=lambda x: x[0]
        )
        submit_results = sorted(
            list(pool.shutdown()["submitTest"]),
            key=lambda x: x[0]
        )
        self.assertEqual(map_results, expectedOutput)
        self.assertEqual(submit_results, expectedOutput2)
        self.assertIs(pool.pool[0], worker)
        self.assertFalse(worker.is_alive())
