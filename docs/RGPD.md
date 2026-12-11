# EcoBite — conformité RGPD

Ce document sert de **registre des traitements** (art. 30 RGPD) et de **liste de contrôle** des mesures
appliquées dans l'appli. La politique de confidentialité pour les utilisateurs est dans
`pages/7_confidentialite.py`. Les droits s'exercent dans `pages/6_mon_compte.py`.

## 1. Registre des traitements

| | Traitement 1 : comptes et panier vert | Traitement 2 : assistant (reformulation IA, facultatif) | Traitement 3 : scanner |
|---|---|---|---|
| **Responsable / contact** | Équipe EcoBite : r_tlich@stu-psbedu.paris, sabrine.bendimerad1@gmail.com | idem | idem |
| **Finalité** | Créer un compte, se connecter, garder l'historique des échanges et les points | Reformuler les réponses calculées en phrases naturelles | Lire le code d'un produit sur une photo |
| **Base légale** | Exécution du service demandé (6.1.b) | Consentement (6.1.a), case à cocher, retirable à tout moment | Exécution du service (6.1.b) |
| **Personnes concernées** | Utilisateurs inscrits (15 ans et plus) | Utilisateurs qui activent l'IA | Utilisateurs du scanner |
| **Données** | Identifiant (pseudonyme possible), prénom facultatif, hachage du mot de passe, dates (création, consentement, dernière connexion), échanges | Texte de la question et faits calculés (sans identifiant) | Image (en mémoire seulement), code-barres lu |
| **Destinataires** | Hébergeur (Streamlit Community Cloud / Snowflake) | Groq ou Google (Gemini), selon la clé | Open Food Facts (code-barres seul) |
| **Transfert hors UE** | Possible (hébergeur aux États-Unis) : clauses contractuelles types / DPF | Possible : clauses du fournisseur ; signalé à l'utilisateur avant accord | Non (Open Food Facts est en France) |
| **Durée de conservation** | Jusqu'à la suppression par l'utilisateur, ou 12 mois sans connexion (purge automatique quotidienne) | Aucune côté EcoBite (session seulement) | Aucune (image non enregistrée) |
| **Sécurité** | PBKDF2-SHA256, 200 000 tours, sel de 16 octets, comparaison en temps constant, HTTPS, blocage de 60 s après 5 échecs | Clé jamais enregistrée ; garde-fou sur les chiffres | Traitement en mémoire |

## 2. Principes (art. 5) : comment l'appli les respecte

| Principe | Mesure dans EcoBite |
|---|---|
| Licéité, loyauté, transparence | Politique de confidentialité accessible avant connexion et depuis chaque page (lien en bas de page) ; consentement daté et versionné à l'inscription |
| Limitation des finalités | Les données ne servent qu'au compte et au panier ; pas de publicité, pas de revente, pas de profilage |
| Minimisation | Pas d'e-mail, pas de nom de famille, pas de date de naissance ; prénom facultatif ; pseudonyme encouragé |
| Exactitude | Prénom et mot de passe modifiables dans « Mon compte & mes données » |
| Limitation de la conservation | Purge automatique après 12 mois sans connexion (`auth.purge_inactive`) ; photos et questions jamais stockées |
| Intégrité et confidentialité | Mots de passe hachés ; limitation des tentatives ; aucune donnée personnelle dans les journaux ; police hébergée localement (pas d'IP envoyée à Google Fonts) ; statistiques d'usage Streamlit désactivées |
| Responsabilité | Ce registre ; consentement horodaté (`consent_at`, `consent_version`) |

## 3. Droits des personnes (art. 15 à 21)

| Droit | Où dans l'appli |
|---|---|
| Accès (15) | Mon compte & mes données → tableau « Ce qu'EcoBite garde sur toi » |
| Rectification (16) | Mon compte → modifier le prénom, changer le mot de passe |
| Effacement (17) | Mon compte → « Supprimer définitivement mon compte » (compte et historique, immédiatement) |
| Limitation (18) | Mon compte → vider le panier ; retirer un échange dans « Mon panier vert » |
| Portabilité (20) | Mon compte → « Télécharger toutes mes données (JSON) » |
| Opposition, retrait du consentement (21, 7.3) | Décocher l'accord IA dans l'assistant ; supprimer son compte |
| Réclamation | Lien vers la CNIL dans la politique |

## 4. Cookies (art. 82 loi Informatique et Libertés)
Aucun cookie publicitaire ni de mesure d'audience (`gatherUsageStats = false`). Seuls les éléments strictement
nécessaires au fonctionnement (session, sécurité) sont utilisés : pas de bandeau de consentement requis.

## 5. À compléter avant la mise en ligne
- [x] **Contact** pour les demandes RGPD : r_tlich@stu-psbedu.paris ou sabrine.bendimerad1@gmail.com
      (`PRIVACY_EMAILS` dans `src/ui.py`, remplaçable par `PRIVACY_CONTACT` dans les secrets Streamlit).
- [ ] Vérifier la région d'hébergement proposée par Streamlit Community Cloud au moment du déploiement.
- [ ] Si l'appli devient un vrai service : base de données hébergée dans l'UE, analyse d'impact (AIPD) non
      requise ici (pas de données sensibles ni de suivi à grande échelle), mais à réévaluer.
