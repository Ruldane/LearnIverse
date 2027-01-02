"""The program that the server starts, on an invented web: python -m tests.invented, in an empty folder."""

from fetcher.visit import main
from tests.site import drips, invented, says

if __name__ == "__main__":
    with invented() as site:
        rules = says(b"User-agent: *\nDisallow: /people", "text/plain")
        site.pages = {"/": says(), "/people": says(), "/slow": drips(60), "/robots.txt": rules}
        site.names = {"inside.example": [["10.0.0.1"]]}
        main(site.ways)
