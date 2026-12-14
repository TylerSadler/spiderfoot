import queue
import logging
import threading
from time import sleep
from contextlib import suppress


class SpiderFootThreadPool:
    """
    Each thread in the pool is spawned only once, and reused for best performance.

    Example 1: using map()
        with SpiderFootThreadPool(self.opts["_maxthreads"]) as pool:
            # callback("a", "arg1"), callback("b", "arg1"), ...
            for result in pool.map(
                    callback,
                    ["a", "b", "c", "d"],
                    "arg1",
                    taskName="sfp_testmodule"
                    saveResult=True
                ):
                yield result

    Example 2: using submit()
        with SpiderFootThreadPool(self.opts["_maxthreads"]) as pool:
            pool.start()
            # callback("arg1"), callback("arg2")
            pool.submit(callback, "arg1", taskName="sfp_testmodule", saveResult=True)
            pool.submit(callback, "arg2", taskName="sfp_testmodule", saveResult=True)
            for result in pool.shutdown()["sfp_testmodule"]:
                yield result
    """

    def __init__(self, threads: int = 100, qsize: int = 10, name: str = '') -> None:
        """Initialize the SpiderFootThreadPool class.

        Args:
            threads (int): Max number of threads
            qsize (int): Queue size
            name (str): Name
        """
        self.log = logging.getLogger(f"spiderfoot.{__name__}")
        self.threads = int(threads)
        self.qsize = int(qsize)
        self.pool = [None] * self.threads
        self.name = str(name)
        self._input_feeder = (None, None)
        self.inputQueues = dict()
        self.outputQueues = dict()
        self._stop = False
        self._lock = threading.Lock()

    def start(self) -> None:
        self.log.debug(f'Starting thread pool "{self.name}" with {self.threads:,} threads')
        with self._lock:
            for i, worker in enumerate(self.pool):
                if worker is not None and worker.is_alive():
                    continue
                worker = ThreadPoolWorker(pool=self, name=f"{self.name}_worker_{i + 1}")
                worker.start()
                self.pool[i] = worker

    @property
    def stop(self) -> bool:
        return self._stop

    @stop.setter
    def stop(self, val: bool):
        assert val in (True, False), "stop must be either True or False"
        for t in self.pool:
            with suppress(Exception):
                t.stop = val
        self._stop = val

    def shutdown(self, wait: bool = True) -> dict:
        """Shut down the pool.

        Args:
            wait (bool): Whether to wait for the pool to finish executing

        Returns:
            results (dict): (unordered) results in the format: {"taskName": [returnvalue1, returnvalue2, ...]}
        """
        results = dict()
        self.log.debug(f'Shutting down thread pool "{self.name}" with wait={wait}')
        if wait:
            while not self.finished and not self.stop:
                with self._lock:
                    outputQueues = list(self.outputQueues)
                for taskName in outputQueues:
                    moduleResults = list(self.results(taskName))
                    try:
                        results[taskName] += moduleResults
                    except KeyError:
                        results[taskName] = moduleResults
                sleep(.1)
        self.stop = True
        # make sure input queues are empty
        with self._lock:
            inputQueues = list(self.inputQueues.values())
        for q in inputQueues:
            with suppress(Exception):
                while 1:
                    q.get_nowait()
                    q.task_done()
            with suppress(Exception):
                q.close()
        # make sure output queues are empty
        with self._lock:
            outputQueues = list(self.outputQueues.items())
        for taskName, q in outputQueues:
            moduleResults = list(self.results(taskName))
            try:
                results[taskName] += moduleResults
            except KeyError:
                results[taskName] = moduleResults
            with suppress(Exception):
                q.close()
        if wait:
            for worker in self.pool:
                if worker is not None:
                    worker.join()
        return results

    def submit(self, callback, *args, **kwargs) -> None:
        """Submit a function call to the pool.
        The "taskName" and "maxThreads" arguments are optional.

        Args:
            callback (function): callback function
            *args: Passed through to callback
            **kwargs: Passed through to callback, except for taskName and maxThreads
        """
        taskName = kwargs.get('taskName', 'default')
        maxThreads = kwargs.pop('maxThreads', 100)
        # block if this module's thread limit has been reached
        while self.countQueuedTasks(taskName) >= maxThreads:
            sleep(.01)
            continue
        self.log.debug(f"Submitting function \"{callback.__name__}\" from module \"{taskName}\" to thread pool \"{self.name}\"")
        self.inputQueue(taskName).put((callback, args, kwargs))

    def countQueuedTasks(self, taskName: str) -> int:
        """For the specified task, returns the number of queued function calls
        plus the number of functions which are currently executing

        Args:
            taskName (str): Name of task

        Returns:
            int: the number of queued function calls plus the number of functions which are currently executing
        """
        with self._lock:
            task_queue = self.inputQueues.get(taskName)
        if task_queue is None:
            return 0
        with task_queue.all_tasks_done:
            return task_queue.unfinished_tasks

    def inputQueue(self, taskName: str = "default") -> str:
        with self._lock:
            if taskName not in self.inputQueues:
                self.inputQueues[taskName] = queue.Queue(self.qsize)
            return self.inputQueues[taskName]

    def outputQueue(self, taskName: str = "default") -> str:
        # Workers must be able to publish results while the caller reads a
        # different task. Bound submissions through the input queues instead.
        with self._lock:
            if taskName not in self.outputQueues:
                self.outputQueues[taskName] = queue.Queue()
            return self.outputQueues[taskName]

    def map(self, callback, iterable, *args, **kwargs) -> None:  # noqa: A003
        """map.

        Args:
            callback: the function to thread
            iterable: each entry will be passed as the first argument to the function
            args: additional arguments to pass to callback function
            kwargs: keyword arguments to pass to callback function

        Yields:
            return values from completed callback function
        """
        taskName = kwargs.get("taskName", "default")
        feeder = threading.Thread(target=self.feedQueue, args=(callback, iterable, args, kwargs))
        self._input_feeder = (taskName, feeder)
        feeder.start()
        self.start()
        yield from self.results(taskName, wait=True)

    def results(self, taskName: str = "default", wait: bool = False) -> None:
        output_queue = self.outputQueue(taskName)
        feeder_task, feeder = self._input_feeder
        while wait and not self.stop and (
            (feeder_task == taskName and feeder is not None and feeder.is_alive())
            or self.countQueuedTasks(taskName)
        ):
            with suppress(queue.Empty):
                yield output_queue.get(timeout=.1)

        # A worker publishes its result before marking the input task done.
        with suppress(queue.Empty):
            while True:
                yield output_queue.get_nowait()

    def feedQueue(self, callback, iterable, args, kwargs) -> None:
        for i in iterable:
            if self.stop:
                break
            self.submit(callback, i, *args, **kwargs)

    @property
    def finished(self):
        if self.stop:
            return True

        _, feeder = self._input_feeder
        if feeder is not None and feeder.is_alive():
            return False
        with self._lock:
            task_names = list(self.inputQueues)
        return all(self.countQueuedTasks(name) == 0 for name in task_names)

    def __enter__(self):
        return self

    def __exit__(self, exception_type, exception_value, traceback):
        self.shutdown()


