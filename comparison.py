# SPDX-FileCopyrightText: 2025 Gabriel Moyano <mochex@moyano.pro>
#
# SPDX-License-Identifier: MPL-2.0

import argparse
import yaml

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compare the stats of the executed tasks in ArduPilot/ArduCopter."
    )
    parser.add_argument(
        "original_stats",
        type=open,
        help="Path to the file containing the original stats.",
    )
    parser.add_argument(
        "new_stats", type=open, help="Path to the file containing the new stats."
    )
    parser.add_argument(
        "-i", action=argparse.BooleanOptionalAction, help="Show improvements."
    )
    parser.add_argument(
        "-s", action=argparse.BooleanOptionalAction, help="Show setbacks."
    )
    args = parser.parse_args()

    original_stats = yaml.safe_load(args.original_stats)
    new_stats = yaml.safe_load(args.new_stats)
    if len(original_stats) != len(new_stats):
        exit("The files contain a different number of tasks.")

    # Comparing stats:
    # The variables of each task are compared.
    # When a new variable is smaller than the original `improvements` is increased.
    # When a new variable is larger than the original `setbacks` is increased.
    # Therefore, a task can have an improvement in one variable and also a setback in other one.
    # Note: Consider that there are variables which don't change (e.g. priority and rate).
    # Those don't modify the stats because it is assumed that they haven't changed.
    improvements = 0
    setbacks = 0
    improved_tasks = 0
    worsened_tasks = 0

    for k, v in original_stats.items():
        task_improvements = 0
        for i, j in v.items():
            if j > new_stats[k][i]:
                improvements += 1
                task_improvements += 1

                if args.i:
                    print("[+] {} {} {}(old) {}(new)".format(k, i, j, new_stats[k][i]))
            if j < new_stats[k][i]:
                setbacks += 1
                task_improvements -= 1

                if args.s:
                    print("[-] {} {} {}(old) {}(new)".format(k, i, j, new_stats[k][i]))
        if task_improvements > 0:
            # There were more improvements than setbacks for the task
            improved_tasks += 1
        if task_improvements < 0:
            worsened_tasks += 1

    print(
        "Improvements {}, Setbacks {}, Improved tasks {}({:.2f}%), Worsened tasks {}({:.2f}%), Global improvements {:.2f}%, out of {} tasks".format(
            improvements,
            setbacks,
            improved_tasks,
            improved_tasks / len(original_stats) * 100,
            worsened_tasks,
            worsened_tasks / len(original_stats) * 100,
            (improved_tasks - worsened_tasks) / len(original_stats) * 100,
            len(original_stats),
        )
    )
