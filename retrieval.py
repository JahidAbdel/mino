# AI used as a tutor (reviewing my pseudo-code) and to format this file (comments and layout).

import re
import json
import math

import ollama
from pypdf import PdfReader

PDF_PATH = "data/Reglement etude bachelor.pdf"
EMBEDDINGS_PATH = "data/embeddings.json"
EMBED_MODEL = "bge-m3"  # multilingual model, works better than nomic-embed-text on French text


def extract_text(path: str) -> str:
    """Reads the PDF and returns its whole text as one string."""
    reader = PdfReader(path)
    pages_text = []
    for page in reader.pages:
        pages_text.append(page.extract_text())
    return "\n".join(pages_text)


def split_articles(text: str) -> list[dict]:
    """Splits the regulation text into a list of articles.

    Each article is a dict with the keys: chapter, number, title, text.
    """
    articles = []
    current = None
    chapter = ""

    for line in text.split("\n"):
        # Page footer ("13 juillet 2017 Page x sur 10")
        if "13 juillet 2017" in line:
            continue

        # Chapter line: Roman numeral, optional dot, then a space
        elif re.match(r"^[IVX]+\.?\s", line):
            chapter = line.strip()
            continue

        # Article heading ("ARTICLE 7 TITLE"): save the previous article, start a new one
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

        elif current is not None:
            current["text"] += line + "\n"

    # The last article has no next heading, so it is saved after the loop
    if current is not None:
        articles.append(current)
    return articles


def build_embeddings(articles: list[dict]) -> list[dict]:
    """Adds an embedding vector to each article and saves them in a JSON file."""
    content = []
    for article in articles:
        content.append(f"{article['chapter']} - Article {article['number']} - {article['title']} - {article['text']}")

    response = ollama.embed(model=EMBED_MODEL, input=content)
    for i in range(len(articles)):
        articles[i]["vector"] = response.embeddings[i]

    with open(EMBEDDINGS_PATH, "w", encoding="utf-8") as file:
        json.dump(articles, file, indent=4, ensure_ascii=False)
    return articles

# AI-generated (cosine similarity formula)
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

    question_vector = ollama.embed(model=EMBED_MODEL, input=question).embeddings[0]
    for article in articles:
        article["score"] = cosine_similarity(question_vector, article["vector"])
    articles.sort(key=lambda article: article["score"], reverse=True)

    # Threshold chosen from tests: regulation questions scored 0.51-0.60,
    # an off-topic question scored at most 0.28
    results = []
    for article in articles[:top_k]:
        if article["score"] >= threshold:
            results.append(article)
    return results


def search_regulation(question: str) -> str:
    """Search the official UNIGE study regulation and return the relevant articles with their sources."""
    results = search(question)
    if results == []:
        return "Aucun article ne correspond à la question"

    parts = []
    for article in results:
        parts.append(f"Article {article['number']} - {article['title']} ({article['chapter']})\n{article['text']}")
    return "\n\n".join(parts)


# Minimum ECTS credits after N semesters (art. 21)
MIN_CREDITS = {1: 6, 2: 24, 4: 60, 6: 90, 10: 180}

def check_progression(credits: int, grades: str = "", semesters: int = 2) -> str:
    """Check if a student is not eliminated from their ECTS credits and grades.

    Args:
        credits: ECTS credits the student has obtained
        grades: grades as "course grade" separated by ";", for example "micro 3.5; stats 2.75"
        semesters: semesters completed. A student finishing 1st year
            (asking to move to 2nd year) = 2, finishing 2nd year = 4,
            finishing 3rd year = 6. Default 2.
    """
    lines = []
    lines.append(f"Calcul pour {semesters} semestres d'études.")
    milestone = 1
    for s in MIN_CREDITS:
        if s <= semesters :
            milestone = s
    minimum = MIN_CREDITS[milestone]
   
    if credits >= minimum :
        lines.append(f"{credits} crédits après {semesters} semestres : le minimum de {minimum} est atteint (art. 21)")
    else :
        lines.append(f"{credits} crédits après {semesters} semestres : le minimum de {minimum} n'est pas atteint, risque d'élimination (art. 21)")
    
    if grades:
        for item in grades.split(";"):
            name, grade = item.strip().rsplit(" ", 1)
            grade = float(grade.replace(",", "."))
            
            if grade >= 4 :
                lines.append(f"{name} {grade} : réussi, crédits acquis (art. 16)")
            elif grade >= 3 :
                lines.append(f"{name} {grade} : échec, mais note conservable (18 crédits au maximum) (art. 17)")
            else :
                lines.append(f"{name} {grade} : échec, à repasser à la session extraordinaire (art. 16)")
    if credits >= minimum:
        lines.append("Conclusion : l'étudiant n'est pas éliminé et peut continuer ses études. Un cours échoué ne bloque pas le passage, il peut être repassé ou la note conservée.")
   
    return "\n".join(lines)


if __name__ == "__main__":
    text = extract_text(PDF_PATH)
    articles = split_articles(text)
    assert len(articles) == 28, "Splitting did not find 28 articles"

    # Run once to (re)build data/embeddings.json
    # build_embeddings(articles)

    # questions = [
    #     "Combien de crédits faut-il pour passer en 2e année ?",
    #     "Combien de fois peut-on repasser un examen ?",
    #     "Quelle est la météo à Genève ?",
    # ]
    # for q in questions:
    #     print(f"\n{q}")
    #     for result in search(q, threshold=0):
    #         print(" ", result["number"], result["title"], round(result["score"], 3))

    # print(search_regulation("Combien de fois peut-on repasser un examen ?"))
    # print(search_regulation("Quelle est la météo à Genève ?"))

    # print(check_progression(48, "micro 3.5"))
    # print(check_progression(20, "stats 2.75; algo 4.5"))
    # print(check_progression(55, semesters=3))


    # tests = [
    #     ("Combien de fois peut-on repasser un examen ?", "20"),
    #     ("Combien de crédits faut-il après la 1re année pour ne pas être éliminé ?", "21"),
    #     ("Est-ce que je peux garder une note de 3,5 ?", "17"),
    #     ("Que se passe-t-il si je rate un examen parce que je suis malade ?", "18"),
    #     ("Combien de semestres au maximum pour finir le bachelor ?", "12"),
    #     ("Quelle note faut-il pour valider un cours ?", "16"),
    #     ("Qu'est-ce que je risque si je plagie un travail ?", "19"),
    #     ("Combien de crédits faut-il pour obtenir le bachelor ?", "11"),
    #     ("Combien de crédits faut-il pour partir en échange ?", "22"),
    #     ("Est-ce que je peux étudier à temps partiel ?", "24"),
    # ]
    # for k in [3, 5]:
    #     found = 0
    #     for question, expected in tests:
    #         numbers = [article["number"] for article in search(question, top_k=k)]
            
    #         if expected in numbers :
    #             found += 1
    #         else:
    #             print(f"Ratée : {question} (attendu {expected}, trouvé {numbers})")
    #     print(f"top_k={k} : {found}/{len(tests)} bons articles")
    
    # print([a["number"] for a in search("Combien de fois peut-on repasser un examen ?", top_k=5)])