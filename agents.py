from google import genai
from dotenv import load_dotenv # type: ignore
import os
import re

load_dotenv()
gemini_api_key = os.getenv("GEMINI_API_KEY")

class Agents:
    def __init__(self):
        self.client = genai.Client(api_key=gemini_api_key)

    # Breakdown the task into smaller tasks
    def breakdown_task(self, task):
        with open("prompts/task_breakdown_prompt.txt", "r") as file:
            self.task_breakdown_prompt = file.read()
        
        self.response = self.client.models.generate_content(
            model="gemini-2.5-flash",
            contents=[task, self.task_breakdown_prompt]
        )
        return self.response.text

    # Scrape data from the website based on the task breakdown
    def scrappe_data(self, task):
        with open("prompts/scrapper_prompt.txt", "r") as file:
            self.scrapper_prompt = file.read()

        self.response = self.client.models.generate_content(
            model="gemini-2.5-flash",
            contents=[task, self.scrapper_prompt]
        )
        self.code = self.response.text
        # Remove ```python ... ``` wrappers
        self.code = re.sub(r"^```[a-zA-Z]*\n", "", self.code)
        self.code = re.sub(r"\n```$", "", self.code)
        return self.code

    # Generate code based on the task breakdown
    def generate_code(self, task, website_code=None):
        with open("prompts/code_generator_prompt.txt", "r") as file:
            self.code_generator_prompt = file.read()

        # Prepare contents list, skipping None or empty website_code
        contents_list = [task]
        if website_code:  # Only append if it's not None or empty
            contents_list.append(website_code)
        contents_list.append(self.code_generator_prompt)

        self.response = self.client.models.generate_content(
            model="gemini-2.5-pro",
            contents=contents_list
        )

        self.code = self.response.text
        # Remove ```python ... ``` wrappers
        self.code = re.sub(r"^```[a-zA-Z]*\n", "", self.code)
        self.code = re.sub(r"\n```$", "", self.code)
        return self.code

    
    # Solve the error if any
    def solve_the_error(self, code, error):
        with open("prompts/error_solver_prompt.txt", "r") as file:
            self.error_solver_prompt = file.read()

        self.response = self.client.models.generate_content(
            model="gemini-2.5-pro",
            contents=[code, error, self.error_solver_prompt]
        )
        self.code = self.response.text
        # Remove ```python ... ``` wrappers
        self.code = re.sub(r"^```[a-zA-Z]*\n", "", self.code)
        self.code = re.sub(r"\n```$", "", self.code)
        return self.code

        