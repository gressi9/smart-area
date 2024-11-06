from typing import Dict

class Helper():
    def __init__(self, filepaths: Dict[str, str]):
        self.filepaths = filepaths
            
    def query_yes_no1(self, question: str):
        valid = {"yes": True, "y": True, "Yes": True, "Y": True, "ye": True, "no": False, "n": False, "No": False, "N": False}
        prompt = " [y/n] "

        while True:
            print(question + prompt)
            choice = input().lower()
            if choice in valid:
                print(valid[choice])
                return valid[choice]
            else:
                print("Please respond with 'yes' or 'no' " "(or 'y' or 'n').\n")
        

            

 