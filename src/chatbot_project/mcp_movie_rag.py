from pathlib import Path

from dotenv import load_dotenv
from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
from langchain_chroma import Chroma
from langchain_community.document_loaders import CSVLoader
from langchain_openai import OpenAIEmbeddings

# absolute paths: the client decides the working directory, not you
PROJECT_ROOT = Path(__file__).resolve().parents[2]
CSV_PATH = PROJECT_ROOT / "imdb.csv"
DB_DIR = PROJECT_ROOT / "chroma_db"

load_dotenv(PROJECT_ROOT / ".env")

mcp = FastMCP("MovieRAG")


def get_vector_store() -> Chroma:
    """Open the saved index, building it only if it is empty."""
    store = Chroma(
        collection_name="imdb-collection",
        embedding_function=OpenAIEmbeddings(),
        persist_directory=str(DB_DIR),
    )
    if not store.get(limit=1)["ids"]:
        docs = CSVLoader(file_path=str(CSV_PATH), encoding="utf-8").load()
        store.add_documents(docs, ids=[str(d.metadata["row"]) for d in docs])
    return store


vector_store = get_vector_store()


@mcp.tool
def search_movies(query: str, k: int = 5) -> list[str]:
    """Search a small IMDB catalogue of movies and TV shows by meaning.

    Use this whenever the user wants something to watch or asks about a title,
    genre, plot or rating. Describe the content in the query, e.g.
    'animated family adventure'. Each result has a title, average rating,
    description and genres. k is how many results to return (1-20).
    """
    if not 1 <= k <= 20:
        raise ToolError("k must be between 1 and 20")
    docs = vector_store.max_marginal_relevance_search(query, k=k, lambda_mult=0.75)
    return [doc.page_content for doc in docs]


if __name__ == "__main__":
    mcp.run()  # stdio, so never print() in this file