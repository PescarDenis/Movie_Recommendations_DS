import subprocess
from database.init_db import init_db
from dotenv import load_dotenv

#load vars from the .env file
load_dotenv()

def run_services():
    print("Initializing Database")
    init_db()
    print("Starting Distributed System Services")
    processes = []
    try:
        #start all 3 services using fastapi dev.
        processes.append(subprocess.Popen(["fastapi", "dev", "servicies/Recommendation_Service.py", "--port", "8002"]))
        processes.append(subprocess.Popen(["fastapi", "dev", "servicies/Movie_Service.py", "--port", "8001"]))
        processes.append(subprocess.Popen(["fastapi", "dev", "servicies/API_Gateway.py", "--port", "8000"]))
        #keep the process running unitl we exit
        for p in processes:
            p.wait()
            
    except KeyboardInterrupt:
        print("\nShutting down all services")
        for p in processes:
            p.terminate()

if __name__ == "__main__":
    run_services()
