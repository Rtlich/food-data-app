"""Politique de confidentialité (RGPD) — visible avant et après connexion."""
import streamlit as st

import auth
import ui

ui.hero("Confidentialité & données personnelles",
        "Ce qu'EcoBite garde sur toi, pourquoi, combien de temps, et comment exercer tes droits.", "🔒")

contact = ui.privacy_contact()

st.markdown(f"""
<div class="sv-explain"><div class="sv-explain-title">En bref</div>
<p>EcoBite garde <b>le strict minimum</b> : un identifiant (un pseudonyme suffit), un prénom facultatif,
ton mot de passe <b>haché</b> (jamais en clair) et tes échanges de produits. Pas d'e-mail, pas de nom de
famille, pas de publicité, pas de cookie de suivi, pas de revente. Tu peux <b>télécharger</b> ou
<b>supprimer</b> toutes tes données à tout moment depuis « Mon compte & mes données ».</p></div>
""", unsafe_allow_html=True)

st.markdown(f"""
### 1. Qui est responsable de tes données ?
EcoBite est un **projet étudiant (Master 1)** à but non commercial. Responsable du traitement : l'équipe
projet EcoBite. Contact pour toute question ou demande sur tes données : **{contact}**.

### 2. Quelles données, pour quoi faire, sur quelle base légale ?
| Données | À quoi elles servent | Base légale (art. 6 RGPD) | Conservation |
|---|---|---|---|
| Identifiant, prénom (facultatif), mot de passe haché (PBKDF2-SHA256 salé) | Créer ton compte et te connecter | Exécution du service que tu demandes (art. 6.1.b) | Jusqu'à la suppression du compte, ou **12 mois sans connexion** (suppression automatique) |
| Date d'inscription, date et version de ton acceptation de cette politique, date de dernière connexion | Prouver ton accord, appliquer la durée de conservation | Obligation de rendre compte (art. 5.2 et 7.1) | Comme le compte |
| Tes échanges (produit habituel → produit choisi, points gagnés) | Afficher ton panier vert et tes points | Exécution du service (art. 6.1.b) | Comme le compte ; tu peux les retirer un par un ou tous |
| Photo d'un code-barres ou d'un QR code | Lire le code du produit | Exécution du service | **Aucune** : analysée en mémoire puis oubliée, jamais enregistrée |
| Questions posées à l'assistant | Te répondre | Exécution du service ; **consentement** (art. 6.1.a) pour l'envoi à une IA externe | **Aucune** côté EcoBite : gardées le temps de ta visite seulement |
| Clé d'IA que tu colles toi-même | Activer la reformulation des réponses | Consentement | Le temps de ta visite seulement, jamais enregistrée |

Aucune donnée sensible (santé, origine, opinions…) n'est demandée. **N'écris pas d'informations
personnelles ou de santé dans l'assistant** : il n'en a pas besoin pour te répondre.

### 3. Qui reçoit des données ?
- **Hébergeur** : Streamlit Community Cloud (Snowflake Inc.), qui fait tourner l'appli et voit les
  journaux techniques de connexion (adresse IP). Les serveurs peuvent être situés **hors de l'Union
  européenne (États-Unis)** ; le transfert s'appuie sur les garanties de l'hébergeur (clauses contractuelles
  types / Data Privacy Framework).
- **Open Food Facts** (association française) : reçoit **uniquement le code-barres** d'un produit absent de
  nos données, ou dont on affiche la photo. Jamais ton identifiant.
- **IA externe (facultatif)** : uniquement si tu l'actives et l'acceptes dans l'assistant, ta question et les
  faits calculés sont envoyés à **Groq** ou **Google (Gemini)**, sans ton identifiant. Ces services peuvent être
  situés hors de l'UE.

Aucune donnée n'est vendue, louée ou utilisée pour de la publicité. La police d'écriture est hébergée par
l'appli elle-même : ton adresse IP n'est pas envoyée à Google Fonts.

### 4. Cookies et traceurs
EcoBite n'utilise **aucun cookie publicitaire ni de mesure d'audience** (les statistiques d'usage de Streamlit
sont désactivées). Seuls des éléments strictement nécessaires au fonctionnement (session de connexion,
sécurité) sont utilisés ; ils sont exemptés de consentement (art. 82 de la loi Informatique et Libertés).

### 5. Sécurité
Mots de passe hachés avec PBKDF2-SHA256 (200 000 tours, sel unique), connexion chiffrée (HTTPS),
limitation des tentatives de connexion, aucun mot de passe affiché ou exporté.

### 6. Tes droits
Tu as le droit d'**accéder** à tes données, de les **rectifier**, de les **effacer**, de les **emporter**
(portabilité), de **limiter** ou de t'**opposer** à leur traitement, et de **retirer ton consentement** à tout
moment. La plupart se font **directement dans l'appli**, page « Mon compte & mes données » :
télécharger mes données (JSON), modifier mon prénom ou mon mot de passe, vider mon panier, supprimer mon compte.
Pour toute autre demande : **{contact}** (réponse sous un mois).
Tu peux aussi introduire une réclamation auprès de la **CNIL** : [www.cnil.fr/fr/plaintes](https://www.cnil.fr/fr/plaintes).

### 7. Compte de démonstration
Le compte « {auth.DEMO_USER[0]} » est **partagé par tous les visiteurs** : n'y mets rien de personnel. Son panier est
vidé à chaque connexion. Pour garder ton panier, crée ton propre compte.

### 8. Mineurs
EcoBite s'adresse aux personnes de **15 ans et plus** (âge du consentement numérique en France).

*Version {auth.POLICY_VERSION} de la politique de confidentialité.*
""")

ui.footer()
