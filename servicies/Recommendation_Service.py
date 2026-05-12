import os
import random
import asyncio
from fastapi import FastAPI, HTTPException
from database.init_db import get_db_connection

app = FastAPI(title="Recommendation Service")

@app.get("/recommendations/{movie_id}")
async def get_recommendations(movie_id: int):
    #handle chaos mode
    chaos_mode_env = os.getenv("CHAOS_MODE")
    if chaos_mode_env == "1":
        chaos_mode = True
    else:
        chaos_mode = False
    if chaos_mode:
        rand_val = random.random() #generate a random value in the interval 0-1
        # 20 chance of 503 error
        if rand_val < 0.20:
            raise HTTPException(status_code=503, detail="Simulated Partial Failure: Recommendation Service Unavailable")
        # 30 chance of high latency between [0.2 and 0.5]
        elif rand_val < 0.50:
            delay = random.uniform(3.0, 10.0)
            await asyncio.sleep(delay)#delay for that time being

    conn = get_db_connection()
    cursor = conn.cursor()
    #find the target movie genre
    cursor.execute("SELECT genre FROM movies WHERE id = ?", (movie_id,))
    row = cursor.fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="Movie not found")
    genre = row["genre"]
    # Fetch up to 5 OTHER movies with the same genre
    cursor.execute("SELECT id, title, genre FROM movies WHERE genre = ? AND id != ? LIMIT 5",(genre, movie_id))
    recommendation_rows = cursor.fetchall()
    conn.close()
    #convert rows to a simple list of dicts
    recommendations = [dict(r) for r in recommendation_rows]
    return {
        "movie_id": movie_id,
        "recommendations": recommendations
    }
