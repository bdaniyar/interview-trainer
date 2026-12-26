from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from unittest.mock import Mock, call

import pytest

from main import collect


def test_submit_entire_batch_before_waiting():
    pool = Mock()
    values = [7, 1, 7]
    jobs = [Mock() for _ in values]

    def read(i):
        assert pool.submit.call_count == len(values), "Все задания нужны до первого ожидания"
        return 10 + i

    for i, job in enumerate(jobs):
        job.result.side_effect = lambda i=i: read(i)
    pool.submit.side_effect = jobs
    assert collect(pool, str, values) == [10, 11, 12]
    assert pool.submit.call_args_list == [call(str, 7), call(str, 1), call(str, 7)]
    pool.shutdown.assert_not_called()


def test_empty_batch():
    pool = Mock()
    assert collect(pool, str, []) == []
    pool.submit.assert_not_called()


def test_process_result_and_worker_failure_leave_pool_usable():
    with ProcessPoolExecutor(max_workers=1, mp_context=get_context("spawn")) as pool:
        assert collect(pool, abs, [-2, 0, -1]) == [2, 0, 1]
        with pytest.raises(ValueError):
            collect(pool, int, ["4", "bad"])
        assert pool.submit(int, "5").result() == 5
