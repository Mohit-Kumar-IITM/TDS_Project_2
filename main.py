import subprocess
import agents
import json
from fastapi import FastAPI,File, UploadFile            # type: ignore
from fastapi.middleware.cors import CORSMiddleware        # type: ignore
from fastapi.responses import JSONResponse              # type: ignore
app = FastAPI()   

app.add_middleware(CORSMiddleware, allow_origins=["*"]) # Allow GET requests from all origins
# Or, provide more granular control:
app.add_middleware(
    CORSMiddleware, 
    allow_origins=["*"],  # Allow a specific domain
    allow_credentials=True,  # Allow cookies
    allow_methods=["*"],  # Allow specific methods
    allow_headers=["*"],  # Allow all headers
)

def solve_question(question):
    agent = agents.Agents()

    # Step 1: Break down the task
    task = agent.breakdown_task(question)
    print("task breakdown done\n")

    # Step 2: Get scraping code
    scraping_code = agent.scrappe_data(task)
    print("Scraping Code:", scraping_code)

    # Step 3: Run scraper if needed
    if scraping_code.strip() != 'None':
        website_code = subprocess.run(
            ["python3", "-c", scraping_code],
            capture_output=True,
            text=True
        ).stdout
    else:
        print("No scraping required for this task.")
        website_code = None

    print("Website Code:", "Provided" if website_code else "None")

    # Step 4: Generate main solution code
    code = agent.generate_code(task, website_code)

    # Step 5: Test generated code and fix if errors occur
    error = subprocess.run(
        ["python3", "-c", code],
        capture_output=True,
        text=True
    ).stderr

    if error.strip():
        print("Error encountered:", error)
        code = agent.solve_the_error(code, error)

    # Step 6: Save final working code to file
    with open("test.py", "w") as file:
        file.write(code)

    # Step 7: Run final code and capture answers
    answers_raw = subprocess.run(
        ["python3", "test.py"],  # Run file instead of -c for better debugging
        capture_output=True,
        text=True
    ).stdout

    answers = json.loads(answers_raw)
    return answers

@app.get("/")
def read_root():
    return {"message": "Data Analyst Agent is running."}

@app.post("/api/")
async def upload_file(file: UploadFile = File(...)):
  content = await file.read()
  text = content.decode("utf-8")  # assuming it's a text file
  answers = solve_question(text)
  return answers

if __name__ == "__main__":
    import uvicorn #type: ignore
    uvicorn.run(app)