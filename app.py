from flask import Flask, render_template, request
import pickle
import numpy as np
import pandas as pd
import os
import requests

app = Flask(__name__)

# ---------- CONFIG (TMDB for posters) ----------
# Directly put your TMDB API key here
TMDB_API_KEY = "8265bd1679663a7ea12ac168da84d2e8"

# If later you want to use environment variable instead, use this:
# TMDB_API_KEY = os.environ.get("TMDB_API_KEY")

TMDB_DETAILS_URL = "https://api.themoviedb.org/3/movie/{8265bd1679663a7ea12ac168da84d2e8}"
TMDB_IMAGE_BASE = "https://image.tmdb.org/t/p/w500"
FALLBACK_POSTER = "https://via.placeholder.com/342x513?text=No+Poster"

# ---------- LOAD DATA ----------
with open("movie_list.pkl", "rb") as f:
    movies = pickle.load(f)

# Uncomment this line only for debugging
# print(movies.head())

with open("similarity.pkl", "rb") as f:
    similarity = pickle.load(f)

# Ensure similarity is numpy array
similarity = np.array(similarity)

# Get movie titles list for dropdown
movie_titles = movies["title"].values


# ---------- HELPER: Fetch poster from TMDB ----------
def fetch_poster(movie_id):
    # if API key missing, return placeholder
    if not TMDB_API_KEY:
        print("No TMDB API key found")
        return FALLBACK_POSTER

    try:
        url = TMDB_DETAILS_URL.format(movie_id)
        params = {"api_key": TMDB_API_KEY, "language": "en-US"}
        response = requests.get(url, params=params, timeout=5)
        response.raise_for_status()
        data = response.json()
        poster_path = data.get("poster_path")
        print("movie_id:", movie_id, "poster_path:", poster_path)  # debug

        if poster_path:
            return TMDB_IMAGE_BASE + poster_path
        return FALLBACK_POSTER
    except Exception as e:
        print("Error fetching poster:", e)
        return FALLBACK_POSTER


# ---------- HELPER: Recommend movies ----------
def recommend(movie_title, top_k=5, with_posters=True):
    if movie_title not in movies["title"].values:
        return [], []

    # index of selected movie
    idx = movies[movies["title"] == movie_title].index[0]

    # similarity scores for that movie
    distances = list(enumerate(similarity[idx]))
    distances = sorted(distances, reverse=True, key=lambda x: x[1])[1: top_k + 1]

    recommended_titles = []
    recommended_posters = []

    for i, score in distances:
        title = movies.iloc[i]["title"]
        recommended_titles.append(title)

        if with_posters:
            movie_id = movies.iloc[i]["movie_id"]  # we know this column exists
            poster_url = fetch_poster(movie_id)
            recommended_posters.append(poster_url)

    if not with_posters:
        return recommended_titles, []

    return recommended_titles, recommended_posters


# ---------- ROUTES ----------
@app.route("/", methods=["GET", "POST"])
def index():
    selected_movie = None
    recommendations = []
    posters = []

    if request.method == "POST":
        selected_movie = request.form.get("movie_name")
        if selected_movie:
            recommendations, posters = recommend(
                selected_movie, top_k=5, with_posters=True
            )

    # make list of (title, poster) pairs for template
    pairs = list(zip(recommendations, posters))

    return render_template(
        "index.html",
        movie_titles=movie_titles,
        selected_movie=selected_movie,
        pairs=pairs,
    )


if __name__ == "__main__":
    app.run(debug=True)
