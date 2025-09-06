# SPDX-FileCopyrightText: 2025 Gabriel Moyano <mochex@moyano.pro>
#
# SPDX-License-Identifier: MPL-2.0

import argparse
import re
import yaml
from pathlib import Path


class Task:
    def __init__(self, rate, execution_promise, priority):
        self.rate = rate  # in Herz
        self.execution_promise = execution_promise  # in µs
        self.priority = (
            priority  # [0-255] the lower the number, the higher the priority
        )


class TaskMeasurements:
    def __init__(
        self, min_execution, max_execution, avg_execution, overruns, slips, utilization
    ):
        self.min_execution = min_execution
        self.max_execution = max_execution
        self.avg_execution = avg_execution
        self.overruns = overruns
        self.slips = slips
        self.utilization = utilization


# Regural expressions
sched_task_class = re.compile(
    r"SCHED_TASK_CLASS\((\w+),\s+\(*\w*\**\)*&\w+.\w+.*\w*,\s+(\w+),\s+(\d+),\s+(\d+),\s+(\d+)\)"
)
fast_task_class = re.compile(r"FAST_TASK_CLASS\((\w+),\s+&\w+.\w+,\s+(\w+)\)")
sched_task = re.compile(r"SCHED_TASK\((\w+),\s*(\d+),\s+(\d+),\s+(\d+)\)")
float_sched_task = re.compile(r"SCHED_TASK\((\w+),\s+(\d+.\d+),\s+(\d+),\s+(\d+)\)")
loop_sched_task = re.compile(r"SCHED_TASK\((\w+),\s+LOOP_RATE,\s+(\d+),\s+(\d+)\)")
fast_task = re.compile(r"FAST_TASK\((\w+)\)")
float_sched_task_class = re.compile(
    r"SCHED_TASK_CLASS\((\w+),\s+&\w+.\w+,\s+(\w+),\s+(\d+.\d+),\s+(\d+),\s+(\d+)\)"
)
task_measurement = re.compile(
    r"(\w+::\w+)\**\s+MIN=\s*(\d+)\sMAX=\s*(\d+)\sAVG=\s*(\d+)\sOVR=\s*(\d+)\sSLP=\s*(\d+),\sTOT=\s*(\d+.\d+)%"
)


# Checking function for creating a Task if there is a match
def check_sched_task_class(line):
    match = sched_task_class.search(line)
    if match is not None:
        return {
            match[1] + "::" + match[2]: Task(
                int(match[3]), int(match[4]), int(match[5])
            ).__dict__
        }
    return None


def check_fast_task_class(line):
    match = fast_task_class.search(line)
    if match is not None:
        return {match[1] + "::" + match[2]: Task(0, 0, 0).__dict__}
    return None


def check_vehicle_sched_task(line):
    match = sched_task.search(line)
    if match is not None:
        return {
            "AP_Vehicle::" + match[1]: Task(
                int(match[2]), int(match[3]), int(match[4])
            ).__dict__
        }
    return None


def check_float_vehicle_sched_task(line):
    match = float_sched_task.search(line)
    if match is not None:
        return {
            "AP_Vehicle::" + match[1]: Task(
                float(match[2]), int(match[3]), int(match[4])
            ).__dict__
        }
    return None


def check_loop_vehicle_sched_task(line):
    match = loop_sched_task.search(line)
    if match is not None:
        # The rate wasn't found but a macro was found instead. Assuming the rate is 400Hz
        return {
            "AP_Vehicle::" + match[1]: Task(400, int(match[2]), int(match[3])).__dict__
        }
    return None


def check_fast_task(line):
    match = fast_task.search(line)
    if match is not None:
        return {"Copter::" + match[1]: Task(0, 0, 0).__dict__}
    return None


def check_copter_sched_task(line):
    match = sched_task.search(line)
    if match is not None:
        return {
            "Copter::" + match[1]: Task(
                int(match[2]), int(match[3]), int(match[4])
            ).__dict__
        }
    return None


def check_float_sched_task_class(line):
    match = float_sched_task_class.search(line)
    if match is not None:
        return {
            match[1] + "::" + match[2]: Task(
                float(match[3]), int(match[4]), int(match[5])
            ).__dict__
        }
    return None


def check_loop_copter_sched_task(line):
    match = loop_sched_task.search(line)
    if match is not None:
        # The rate wasn't found but a macro was found instead. Assuming the rate is 400Hz
        return {"Copter::" + match[1]: Task(400, int(match[2]), int(match[3])).__dict__}
    return None


def check_float_copter_sched_task(line):
    match = float_sched_task.search(line)
    if match is not None:
        return {
            "Copter::" + match[1]: Task(
                float(match[2]), int(match[3]), int(match[4])
            ).__dict__
        }
    return None


# Functions for iterating over the files
def look_lines_in_file(line_checks, file):
    tasks = {}
    with open(file) as f:
        for line in f:
            for check in line_checks:
                maybe_task = check(line)
                if maybe_task is not None:
                    tasks.update(maybe_task)
                    break
    return tasks


def parse_vehicle_tasks(vehicle_file):
    line_checks = [
        check_sched_task_class,
        check_vehicle_sched_task,
        check_float_vehicle_sched_task,
        check_loop_vehicle_sched_task,
        check_fast_task_class,
    ]
    return look_lines_in_file(line_checks, vehicle_file)


def parse_copter_tasks(copter_file):
    line_checks = [
        check_fast_task,
        check_fast_task_class,
        check_copter_sched_task,
        check_sched_task_class,
        check_float_sched_task_class,
        check_loop_copter_sched_task,
        check_float_copter_sched_task,
    ]
    return look_lines_in_file(line_checks, copter_file)


def create_key_map(code_tasks):
    # Tasks in task.txt have their names truncated to 32 characters.
    # The map created here helps for "translation"
    key_map = {}
    for i in code_tasks:
        key_map[i[:32]] = i
    return key_map


def parse_running_tasks(file):
    tasks = {}
    with file as f:
        for line in f:
            match = task_measurement.search(line)
            if match is not None:
                task = {
                    match[1]: TaskMeasurements(
                        int(match[2]),
                        int(match[3]),
                        int(match[4]),
                        int(match[5]),
                        int(match[6]),
                        float(match[7]),
                    ).__dict__
                }
                tasks.update(task)
    return tasks


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Summarize the properties of executed tasks in ArduPilot/ArduCopter."
    )
    parser.add_argument("ardupilot", type=Path, help="Path where ArduPilot is located.")
    parser.add_argument("tasks", type=open, help="Path where tasks.txt is located.")
    args = parser.parse_args()

    if not args.ardupilot.exists():
        print("Path for ardupilot doesn't exists.")
        exit
    copter_file = args.ardupilot.joinpath("ArduCopter").joinpath("Copter.cpp")
    vehicle_file = (
        args.ardupilot.joinpath("libraries")
        .joinpath("AP_Vehicle")
        .joinpath("AP_Vehicle.cpp")
    )

    # Parsing files
    code_tasks = parse_vehicle_tasks(vehicle_file)
    code_tasks.update(parse_copter_tasks(copter_file))
    key_map = create_key_map(code_tasks)
    running_tasks = parse_running_tasks(args.tasks)

    # Summary creation
    tasks_info = {}
    for k, i in running_tasks.items():
        task_name = key_map[k]
        info = code_tasks[task_name]
        info.update(running_tasks[k])
        tasks_info[task_name] = info

    # Saving results
    output_file = Path(args.tasks.name).stem + "_prop.yaml"
    with open(output_file, "w") as f:
        yaml.dump(tasks_info, f, default_flow_style=False)
