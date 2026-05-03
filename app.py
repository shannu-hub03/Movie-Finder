from flask import Flask, render_template, request
import requests
import time
import os
from dotenv import load_dotenv

# 🔐 Load .env file
load_dotenv()

app = Flask(__name__)

# 🔑 Get API key from .env
API_KEY = os.getenv("TMDB_API_KEY")

BASE_URL = "https://api.themoviedb.org/3"
IMAGE_BASE = "https://image.tmdb.org/t/p/w500"


# 🔁 SAFE REQUEST (prevents crashes)
def safe_request(url, params):
    for i in range(3):
        try:
            res = requests.get(url, params=params, timeout=10)
            res.raise_for_status()
            return res.json()
        except requests.exceptions.RequestException as e:
            print(f"Retry {i+1} failed:", e)
            time.sleep(1)

    return {"results": [], "total_pages": 1}


# 🏠 HOME
@app.route('/')
def home():
    return render_template('index.html')


# 🔍 SEARCH
@app.route('/search')
def search():
    query = request.args.get("q", "")
    page = int(request.args.get("page", 1))

    params = {
        "api_key": API_KEY,
        "query": query,
        "page": page
    }

    data = safe_request(f"{BASE_URL}/search/movie", params)

    movies = []
    for m in data.get("results", []):
        if not m.get("poster_path"):
            continue

        movies.append({
            "id": m.get("id"),
            "name": m.get("title"),
            "rating": m.get("vote_average", 0),
            "img": IMAGE_BASE + m["poster_path"]
        })

    return render_template("movies.html",
                           movies=movies,
                           page=page,
                           total_pages=data.get("total_pages", 1),
                           language="search",
                           category=query)


# 🎬 CATEGORY
@app.route('/<language>')
def category(language):
    return render_template("category.html", language=language)


# 🎥 MOVIES (WITH TELUGU FIX + FALLBACK)
@app.route('/<language>/<category>')
def movies(language, category):

    page = int(request.args.get("page", 1))

    genre_map = {
        "action": 28,
        "comedy": 35,
        "horror": 27
    }

    genre_id = genre_map.get(category.lower(), 28)

    # 🎯 Try language filter
    params = {
        "api_key": API_KEY,
        "with_genres": genre_id,
        "page": page,
        "sort_by": "popularity.desc",
        "vote_count.gte": 10,
        "with_original_language": language
    }

    data = safe_request(f"{BASE_URL}/discover/movie", params)

    fallback = False

    # 🔁 If no movies → fallback to India
    if not data.get("results"):
        fallback = True
        params.pop("with_original_language", None)
        params["region"] = "IN"

        data = safe_request(f"{BASE_URL}/discover/movie", params)

    movies = []
    for m in data.get("results", []):
        if not m.get("poster_path"):
            continue

        movies.append({
            "id": m.get("id"),
            "name": m.get("title"),
            "rating": m.get("vote_average", 0),
            "img": IMAGE_BASE + m["poster_path"]
        })

    return render_template("movies.html",
                           movies=movies,
                           page=page,
                           total_pages=data.get("total_pages", 1),
                           language=language,
                           category=category,
                           fallback=fallback)


# 🎬 MOVIE DETAILS
@app.route('/movie/<int:movie_id>')
def movie_details(movie_id):

    params = {"api_key": API_KEY}

    movie = safe_request(f"{BASE_URL}/movie/{movie_id}", params)

    if not movie or movie.get("success") == False:
        return render_template("details.html", movie=None, trailer=None)

    video_data = safe_request(f"{BASE_URL}/movie/{movie_id}/videos", params)

    trailer_key = None
    for v in video_data.get("results", []):
        if v.get("type") == "Trailer" and v.get("site") == "YouTube":
            trailer_key = v.get("key")
            break

    trailer = f"https://www.youtube.com/watch?v={trailer_key}" if trailer_key else None

    return render_template("details.html", movie=movie, trailer=trailer)


# 🚀 RUN
if __name__ == "__main__":
    app.run(debug=True, port=5001)