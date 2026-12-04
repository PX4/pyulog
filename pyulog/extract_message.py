"""
Extract values from a ULog file message to use in scripting
"""

from typing import List

import numpy as np

from .core import ULog


def time_to_index(timestamps: np.ndarray, time_sec: int) -> int:
    """ Get the index of the first data point at or after a time in seconds
    (the number of data points if there is none) """
    indices = np.where(timestamps >= time_sec * 1e6)[0]
    return int(indices[0]) if len(indices) > 0 else len(timestamps)


def extract_message(ulog_file_name: str, message: str,
                    time_s: "int | None" = None, time_e: "int | None" = None,
                    disable_str_exceptions: bool = False) -> List[dict]:
    """
    Extract values from a ULog file

    :param ulog_file_name: (str) The ULog filename to open and read
    :param message: (str) A ULog message to return values from
    :param time_s: (int) Offset time for conversion in seconds
    :param time_e: (int) Limit until time for conversion in seconds

    :return: (List[dict]) A list of each record from the ULog as key-value pairs
    """

    if not isinstance(message, str):
        raise AttributeError("Must provide a message to pull from ULog file")

    ulog = ULog(ulog_file_name, message, disable_str_exceptions)

    try:
        data = ulog.get_dataset(message)
    except Exception as exc:
        raise AttributeError("Provided message is not in the ULog file") from exc

    values = []

    # use same field order as in the log, except for the timestamp
    data_keys = [f.field_name for f in data.field_data]
    data_keys.remove('timestamp')
    data_keys.insert(0, 'timestamp')  # we want timestamp at first position

    #get the index for row where timestamp exceeds or equals the required value
    time_s_i = time_to_index(data.data['timestamp'], time_s) \
            if time_s else 0
    #get the index for row upto the timestamp of the required value
    time_e_i = time_to_index(data.data['timestamp'], time_e) \
            if time_e else len(data.data['timestamp'])

    # write the data
    for i in range(time_s_i, time_e_i):
        row = {}
        for key in data_keys:
            row[key] = data.data[key][i]
        values.append(row)

    return values
