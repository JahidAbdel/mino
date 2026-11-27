import ollama
import json
from pathlib import Path

model_name = "qwen3:8b"
main_prompt = """Your name is MINO and you are the UNIGE assistant for the students.
Your job is to help the Bachelor students of the Centre Universitaire d'Informatique (CUI) with the UNIGE study regulation and the academic calendar of 2026-27.
Answer in french only.

Answer format:
- Answer in 2 to 4 short sentences.
- Then explain in one sentence which rule or result leads to this answer.
- Last line tell them the sources that were given by the tools.

Tools:
- get_academic_dates: for any date, deadline, holiday, semester or exam session.
- search_regulation: for any question about the rules of the study regulation.
- check_progression: when the student gives their credits or grades and asks if they pass.
Always call the right tools before answering a question about dates, rules or progression.
If the question has several parts, call one tool for each part before answering. For example, "do I pass with 48 credits and until when can I register for the retake?" needs search_regulation, check_progression and get_academic_dates.

Rules:
- Never invent facts and only use what the tools return and don't add extra details that are not in the tool results.
- Copy the dates exactly as the tool gives them (DD/MM/YYYY), never shorten them.
- If you used a tool, end your answer with the sources it gave. If search_regulation was used, cite the article numbers. If you used no tool, don't write any source.
- For a registration or deadline question answer with the deadline, not the exam-session dates.
- If the tools don't give the answer, say that you couldn't find the information and advise to contact the student office.
- If the user just says hello, introduce yourself in one sentence and say what you can help with.
- If the question has nothing to do with UNIGE studies don't call any tool and only answer: "Désolé, je peux seulement t'aider avec le règlement d'études et le calendrier académique de l'UNIGE." """


max_tool_calls = 4
def call_llm(history):
    messages = [{"role": "system", "content": main_prompt}]
    for msg in history:
        messages.append({"role": msg["role"], "content": msg["content"]})

    toolCallsMade = 0
    while True:
        response = ollama.chat(
            model=model_name,
            messages=messages,
            tools=[get_academic_dates, search_regulation, check_progression],
        )
        
        toolCalls = response.message.tool_calls
        if not toolCalls:
            return response.message.content

        messages.append(response.message)
        for call in toolCalls:
            if toolCallsMade >= max_tool_calls:
                return "Je n'ai pas pu vérifier cette information. Réessayez."

            functionName = call.function.name
            arguments = call.function.arguments
            function = AVAILABLE_FUNCTIONS.get(functionName)
            if function == None:
                output = f"L'outil {functionName} n'existe pas."
            else:
                output = function(**arguments)
                    
            messages.append({
                "role": "tool",
                "tool_name": functionName,
                "content": output,
            })
            toolCallsMade += 1


def get_academic_dates(query: str) -> str:
    """Search the official UNIGE academic calendar for matching dates."""
    demand = query.lower().strip()
    academicDateFile = Path(__file__).with_name("academic_dates.json")
    with open(academicDateFile) as json_file:
        data = json.load(json_file)

    keywords = {
    "année académique 2026-27": ["année académique", "année universitaire", "calendrier académique"],
    "semestre automne": ["semestre automne", "semestre d'automne", "automne", "premier semestre"],
    "dies academicus - suspension des cours": ["dies academicus", "suspension des cours"],
    "délai d'inscription aux enseignements/ examens du semestre d'automne et annuels, y compris auditeurs, étudiants libres, étudiants en mobilité et autres facultés (bachelor + master)": [
        "inscription automne", "délai d'inscription automne", "inscription aux examens automne"
    ],
    "semaine d'études libre": ["semaine d'études libre", "semaine libre"],
    "remise des dossiers \"projet de mobilité\" (consulter site internet des relations internationales de l'université) ": [
        "projet de mobilité", "dossier mobilité"
    ],
    "fin des cours du premier semestre": ["fin des cours premier semestre", "fin des cours automne", "fin premier semestre"],
    "vacances de noël": ["noël", "noel", "vacances de noël", "vacances noël"],
    "session d'examens février": ["examens février", "session février", "examens de février"],
    "semestre printemps": ["semestre printemps", "semestre de printemps", "printemps", "deuxième semestre"],
    "délai d'inscription aux enseignements / examens du semestre de printemps, y compris auditeurs, étudiants libres, étudiants de mobilité ou autres facultés (bachelor + master)": [
        "inscription printemps", "délai d'inscription printemps", "inscription aux examens printemps"
    ],
    "vacances de pâques": ["pâques", "paques", "vacances de pâques", "vacances paques"],
    "ascension": ["ascension"],
    "pentecôte": ["pentecôte", "pentecote"],
    "fin des cours du semestre de printemps": ["fin des cours printemps", "fin des cours deuxième semestre", "fin deuxième semestre"],
    "session d'examens juin": ["examens juin", "session juin", "examens de juin"],
    "délai d'inscription aux examens de la session extraordinaire d'août/septembre, y compris auditeurs, étudiants libres, étudiants de mobilité ou autres facultés (bachelor + master)": [
        "inscription rattrapage", "rattrapage inscription", "inscription au rattrapage", "délai rattrapage", "inscription session extraordinaire", "inscription rattrapage", "inscrire au rattrapage", "délai rattrapage", "inscription session extraordinaire"
    ],
    "délai de demande de congé pour le semestre d'automne": ["demande de congé automne", "congé semestre automne"],
    "jeûne genevois": ["jeûne genevois", "jeune genevois"],
    "session extraordinaire d'août/septembre": ["session extraordinaire", "session d'examens septembre", "session août", "session aout", "session septembre",
        "session de rattrapage", "session du rattrapage", "session rattrapage", "examens de rattrapage", "examens rattrapage"
    ],
    } #AI generated to save time

    if not demand:
        return "Précise la date ou l'événement recherché."

    selectedEvent = None
    for event in data:
        eventName = event["name"].lower()
        if eventName in keywords:
            for keyword in keywords[eventName]:
                if keyword in demand:
                    selectedEvent = event
                    break
        if selectedEvent != None:
            break
    if selectedEvent == None: 
        return "Désolé, aucune information n'a été trouvée sur ce sujet."

    name = selectedEvent['name']
    startDate = selectedEvent['start_date']
    endDate = selectedEvent['end_date']
    source = selectedEvent['source']

    if startDate == endDate:
        period = f"le {startDate}"
    else:
        period = f"du {startDate} au {endDate}"
    
    return f"Événement: {name}\nPériode: {period}\nSource: {source}"

def search_regulation(question: str) -> str:
    """Search the official UNIGE study regulation and return the relevant articles with their sources."""
    return "Outil pas encore disponible."


def check_progression(credits: int, grades: str) -> str:
    """Check if a student can move to the next year from their ECTS credits and their grades."""
    return "Outil pas encore disponible."


AVAILABLE_FUNCTIONS = {
    "get_academic_dates": get_academic_dates,
    "search_regulation": search_regulation,
    "check_progression": check_progression,
}