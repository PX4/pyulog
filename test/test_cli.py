'''
Test command line tools
'''

import csv
import sys
import os
import inspect
import unittest
import tempfile
from unittest.mock import patch

from ddt import ddt, data
import numpy as np

from pyulog import ULog, ulog2csv, info, params, messages, extract_gps_dump

try:
    from StringIO import StringIO
except ImportError:
    from io import StringIO

TEST_PATH = os.path.dirname(os.path.abspath(
    inspect.getfile(inspect.currentframe())))

@ddt
class TestCommandLineTools(unittest.TestCase):
    """
    Test command line tools.
    """

    def run_against_file(self, expected_output_file, test):
        """
        run a test and compare the output against an expected file
        """
        saved_stdout = sys.stdout
        with open(expected_output_file, 'r', encoding='utf8') as file_handle:
            expected_output = file_handle.read().strip()
            output = None
            try:
                out = StringIO()
                sys.stdout = out
                test()
                output = out.getvalue().strip()
                assert output == expected_output
            finally:
                if output is not None:
                    sys.stdout = saved_stdout
                    print("Got output:")
                    print(output)
                    print("\nExpected output:")
                    print(expected_output)

    @data('sample')
    def test_ulog2csv(self, test_case):
        """
        Test that 'ulog2csv' runs without error.
        """

        tmpdir = tempfile.gettempdir()
        print('writing files to ', tmpdir)
        ulog_file_name = os.path.join(TEST_PATH, test_case+'.ulg')
        included_messages = []
        output=tmpdir
        delimiter=','
        time_s = 0
        time_e = 0
        ulog2csv.convert_ulog2csv(ulog_file_name,
                                  included_messages,
                                  output,
                                  delimiter,
                                  time_s,
                                  time_e)

    @data('sample')
    def test_ulog2csv_time_range(self, test_case):
        """
        Test 'ulog2csv' with start and end times that are outside of the data of a topic.
        """
        ulog_file_name = os.path.join(TEST_PATH, test_case+'.ulg')
        # vehicle_attitude has data from 112s to 181s, all of commander_state is at 2s
        messages_str = 'commander_state,vehicle_attitude'

        def convert(time_s, time_e):
            """ Convert the log and get the lines of the CSV file of each message """
            lines = {}
            with tempfile.TemporaryDirectory() as tmpdir:
                ulog2csv.convert_ulog2csv(ulog_file_name, messages_str, tmpdir, ',',
                                          time_s, time_e)
                for message in messages_str.split(','):
                    csv_file_name = os.path.join(tmpdir, test_case+'_'+message+'_0.csv')
                    with open(csv_file_name, 'r', encoding='utf8') as file_handle:
                        lines[message] = file_handle.read().splitlines()
            return lines

        all_lines = convert(0, 0)
        # a time range within, partly after, after and before the data, a reversed one,
        # and only a start or only an end time
        for time_s, time_e in [(120, 150), (120, 200), (200, 300), (1, 2), (150, 120),
                               (200, None), (None, 200)]:
            lines = convert(time_s, time_e)
            for message, (header, *rows) in all_lines.items():
                expected_rows = [row for row in rows
                                 if (not time_s or int(row.split(',')[0]) >= time_s * 1e6)
                                 and (not time_e or int(row.split(',')[0]) < time_e * 1e6)]
                assert lines[message] == [header] + expected_rows

    @data('a,b', '"a"', 'a\nb', 'a\rb', '\u00e9')
    def test_ulog2csv_string(self, callsign):
        """
        Test that 'ulog2csv' writes strings so that a CSV reader gets them back unchanged.
        """
        ulog = ULog(os.path.join(TEST_PATH, 'sample_px4_events.ulg'), ['transponder_report'])
        columns = ulog.get_dataset('transponder_report').data
        for i, character in enumerate(callsign.encode().ljust(9, b'\0')):
            columns[f'callsign[{i}]'] = np.array([character], dtype=np.uint8).view(np.int8)

        with tempfile.TemporaryDirectory() as tmpdir:
            with patch('pyulog.ulog2csv.ULog', return_value=ulog):
                ulog2csv.convert_ulog2csv('test.ulg', None, tmpdir, ',', None, None)
            csv_file_name = os.path.join(tmpdir, 'test_transponder_report_0.csv')
            with open(csv_file_name, 'r', encoding='utf8', newline='') as file_handle:
                header, row = csv.reader(file_handle)
        assert len(row) == len(header)
        assert row[header.index('callsign')] == callsign

    @data('sample', 'sample_appended', 'sample_appended_multiple')
    def test_pyulog_info_cli(self, test_case):
        """
        Test that the output of 'ulog_info' on sample logs match previously generated results.
        """
        sys.argv = [
            '',
            os.path.join(TEST_PATH, test_case+'.ulg'),
            '-v'
        ]
        self.run_against_file(
                os.path.join(TEST_PATH, test_case+'_info.txt'), info.main)

    @unittest.skip("no gps data in log file")
    def test_extract_gps_dump_cli(self):
        """
        Test that the output of 'ulog_extract_gps_dump' on sample logs match previously generated
        results.
        """
        sys.argv = [
            '',
            os.path.join(TEST_PATH, 'sample.ulg')
        ]
        extract_gps_dump.main()

    @data('sample', 'sample_appended', 'sample_px4_events')
    def test_messages_cli(self, test_case):
        """
        Test that the output of 'ulog_messages' on sample logs match previously generated results.
        """
        sys.argv = [
            '',
            os.path.join(TEST_PATH, test_case+'.ulg')
        ]
        self.run_against_file(
                os.path.join(TEST_PATH, test_case+'_messages.txt'), messages.main)

    @data('sample', 'sample_appended')
    def test_params_cli(self, test_case):
        """
        Test that 'ulog_params' runs without error.
        """
        sys.argv = [
            '',
            os.path.join(TEST_PATH, test_case+'.ulg')
        ]
        params.main()


# vim: set et fenc=utf-8 ft=python ff=unix sts=4 sw=4 ts=4
