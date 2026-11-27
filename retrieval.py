import re
from pypdf import PdfReader
import json
import ollama
import math

PDF_PATH = "data/Reglement etude bachelor.pdf"
EMBEDDINGS_PATH = "data/embeddings.json"
EMBED_MODEL = "bge-m3"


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
    response = ollama.embed(model=EMBED_MODEL, input=content)

    for i in range (len(articles)) : 
        vector = response.embeddings[i]
        articles[i]["vector"] = vector
      
          
    with open(EMBEDDINGS_PATH, "w", encoding="utf-8") as file:
        json.dump(articles, file, indent=4, ensure_ascii=False)

    return articles 


def cosine_similarity(a: list[float], b: list[float]) -> float:
    """Returns how close two vectors are (1 = same meaning)."""
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    return dot / (norm_a * norm_b)


def search(question: str, threshold: float = 0.4, top_k: int = 3) -> list[dict]:
    """Returns the articles closest to the question, best first, above the threshold."""
    with open(EMBEDDINGS_PATH, encoding="utf-8") as file:
        articles = json.load(file)
    
    question_vector = ollama.embed(model=EMBED_MODEL, input= question).embeddings[0]
    for article in articles:
        article["score"] = cosine_similarity(question_vector, article["vector"])
    articles.sort(key=lambda article: article["score"], reverse=True)
    
    best = articles[:top_k]
    results = []
    for article in best:
        if article["score"] >=  threshold :
            results.append(article)

    return results

def search_regulation(question: str) -> str:
    """Search the official UNIGE study regulation and return the relevant articles with their sources."""
    results = search(question)

    # Indice : si results est vide, renvoie une phrase qui dit qu'aucun article ne correspond
    if results == [] : 
        return ("Aucun article ne correspond")
    # (le LLM s'en servira pour dire « je ne sais pas »)

    parts = []
    for article in results:
        # Indice : une f-string avec le numéro, le titre, le chapitre et le texte de l'article,
        #          par exemple "Article 21 - ÉLIMINATION (IV. CONTRÔLE DES CONNAISSANCES)\n<texte>"
        

    # Indice : renvoie les morceaux collés avec "\n\n" entre chaque (tu connais join)

if __name__ == "__main__":
    text = extract_text(PDF_PATH)
    articles = split_articles(text)
    # Regression test: this regulation has 28 articles
    assert len(articles) == 28, "Splitting did not find 28 articles"

    # Already done once, no need to recompute every time
    # embeddings = build_embeddings(articles)

    questions = [
        "Combien de crédits faut-il pour passer en 2e année ?",
        "Combien de fois peut-on repasser un examen ?",
        "Quelle est la météo à Genève ?",
    ]
    for q in questions:
        print(f"\n{q}")
        for result in search(q, threshold=0):
            print(" ", result["number"], result["title"], round(result["score"], 3))




