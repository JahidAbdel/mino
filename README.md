# MINO

Assistant pour les étudiants du Bachelor SI du CUI (UNIGE) : il répond aux questions
sur le règlement d'études et le calendrier académique 2026-27, avec un modèle local.

## Installation
1. Installer Ollama (https://ollama.com/download) et le lancer.
2. Télécharger les deux modèles :
   ```
   ollama pull qwen3:8b
   ollama pull bge-m3
   ```
3. Créer l'environnement Python et installer les dépendances :
   ```
   python3 -m venv .venv
   .venv/bin/pip install -r requirements.txt
   ```
4. Lancer l'application **depuis le dossier du projet** (les chemins `data/...` sont relatifs) :
   ```
   .venv/bin/streamlit run app.py
   ```

## Fonctionnement de l'agent
- `app.py` : interface Streamlit. L'historique du chat est gardé dans `st.session_state` et envoyé au modèle à chaque question.
- `answer.py` : `call_llm` envoie le prompt système, l'historique et la liste des outils à l'IA. Tant que le modèle demande des outils, `call_llm` les exécute, renvoie leurs résultats au modèle et recommence, jusqu'à la réponse finale (4 appels d'outils max).
- Le modèle choisit les outils à utiliser. Il peut en appeler plusieurs pour une même question.

## Les outils
- search_regulation : Outil permettant à l'agent d'obtenir jusqu'à trois articles, au-dessus d'un seuil de 0,4 de similarité cosinus, après avoir parcouru le règlement. Cette liste est obtenue grâce à une comparaison sémantique des embeddings des articles avec celui de la question.

- check_progression : Outil permettant à l'agent de calculer avec précision les réponses aux questions relatives aux crédits ou aux notes. Grâce à cette fonction, on ne laisse pas un LLM susceptible de faire des erreurs répondre à des questions de calcul. L'agent utilise une fonction Python, donc le calcul lui-même est fiable, contrairement à un LLM.

- get_academic_dates : Outil permettant à l'agent de trouver les dates officielles du calendrier académique CUI 2026-27 (semestres, vacances, sessions d'examens, délais d'inscription). Les dates sont recopiées du PDF officiel dans `academic_dates.json`. L'outil cherche des mots-clés de la demande (par exemple « inscription au rattrapage ») et renvoie l'événement, sa période et le lien vers le PDF source. Le modèle ne peut donc pas inventer une date : elle vient toujours du fichier.

## Comment marche la recherche dans le règlement
La recherche dans le règlement est simple dans retrieval.py :

On extrait le texte du PDF en un seul string (extract_text). Ensuite, ce texte est nettoyé des informations inutiles à notre agent, comme les numéros de page par exemple, et découpé article par article, chaque article avec : le chapitre auquel il appartient, son numéro, son titre et le texte qu'il contient (split_articles).

Chaque article est ensuite transformé en vecteur (embeddings) pour permettre à l'agent de les comparer de manière sémantique aux questions posées, elles aussi transformées en vecteurs (build_embeddings, cosine_similarity, search). Cette comparaison est effectuée par le cosinus des vecteurs et renvoie les 3 articles les plus proches de la question posée (1 = même sens).


## Évaluation
- 10 questions-tests : le bon article est dans le top 3 pour 10/10.
- Seuil 0,4 : les vraies questions sont situées entre 0,51 et 0,60, et les questions hors sujet à 0,28 ou moins.
- Choix des outils par l'agent : 6 questions sur 7 appellent le bon outil. La question en trois parties (progression + règlement + délai) n'appelle souvent que deux outils sur trois.
- Questions hors sujet refusées.

## Problèmes rencontrés
1. nomic-embed-text était trop faible en français car conçu pour l'anglais, donc bge-m3 a été choisi comme remplaçant.

2. Docstring ambiguë : le modèle interprétait une question sur le passage en deuxième année comme si l'élève était déjà en deuxième année. Pour la fonction de calcul (check_progression), le nombre de semestres était de 4 au lieu de 2. La docstring a été réécrite avec plus de précision.

3. Sans conclusion explicite, le modèle concluait « échec en micro = ne passe pas » → conclusion écrite par l'outil.

