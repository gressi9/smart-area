import sys
from typing import Dict, Union

class Helper():
    def __init__(self, filepaths: Dict[str, str]):
        self.filepaths = filepaths
        #self.query_yes_no1(question="Hallo?")
            
    def query_yes_no1(self, question: str):
        valid = {"yes": True, "y": True, "ye": True, "no": False, "n": False}
        prompt = " [y/n] "

        while True:
            print(question + prompt)
            choice = input().lower()
            if choice in valid:
                return valid[choice]
            else:
                print("Please respond with 'yes' or 'no' " "(or 'y' or 'n').\n")
                
    def xy(self):
        print("hallo")
            

 