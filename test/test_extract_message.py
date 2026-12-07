'''
Test extract_message module
'''

import os
import inspect
import unittest

from ddt import ddt, data
import numpy as np

from pyulog.extract_message import extract_message, time_to_index

TEST_PATH = os.path.dirname(os.path.abspath(
    inspect.getfile(inspect.currentframe())))

@ddt
class TestExtractMessage(unittest.TestCase):
    """
    Test extract_message module.
    """

    @data('sample')
    def test_extract_message(self, test_case):
        """
        Test that extract_message module runs without error.
        """

        ulog_file_name = os.path.join(TEST_PATH, test_case+'.ulg')
        message = "actuator_controls_0"
        time_s = None
        time_e = None
        extract_message(ulog_file_name,
                        message,
                        time_s,
                        time_e)

    @data('sample')
    def test_extract_message_time_range(self, test_case):
        """
        Test extract_message with start and end times that are outside of the data.
        """

        ulog_file_name = os.path.join(TEST_PATH, test_case+'.ulg')
        message = "vehicle_attitude"  # has data from 112s to 181s
        all_timestamps = [value['timestamp'] for value in extract_message(ulog_file_name, message)]

        # a time range within, partly after, after and before the data, a reversed one,
        # and only a start or only an end time
        for time_s, time_e in [(120, 150), (120, 200), (200, 300), (1, 2), (150, 120),
                               (200, None), (None, 200)]:
            values = extract_message(ulog_file_name, message, time_s, time_e)
            expected_timestamps = [timestamp for timestamp in all_timestamps
                                   if (not time_s or timestamp >= time_s * 1e6)
                                   and (not time_e or timestamp < time_e * 1e6)]
            assert [value['timestamp'] for value in values] == expected_timestamps

    def test_time_to_index(self):
        """
        Test the row index of times at and outside of the data.
        """
        timestamps = np.array([2000000, 4000000, 4000000, 6000000], dtype=np.uint64)
        # time in seconds and the index of the first data point at or after it
        for time_sec, index in [(1, 0), (2, 0), (3, 1), (4, 1), (5, 3), (6, 3), (7, 4)]:
            assert time_to_index(timestamps, time_sec) == index
        assert time_to_index(timestamps[:0], 1) == 0  # no data
        # unordered timestamps: still the first data point at or after the time
        unordered = np.array([4000000, 2000000, 6000000], dtype=np.uint64)
        assert time_to_index(unordered, 3) == 0

# vim: set et fenc=utf-8 ft=python ff=unix sts=4 sw=4 ts=4
