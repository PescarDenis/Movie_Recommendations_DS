import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
#https://fastapi.tiangolo.com/#alternative-api-docs
"""
hhtpx -> used to make async http requests (sending a request from one service to another)
fastAPI-> lightweight framework for API calls, allow to use asyn calls
JsonResponts->return json results back to the user
"""

#create the fastAPI application for the gateway
app = FastAPI(title="API Gateway")

#address of our Movie Service
MOVIE_SERVICE_URL = "http://127.0.0.1:8001"

#define the specific route that the user will call
#create the get request and use async def because we use the Movie Service and create a http request from it
#
@app.get("/movie/{movie_id}")
async def get_movie_gateway(movie_id: int):
    target_url = f"{MOVIE_SERVICE_URL}/movie/{movie_id}"
    #open an asynchronous HTTP client session
    async with httpx.AsyncClient() as client:
        try:
            #send a get request
            response = await client.get(url=target_url,timeout=5.0)
            #take the JSON response and pass it to the user
            return JSONResponse(content=response.json(), status_code=response.status_code)
        
        #if httpx fails, Movie Serice is off,throw a 502 bad gateway err
        except httpx.RequestError as e:
            raise HTTPException(status_code=502, detail=f"Bad Gateway: Unable to reach Movie Service. Error: {str(e)}")
