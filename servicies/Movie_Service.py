import time
import httpx
from fastapi import FastAPI, HTTPException
from database.init_db import get_db_connection

app = FastAPI(title="Movie Service")

#fallback to hardcoded top selected movies if the Recommended service is too slow or crashes
HARDCODED_TRENDING_MOVIES = [
    {"id": 123, "title": "Avengers: Endgame", "genre": "Action"},
    {"id": 124, "title": "The Godfather", "genre": "Crime"},
    {"id": 125, "title": "Spirited Away", "genre": "Animation"}
]

"""
Circuit breaker logic:
- CLOSED: The recommendation service requests are allowed to pass through normally
- OPEN: The recommendation service has failed too many times, all requests are blocked and fallback is used to prevent cascading failures.
- HALF_OPEN: The recovery timeout has passed, allow exactly ONE request to pass through to see if the recommendation service has fixed itself.
"""

#Circuit Breaker class prevents the service from repeatedly trying to call
#recommendation service that is known to be failing or timing out
class CircuitBreaker:
    def __init__(self, failure_threshold: int, recovery_timeout: float):
        self.failure_threshold = failure_threshold #how many failures before we stop trying
        self.recovery_timeout = recovery_timeout   #how many seconds to wait before trying again
        self.failure_count = 0 #count the failures
        self.state = "CLOSED"  #current state
        self.last_failure_time = None

    #called whenever a request to the Recommendation Service times out or returns an HTTP error
    def record_failure(self):
        self.failure_count += 1
        #ff we hit our threshold, we trip the circuit to OPEN
        if self.failure_count >= self.failure_threshold:
            self.state = "OPEN"
            self.last_failure_time = time.time() #get the last failure time
            print(f"Circuit Breaker tripped to OPEN. Failures: {self.failure_count}")

    #called whenever a request to the recommendation service succeeds
    def record_success(self):
        self.failure_count = 0
        self.state = "CLOSED" #reset back to normal operation
        print("Circuit Breaker reset to CLOSED.")

    #checks if we are currently allowed to make a request
    def can_request(self):
        if self.state == "CLOSED":
            #normal state, always allow requests
            return True
        if self.state == "OPEN":
            #check if enough time has passed to try again
            if time.time() - self.last_failure_time > self.recovery_timeout:
                self.state = "HALF_OPEN" # Transition to HALF_OPEN
                print("Circuit Breaker is now HALF_OPEN. Allow to make 1 request")
                return True
            return False
        #allow to make 1 request
        if self.state == "HALF_OPEN":
            return True
        return None


circuit_breaker = CircuitBreaker(failure_threshold=3, recovery_timeout=3.0)

# Get the URL of the Recommendation Service from the environment, or default to localhost:8002
RECOMMENDATION_SERVICE_URL = "http://127.0.0.1:8002"

@app.get("/movie/{movie_id}")
async def get_movie(movie_id: int):
    #fetch the movies from the actual db
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM movies WHERE id = ?", (movie_id,))
    row = cursor.fetchone()
    conn.close()

    #if the user asks for a movie ID that is not in the database, throw a 404 Not Found
    if not row:
        raise HTTPException(status_code=404, detail="Movie not found in database")
    
    #convert the database row into a Python dictionary
    movie_info = dict(row)
    #preload recommendations
    recommendations = HARDCODED_TRENDING_MOVIES
    
    #check the circuit breaker before attempting a network call
    if not circuit_breaker.can_request():
        #the circuit is OPEN do not call recommednation service
        #return the hardcoded movies
        print(f"Circuit Breaker is OPEN. Using hardcoded fallback for {movie_id}.")
        return {"movie": movie_info, "recommendations": recommendations, "status": "fallback (circuit open)", "circuit_state": circuit_breaker.state}

   #call recommendation service as the circuit is either closed or half open now
    try:
        async with httpx.AsyncClient() as client:
            #send the GET request 1.5 timeout
            target_url = f"{RECOMMENDATION_SERVICE_URL}/recommendations/{movie_id}"
            response = await client.get(target_url ,timeout=1.5)
            #throw an exception if the status code is an error (like 503)
            response.raise_for_status()

            #success request, fetch real recommendations
            recommendations = response.json().get("recommendations", [])
            #record the succes
            circuit_breaker.record_success()
            status = "success"
            
    #handle specific failures
    except httpx.TimeoutException:
        #the recommendation service took longer than 1.5 seconds.
        print(f"Request to Recommendation Service timed out. Using hardcoded movie list.")
        circuit_breaker.record_failure()
        status = "fallback (timeout)"
        
    except httpx.RequestError as e:
        # could not connect to the server
        print(f"Request error to Recommendation Service: {e}. Using hardcoded hardcoded movie list.")
        circuit_breaker.record_failure()
        status = "fallback (error)"
        
    except httpx.HTTPStatusError as e:
        print(f"HTTP error {e.response.status_code} from Recommendation Service. Using hardcoded hardcoded movie list.")
        circuit_breaker.record_failure()
        status = "fallback (http error)"

    return {
        "movie": movie_info,
        "recommendations": recommendations,
        "status": status,
        "circuit_state": circuit_breaker.state
    }
