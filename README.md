# MINO

Assistant pour les étudiants du Bachelor SI du CUI (UNIGE) : il répond aux questions
sur le règlement d'études et le calendrier académique 2026-27, avec un modèle local.

## Installation
(Abdel : Ollama, ollama pull qwen3:8b et bge-m3, venv, pip install -r requirements.txt,
streamlit run app.py depuis le dossier du projet)

## Les outils
- search_regulation : Outil permettant à l'agent d'obtenir jusqu'à trois articles, au-dessus d'un seuil de 0,4 de similarité cosinus, après avoir parcouru le règlement. Cette liste est obtenue grâce à une comparaison sémantique des embeddings des articles avec celui de la question.

- check_progression : Outil permettant à l'agent de calculer avec précision les réponses aux questions relatives aux crédits ou aux notes. Grâce à cette fonction, on ne laisse pas un LLM susceptible de faire des erreurs répondre à des questions de calcul. L'agent utilise une fonction Python, donc le calcul lui-même est fiable, contrairement à un LLM.

- get_academic_dates : (Abdel)

## Comment marche la recherche dans le règlement
La recherche dans le règlement est simple dans retrieval.py :

On extrait le texte du PDF en un seul string (extract_text). Ensuite, ce texte est nettoyé des informations inutiles à notre agent, comme les numéros de page par exemple, et découpé article par article, chaque article avec : le chapitre auquel il appartient, son numéro, son titre et le texte qu'il contient (split_articles).

Chaque article est ensuite transformé en vecteur (embeddings) pour permettre à l'agent de les comparer de manière sémantique aux questions posées, elles aussi transformées en vecteurs (build_embeddings, cosine_similarity, search). Cette comparaison est effectuée par le cosinus des vecteurs et renvoie les 3 articles les plus proches de la question posée (1 = même sens).


## Évaluation
- 10 questions-tests : le bon article est dans le top 3 pour 10/10
- Seuil 0,4 : les vraies questions sont situées entre 0,51 et 0,60, et les questions hors sujet à 0,28 ou moins

## Problèmes rencontrés
1. nomic-embed-text était trop faible en français car conçu pour l'anglais, donc bge-m3 a été choisi comme remplaçant.

2. Docstring ambiguë : le modèle interprétait une question sur le passage en deuxième année comme si l'élève était déjà en deuxième année. Pour la fonction de calcul (check_progression), le nombre de semestres était de 4 au lieu de 2. La docstring a été réécrite avec plus de précision.

3. Sans conclusion explicite, le modèle concluait « échec en micro = ne passe pas » → conclusion écrite par l'outil.

4. Le modèle ne rappelait pas les outils sur les questions suivantes et inventait une réponse de mémoire. Corrigé par une règle ajoutée au prompt dans answer.py.

5. Le modèle n'est pas déterministe (arguments parfois oubliés) : le panneau Sources permet de vérifier ce qui a été utilisé.

(+Abdel)

## Limites et améliorations
- Un vecteur par article : un alinéa court dans un long article est mal retrouvé (art. 16 al. 5)
  → découper par alinéa
- Lenteur du modèle local (mode réflexion de qwen3)

(+Abdel)

## Usage de l'IA
William : l'IA (Claude) a été utilisée comme tuteur : pour les fonctions complexes, un système d'indices de structure en pseudo-code, pour coder efficacement et ne pas bloquer sur la syntaxe, le tout en écrivant moi-même le code. Quelques morceaux ont été fournis tels quels et sont signalés en commentaire dans le code (cosine_similarity, le squelette de show_sources).

Pour les bibliothèques que je ne connaissais pas ou peu, comme ollama (embeddings) ou streamlit, l'IA m'a servi de documentation en m'indiquant des exemples de fonctions contenues dans ces bibliothèques qui pourraient m'être utiles dans mes propres fonctions.

Également, pour avoir un code propre et lisible, l'IA m'a indiqué les différentes conventions usuelles de Python (ou d'un autre langage utilisé) : commentaires, sauts de ligne, noms de variables précis et sans ambiguïté.

Abdel :