4. Le modèle ne rappelait pas les outils sur les questions suivantes et inventait une réponse de mémoire. Corrigé par une règle ajoutée au prompt dans answer.py.

5. Le modèle n'est pas déterministe (arguments parfois oubliés) : le panneau Sources permet de vérifier ce qui a été utilisé.

6. Choix du modèle : llama3.1 sautait souvent des outils, écrivait parfois l'appel d'outil comme du texte au lieu de l'exécuter, et inventait des dates (« 01/02/2024 »). Sur la question de démo, il a donné 0 bonne réponse sur 4 essais, contre 4 sur 4 pour qwen3:8b. gemma3 a été écarté car il ne gère pas les outils dans Ollama.

7. Délai et session confondus : à « jusqu'à quand puis-je m'inscrire au rattrapage ? », le modèle répondait avec les dates de la session (23/08–11/09/2027) au lieu du délai (25/07/2027). Corrigé par des mots-clés plus précis et une règle dans le prompt.

8. Dates raccourcies : le modèle écrivait « du 25 au 04/04/2027 » et perdait le mois. Corrigé par une règle du prompt : recopier les dates exactement.

9. Salutations refusées : « salut » était traité comme une question hors sujet. Une règle demande maintenant à MINO de se présenter.

10. Outils vides : quand les outils temporaires renvoyaient `None`, le modèle inventait un article et un lien vers le règlement. Les outils doivent toujours renvoyer un texte.

11. Refus trop longs : les réponses hors sujet étaient longues et inventaient parfois des services (« atelier de cuisine »). Le prompt impose maintenant une phrase de refus fixe.

## Limites et améliorations
- Un vecteur par article : un alinéa court dans un long article est mal retrouvé (art. 16 al. 5)
  → découper par alinéa
- Lenteur du modèle local (mode réflexion de qwen3) : environ 1 minute pour une question en plusieurs parties.
- get_academic_dates cherche par mots-clés : si le modèle formule sa demande avec d'autres mots, l'outil ne trouve rien. Le calendrier ne couvre que 2026-27 et doit être mis à jour chaque année.
- La mémoire ne garde que les questions et les réponses finales.
- Pas de gestion des erreurs d'Ollama ni des outils : si Ollama est arrêté, l'application affiche une erreur Python.

## Avantages par rapport à un LLM classique
- Les réponses s'appuient sur des documents officiels (règlement, calendrier) et citent leurs sources.
- Les calculs de progression sont faits par du code Python, donc fiables.
- Le modèle refuse ce qui sort de son domaine et dit quand il ne trouve pas l'information.
- Tout tourne en local avec Ollama : pas de clé d'API, et aucune donnée d'étudiant n'est envoyée sur internet.

## Usage de l'IA
William : l'IA (Claude) a été utilisée comme tuteur : pour les fonctions complexes, un système d'indices de structure en pseudo-code, pour coder efficacement et ne pas bloquer sur la syntaxe, le tout en écrivant moi-même le code. Quelques morceaux ont été fournis tels quels et sont signalés en commentaire dans le code (cosine_similarity, le squelette de show_sources).

Pour les bibliothèques que je ne connaissais pas ou peu, comme ollama (embeddings) ou streamlit, l'IA m'a servi de documentation en m'indiquant des exemples de fonctions contenues dans ces bibliothèques qui pourraient m'être utiles dans mes propres fonctions.

Également, pour avoir un code propre et lisible, l'IA m'a indiqué les différentes conventions usuelles de Python (ou d'un autre langage utilisé) : commentaires, sauts de ligne, noms de variables précis et sans ambiguïté.

Abdel : l'IA (Claude) a été utilisée pour :
- choisir un modèle plus adapté (qwen3:8b) ;
- l'explication du fonctionnement de Streamlit, de la boucle d'agent et des appels d'outils avec Ollama ;
- la relecture de mon code et de mes erreurs ;
- avoir des prompts mieux construits pour éviter que l'agent fasse des erreurs ;
- les mots-clés dans `get_academic_dates`, que l'agent allait utiliser, par manque de temps ;
- l'aide pour l'envoi de l'historique au modèle, que j'ai ensuite relue et simplifiée.
