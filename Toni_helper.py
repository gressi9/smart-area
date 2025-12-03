import os
import sys
from typing import Dict, Any, List

from matplotlib import pyplot as plt
import geopandas as gpd
from rasterio.plot import show
import numpy as np
import keyboard


class Helper:
    def __init__(self, filepaths: Dict[str, str]):
        self.filepaths = filepaths

    def ask(
        self, question: str, valid_list: List[str], v_name: str, silent: bool = False
    ):
        # Check that list elements in valid_list are either str or int and change int to str for answer to work
        for e in valid_list:
            if not isinstance(e, str) or isinstance(e, int):
                raise TypeError(f"List elements of valid_list have to be str or int.")
        valid_list = [str(e) for e in valid_list]

        a = input(f"{question}. Valid input: {valid_list}")

        if keyboard.is_pressed("esc"):
            print(f"\nOperation aborted by user.")
            sys.exit()

        if a in valid_list:
            if not silent:
                print(f"{a} was chosen.")
            return a
        else:
            print(
                f"Invalid Input: The variable {v_name} has to be one of {valid_list}, not {a}."
            )
            sys.exit()

    def check_input(
        self,
        input_list: List[Any],
        name: str,
        input_v: Any = None,
        question: str = None,
        ask_again: bool = False,
        include_all: bool = True,
        silent: bool = False,
        none_ok: bool = False,
        convert_to_str: bool = False,
    ):
        # If input_variable is None, ask user to choose one from input_list
        # If ask_again is True (and silent is False), ask user again after input (does not work, if silent is True)
        # If 'all' is in input_list and chosen, return all elements of input_list
        # If input_v is 'all' or contains 'all', return all elements of input_list
        answer = []
        valid_list = [str(e) for e in input_list]

        if not question:
            question = f"Which {name} do you want to choose?"

        if include_all:
            if "all" not in input_list:
                valid_list = [*valid_list, "all"]

        if not input_v and not none_ok:
            while True:
                a = self.ask(
                    question=question, valid_list=valid_list, v_name=name, silent=silent
                )

                if a == "all":
                    answer = input_list
                    break
                else:
                    answer.append(a)

                if ask_again == True:
                    a = self.ask(
                        question=f"Do you want to choose another option for {name}?",
                        valid_list=["y", "n"],
                        v_name="ask_again",
                        silent=True,
                    )
                    if a == "n":
                        break
                else:
                    break
            if convert_to_str:
                answer = self.convert_list_to_str(answer)
            return answer

        # If input_variable has a value, check, if the value is valid (in the input_list)
        else:
            if input_v is None:
                print(f"{name} is None.")
                return input_v

            if type(input_v) != list:
                input_v = [input_v]

            for i in input_v:
                if i not in valid_list:
                    print(
                        f"Invalid input: {i} is not a valid input for {name}. Input has to be one or more of: {valid_list}."
                    )
                    sys.exit()
                if "all" in input_v:
                    input_v = input_list
            if convert_to_str:
                input_v = self.convert_list_to_str(input_v)
            return input_v

    def convert_list_to_str(self, input_list: list[any]) -> str:
        if not input_list:
            raise ValueError("Cannot convert an empty list to string.")
        if len(input_list) == 1:
            return str(input_list[0])
        else:
            raise ValueError(
                f"Cannot convert input to string because its length is greater than 1."
            )

    def query_yes_no(self, question: str):
        valid = {
            "yes": True,
            "y": True,
            "Yes": True,
            "Y": True,
            "ye": True,
            "no": False,
            "n": False,
            "No": False,
            "N": False,
        }
        prompt = " [y/n] "

        while True:
            print(question + prompt)
            choice = input().lower()
            if choice in valid:
                return valid[choice]
            else:
                print("Please respond with 'yes' or 'no' " "(or 'y' or 'n').\n")

    def check_existing_directory(self, filepath: str) -> None:
        directory = os.path.dirname(filepath)
        if not os.path.exists(directory):
            try:
                os.makedirs(directory)
            except OSError as e:
                print(f"Error creating directory {directory}: {e}")
                sys.exit(1)

    def overwrite_check(self, filepath: str, silent: bool, overwrite: bool) -> bool:
        if not overwrite and os.path.isfile(filepath):
            if silent:
                print(f"Loading existing file {filepath.split('/')[-1]}...\n")
                return False
            print(f"File {filepath.split('/')[-1]} already exists")
            try:
                # Attempt to get valid user input
                user_input = input(
                    f"Do you want to overwrite the existing file {filepath.split('/')[-1]}? [y/n]"
                ).lower()
                # If user presses ESC or doesn't provide input, it will be an empty string
                if user_input == "":
                    print("\nOperation aborted by user.")
                    sys.exit()  # Exits the program
                if user_input == "n":
                    print(f"Loading existing file {filepath.split('/')[-1]}...\n")
                    return False
                elif user_input == "y":
                    print(f"File {filepath.split('/')[-1]} will be overwritten...")
                    return True
                else:
                    # If input is invalid
                    print("Invalid input. Please enter 'y' or 'n'.")
                    sys.exit()
            except KeyboardInterrupt:
                # Handle the case when the user presses ESC or interrupts input
                print("\nOperation aborted by user.")
                sys.exit()  # Exits the program
            except EOFError:
                # Handle the case of an empty input (in case ESC or similar key is pressed)
                print("\nOperation aborted by user.")
                sys.exit()  # Exits the program
        elif os.path.isfile(filepath) == False:
            print(f"File {filepath.split('/')[-1]} does not exist yet...")
        return True

    def check_substring_list(
        self, codes: List[str], paths: List[str], verbose: bool = True
    ):
        # handle empty codes list
        if not codes:
            if verbose:
                print("List check: Warning: 'codes' list is empty. Nothing to check.")
            return True, []
        # handle empty paths list
        if not paths:
            if verbose:
                print(
                    "List check: Warning: 'paths' list is empty. All codes are considered missing. Creating needed files..."
                )
            return False, codes

        # Track occurrences of each code in paths
        occurrences = {code: [path for path in paths if code in path] for code in codes}

        # Find missing codes (no occurrences)
        missing_codes = [code for code, files in occurrences.items() if not files]

        # Find duplicate paths (codes with more than one occurrence)
        duplicate_paths = [files for files in occurrences.values() if len(files) > 1]

        # Exit early if duplicates exist
        if duplicate_paths:
            if verbose:
                print(
                    f"List check: Error: Duplicate paths detected: {duplicate_paths}.\nExiting."
                )
                sys.exit()

        # Check if there are missing codes
        if missing_codes:
            if verbose:
                print(
                    f"List check: Warning: Missing codes: {missing_codes}. Creating needed files..."
                )
            return False, missing_codes

        # If no duplicates and no missing codes, all are exactly once
        if verbose:
            print(
                f"List check: All elements of 'codes' are present exactly once in 'paths'. Continuing..."
            )
        return True, []

    def quick_plot(
        self,
        type: str,
        file: Any,
        title: str,
        cmap: str = None,
        color_shape: bool = False,
        ax=None,
        exc: bool = False,
    ):
        if type == "shape":
            fig, ax = plt.subplots(figsize=(12, 8)) if ax is None else (None, ax)
            if exc:
                exc_shape = gpd.read_file(self.filepaths["exc"])
                exc_shape.plot(ax=ax, color="grey", lw=0)
            if color_shape:
                color_map = {
                    "excluded": "red",
                    "restricted": "orange",
                    "potentially free": "green",
                }
                colors = file["status"].map(color_map)
                file.plot(color=colors, lw=0, ax=ax)
            else:
                file.plot(ax=ax, lw=0)
            ax.set_title(title)
            plt.show() if fig else None
        elif type == "raster":
            plt.figure(figsize=(12, 8))
            plt.title(
                title
                + f"\nmin={np.nanmin(file).astype(float).round(2)}, max={np.nanmax(file).astype(float).round(2)}"
            )
            show(file, cmap=cmap)
        elif type not in ["shape", "raster"]:
            raise ValueError(f"Invalid type '{type}'. Expected 'shape' or 'raster'.")
