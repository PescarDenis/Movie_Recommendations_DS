import sqlite3

DATABASE_URL = "./movies.db"
#simple function kept separate to connect to the database and make it accesible by["row"]
def get_db_connection():
    conn = sqlite3.connect(DATABASE_URL)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    print("Connecting to database")
    conn = sqlite3.connect(DATABASE_URL)
    cursor = conn.cursor()
    print("Creating movies table")
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS movies (
            id INTEGER PRIMARY KEY,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            genre TEXT NOT NULL
        )
    """)

    #check if we already have data
    cursor.execute("SELECT COUNT(*) FROM movies")
    count = cursor.fetchone()[0]
    if count == 0:
        print("Seeding database with movies")
        movies = [
            (1, "The Matrix", "A computer hacker learns from mysterious rebels about the true nature of his reality.", "Sci-Fi"),
            (2, "Inception", "A thief who steals corporate secrets through the use of dream-sharing technology.", "Sci-Fi"),
            (3, "Interstellar", "A team of explorers travel through a wormhole in space in an attempt to ensure humanity's survival.", "Sci-Fi"),
            (4, "Blade Runner 2049", "Young Blade Runner K's discovery of a long-buried secret leads him to track down former Blade Runner Rick Deckard.", "Sci-Fi"),
            (5, "The Dark Knight", "When the menace known as the Joker wreaks havoc and chaos on the people of Gotham.", "Action"),
            (6, "Die Hard", "An NYPD officer tries to save his wife and several others taken hostage by German terrorists.", "Action"),
            (7, "Gladiator", "A former Roman General sets out to exact vengeance against the corrupt emperor who murdered his family.", "Action"),
            (8, "Toy Story", "A cowboy doll is profoundly threatened and jealous when a new spaceman action figure supplants him as top toy.", "Animation"),
            (9, "Finding Nemo", "After his son is captured in the Great Barrier Reef and taken to Sydney, a timid clownfish sets out on a journey to bring him home.", "Animation")
        ]
        cursor.executemany( "INSERT INTO movies (id, title, description, genre) VALUES (?, ?, ?, ?)",  movies)
        conn.commit()
        print("Database seeded successfully")
    else:
        print("Database already contains data, skipping seed.")

    conn.close()