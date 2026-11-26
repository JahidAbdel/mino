import re
from pypdf import PdfReader
import json
import ollama

PDF_PATH = "data/Reglement etude bachelor.pdf"


def extract_text(path: str) -> str:
    """Reads the PDF and returns its whole text as one string."""
    reader = PdfReader(path)
    pages_text = []

    # Extract the text of each page, then join the pages with a line break
    for page in reader.pages:
        pages_text.append(page.extract_text())
    final_text = "\n".join(pages_text)
    return final_text


def split_articles(text: str) -> list[dict]:
    """Splits the regulation text into a list of articles (one dict per article).

    Each article is a dict with the keys: chapter, number, title, text.
    """
    articles = []
    current = None  
    chapter = "" 

    # Read the text line by line and decide what each line is
    for line in text.split("\n"):

        # 1. Page footer ("13 juillet 2017 Page x sur 10"): skip it
        if "13 juillet 2017" in line:
            continue

        # 2. Chapter line (Roman numeral, optional dot, space): remember it, skip it
        elif re.match(r"^[IVX]+\.?\s", line):
            chapter = line.strip()
            continue

        # 3. Article heading ("ARTICLE 7 TITLE"): save the previous article, start a new one
        elif line.startswith("ARTICLE"):
            if current is not None:
                articles.append(current)
            parts = line.split(" ", 2)  # ["ARTICLE", "7", "TITLE"]
            current = {
                "chapter": chapter,
                "number": parts[1],
                "title": parts[2].strip(),
                "text": "",
            }

        # 4. Normal line: add it to the current article's text
        elif current is not None:
            current["text"] += line + "\n"

    # 5. The last article has no next heading, so save it after the loop
    if current is not None:
        articles.append(current)
    return articles


def build_embeddings(articles: list[dict]) -> list[dict] :  
    """Add an embedding vector to each article, save them in a json file"""  
    content = []
    for article in articles :
        content.append(f"{article['chapter']} - Article {article['number']} - {article['title']} - {article['text']}")

    response = ollama.embed(model="nomic-embed-text", input=content)

    for i in range (len(articles)) : 
        vector = response.embeddings[i]
        articles[i]["vector"] = vector
      
          
    with open("data/embeddings.json", "w", encoding="utf-8") as file:
        json.dump(articles, file, indent=4, ensure_ascii=False)

    return articles 


if __name__ == "__main__":
    text = extract_text(PDF_PATH)
    articles = split_articles(text)
    embeddings = build_embeddings(articles)

    print(f"Number of articles: {len(articles)}")
    # Regression test: this regulation has 28 articles
    assert len(articles) == 28, "Splitting did not find 28 articles"
    for article in embeddings :
        assert len(article["vector"]) == 768
    