class ThreadPoolWorker(threading.Thread):

    def __init__(self, pool, name: str = None) -> None:

        self.log = logging.getLogger(f"spiderfoot.{__name__}")
        self.pool = pool
        self.taskName = ""  # which module submitted the callback
        self.busy = False
        self.stop = False

        super().__init__(name=name)

    def run(self) -> None:
        # Round-robin through each module's input queue
        while not self.stop:
            ran = False
            with self.pool._lock:
                inputQueues = list(self.pool.inputQueues.values())
            for q in inputQueues:
                if self.stop:
                    break
                try:
                    callback, args, kwargs = q.get_nowait()
                except queue.Empty:
                    continue
                self.busy = True
                try:
                    self.taskName = kwargs.pop("taskName", "default")
                    saveResult = kwargs.pop("saveResult", False)
                    try:
                        result = callback(*args, **kwargs)
                        ran = True
                    except Exception:  # noqa: B902
                        import traceback
                        self.log.error(f'Error in thread worker {self.name}: {traceback.format_exc()}')
                        break
                    if saveResult:
                        self.pool.outputQueue(self.taskName).put(result)
                finally:
                    q.task_done()
                    self.busy = False
                    self.taskName = ""
            # sleep briefly to save CPU
            if not ran:
                sleep(.05)
